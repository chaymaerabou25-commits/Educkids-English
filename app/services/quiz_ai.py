"""Génération des questions par Gemini, avec contrôles stricts et repli automatique.

Principe : l'IA INVENTE les questions (une seule fois, au début de la partie), puis Python
les VÉRIFIE avant de les garder. Pendant la partie, aucun appel IA : les réponses sont
corrigées par Python (answer_check.py), donc c'est rapide, gratuit et impossible à
« convaincre » par l'enfant.

Si Gemini est lent (> TIMEOUT_SECONDS), en panne, ou renvoie des questions invalides,
on complète avec la banque de secours (quiz_bank.py) : le jeu ne s'arrête jamais.
"""

import json
import logging
import re
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout

from google.genai import types

from app.services import answer_check, quiz_bank
from app.services.ai_service import MODEL_NAME, get_gemini_client

log = logging.getLogger(__name__)

TIMEOUT_SECONDS = 9
EXTRA_ITEMS = 2  # on demande un peu plus de questions pour pouvoir en rejeter

_EXECUTOR = ThreadPoolExecutor(max_workers=4, thread_name_prefix="quiz-gemini")

# Listes blanches : le thème et le niveau ne viennent JAMAIS du texte libre de l'utilisateur.
LEVELS = ("beginner", "elementary", "intermediate")
TOPICS = ("Animals", "Food", "School", "Colors", "Family", "Everyday English")

_BAD_WORDS = re.compile(
    r"\b(sex|sexy|kill|murder|suicide|drug|drugs|gun|weapon|blood|naked|stupid|idiot|hate)\b",
    re.IGNORECASE,
)

SYSTEM_INSTRUCTION = (
    "You are a kind and strict English teacher for primary school children (6 to 12). "
    "You write clear questions with ONE single correct answer. "
    "Never write violent, scary or adult content. Return only valid JSON."
)


# ------------------------------------------------------------------ prompts
def _oral_prompt(topic, level, age, count, avoid):
    return f"""
Create {count} short ORAL quiz questions for a child aged {age}.
English level: {level}. Topic: {topic}.

Rules:
- Each question has ONE clear correct answer of 1 to 3 words that the child can say.
- The answer must NOT appear in the question or in the hint.
- No opinion questions. No question with several valid answers.
- Use simple words for the level. All questions must be different.
- Do not reuse these questions: {json.dumps(avoid)}
- accepted_answers: other correct ways to say the same answer (lowercase, max 4, [] if none).
- hint: a short clue that does NOT contain the answer.
- explanation: one short friendly sentence.

Return this JSON:
{{"items": [{{"question": "...", "expected_answer": "...", "accepted_answers": [],
"hint": "...", "explanation": "..."}}]}}
"""


def _listening_prompt(topic, level, age, count, avoid):
    return f"""
Create {count} LISTENING comprehension exercises for a child aged {age}.
English level: {level}. Topic: {topic}.

Each exercise has a short English sentence (the child will HEAR it, not read it),
a question about the sentence, and exactly 4 answer options with exactly ONE correct.

Rules:
- The sentence has 5 to 14 words. Use simple words for the level.
- The correct answer must be clearly stated in the sentence.
- evidence: the exact words copied from the sentence that prove the correct answer.
- The 3 wrong options must be clearly wrong according to the sentence.
- correct_index is the position (0 to 3) of the correct option. Vary it.
- Do not reuse these questions: {json.dumps(avoid)}

Return this JSON:
{{"items": [{{"sentence": "...", "question": "...", "options": ["a", "b", "c", "d"],
"correct_index": 0, "evidence": "...", "explanation": "..."}}]}}
"""


# ------------------------------------------------------------------ validation stricte
def _text(value, max_len):
    if not isinstance(value, str):
        return None
    value = " ".join(value.split())
    if not value or len(value) > max_len or _BAD_WORDS.search(value):
        return None
    return value


def validate_oral(raw):
    """Renvoie la question nettoyée, ou None si elle est invalide ou « fuit » la réponse."""
    if not isinstance(raw, dict):
        return None
    question = _text(raw.get("question"), 120)
    expected = _text(raw.get("expected_answer"), 40)
    hint = _text(raw.get("hint"), 120)
    explanation = _text(raw.get("explanation"), 160)
    if not (question and expected and hint and explanation):
        return None
    if not 1 <= len(answer_check.normalize(expected).split()) <= 3:
        return None

    accepted = []
    for value in raw.get("accepted_answers") or []:
        value = _text(value, 40)
        if value and len(accepted) < 4:
            accepted.append(value)

    # La réponse ne doit apparaître ni dans la question ni dans l'indice.
    answer_words = set(answer_check.normalize(expected).split())
    for visible in (question, hint):
        if answer_words & set(answer_check.normalize(visible).split()):
            return None

    return {
        "question": question,
        "expected_answer": expected,
        "accepted_answers": accepted,
        "hint": hint,
        "explanation": explanation,
    }


def validate_listening(raw):
    """Renvoie l'exercice nettoyé, ou None. La preuve doit être DANS la phrase."""
    if not isinstance(raw, dict):
        return None
    sentence = _text(raw.get("sentence"), 120)
    question = _text(raw.get("question"), 120)
    evidence = _text(raw.get("evidence"), 120)
    explanation = _text(raw.get("explanation"), 160)
    options = raw.get("options")
    index = raw.get("correct_index")
    if not (sentence and question and evidence and explanation):
        return None
    if not isinstance(options, list) or len(options) != 4:
        return None
    options = [_text(o, 50) for o in options]
    if any(o is None for o in options):
        return None
    if len({answer_check.normalize(o) for o in options}) != 4:  # 4 choix tous différents
        return None
    if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index <= 3:
        return None
    # Anti-hallucination : les mots de preuve doivent vraiment être dans la phrase.
    if answer_check.normalize(evidence) not in answer_check.normalize(sentence):
        return None
    if not 4 <= len(sentence.split()) <= 20:
        return None

    return {
        "sentence": sentence,
        "question": question,
        "options": options,
        "correct_index": index,
        "evidence": evidence,
        "explanation": explanation,
    }


# ------------------------------------------------------------------ appel Gemini
def _call_gemini(prompt):
    """Un appel Gemini qui renvoie la liste `items` (peut lever une exception)."""
    client = get_gemini_client()
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            response_mime_type="application/json",
            temperature=0.8,  # un peu de variété entre deux parties
        ),
    )
    if not response.text:
        raise RuntimeError("Réponse vide de Gemini")
    data = json.loads(response.text)
    items = data.get("items") if isinstance(data, dict) else None
    if not isinstance(items, list):
        raise RuntimeError("JSON sans liste 'items'")
    return items


def _ask_gemini_with_timeout(prompt):
    future = _EXECUTOR.submit(_call_gemini, prompt)
    try:
        return future.result(timeout=TIMEOUT_SECONDS)
    except FutureTimeout:
        future.cancel()
        log.warning("Gemini trop lent (> %ss) : repli sur la banque", TIMEOUT_SECONDS)
    except Exception:
        log.exception("Gemini a échoué : repli sur la banque")
    return []


# ------------------------------------------------------------------ fonction publique
def build_quiz(kind, topic, level, age=8, count=5, avoid=()):
    """Prépare `count` questions. Renvoie (liste, source) avec source gemini/mixed/fallback."""
    if kind not in ("oral-quiz", "vocabulary-listening"):
        raise ValueError("Unknown quiz kind")
    if topic not in TOPICS or level not in LEVELS:
        raise ValueError("Invalid topic or level")
    count = max(1, min(int(count), 8))
    age = max(6, min(int(age), 12))
    avoid = [str(a)[:120] for a in list(avoid)[-10:]]

    make_prompt = _oral_prompt if kind == "oral-quiz" else _listening_prompt
    validate = validate_oral if kind == "oral-quiz" else validate_listening
    key = "question"

    raw_items = _ask_gemini_with_timeout(make_prompt(topic, level, age, count + EXTRA_ITEMS, avoid))

    good, seen = [], {a.lower() for a in avoid}
    for raw in raw_items:
        item = validate(raw)
        if item is None or item[key].lower() in seen:
            continue
        seen.add(item[key].lower())
        good.append(item)
        if len(good) == count:
            break

    source = "gemini"
    if len(good) < count:
        source = "mixed" if good else "fallback"
        good += quiz_bank.sample(kind, level, count - len(good), exclude_questions=seen)
    return good[:count], source
