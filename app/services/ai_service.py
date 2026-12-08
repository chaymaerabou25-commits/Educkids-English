import os
import json
import re
from functools import lru_cache
from functools import lru_cache

from dotenv import load_dotenv
from google import genai
from google.genai import types

# Charger les variables du fichier .env situé à la racine du projet
load_dotenv()
def _norm(text):
    return re.sub(r"[^a-z]", "", str(text).lower())


MIN_SCORE = {"beginner": 75, "elementary": 80, "intermediate": 85}
MODEL_NAME = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)


@lru_cache(maxsize=1)
def get_gemini_client():
    """Créer un client Gemini réutilisable."""

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY est absente du fichier .env"
        )

    return genai.Client(api_key=api_key)


def generate_json(prompt, system_instruction):
    """Interroger Gemini et récupérer une réponse JSON."""

    client = get_gemini_client()

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json"
        )
    )

    if not response.text:
        raise RuntimeError("Gemini n'a retourné aucune réponse.")

    try:
        return json.loads(response.text)
    except json.JSONDecodeError as error:
        raise RuntimeError(
            "La réponse de Gemini n'est pas un JSON valide."
        ) from error


# =========================================
# GAME 1 : AI ORAL QUIZ
# =========================================

def generate_oral_quiz(
    topic,
    level="beginner",
    age=8,
    number_questions=5
):
    """Générer un quiz oral adapté à un enfant."""

    topic = topic.strip()

    if not topic:
        raise ValueError("Le thème du quiz est obligatoire.")

    number_questions = max(1, min(int(number_questions), 10))
    age = max(6, min(int(age), 12))

    prompt = f"""
    Create an English oral quiz for a primary school child.

    Topic: {topic}
    English level: {level}
    Child age: {age}
    Number of questions: {number_questions}

    Return a JSON object with this structure:

    {{
        "title": "Quiz title",
        "topic": "{topic}",
        "level": "{level}",
        "questions": [
            {{
                "id": 1,
                "question": "Question in English",
                "expected_answer": "Expected answer",
                "hint": "Small hint",
                "explanation": "Simple explanation"
            }}
        ]
    }}

    Requirements:
    - Generate exactly the requested number of questions.
    - Use simple English.
    - Adapt vocabulary and grammar to the child's level.
    - Questions must be suitable for children aged 6 to 12.
    """

    instruction = """
    You are a friendly English teacher for primary school children.
    Be encouraging, patient and educational.
    Generate clear and age-appropriate activities.
    Return only valid JSON.
    """

    result = generate_json(prompt, instruction)

    questions = result.get("questions")

    if not isinstance(questions, list) or not questions:
        raise RuntimeError("Gemini n'a pas généré de questions valides.")

    if len(questions) != number_questions:
        raise RuntimeError(
            "Le nombre de questions générées est incorrect."
        )

    return result


def evaluate_oral_answer(
    question,
    expected_answer,
    student_answer,
    level="beginner"
):
    """Évaluer une réponse textuelle donnée par l'élève."""

    if not student_answer.strip():
        raise ValueError("La réponse de l'élève est vide.")

    prompt = f"""
    Evaluate the answer of an English student.

    English level: {level}

    Question: {question}

    Expected answer: {expected_answer}

    Student answer: {student_answer}

    Return this JSON object:

    {{
        "is_correct": true,
        "score": 90,
        "feedback": "Very good!",
        "correction": "",
        "model_answer": "Correct example",
        "encouragement": "Keep learning!"
    }}

    Rules:
    - Score must be between 0 and 100.
    - Accept answers with the correct meaning.
    - Do not require exactly the same words.
    - Be patient with beginners.
    - Explain mistakes with simple language.
    """

    instruction = """
    You are a friendly English teacher.
    Evaluate answers fairly.
    Encourage children and explain errors simply.
    Return only valid JSON.
    """

    result = generate_json(prompt, instruction)

    if "score" not in result:
        raise RuntimeError("Le score est absent de la réponse Gemini.")

    result["score"] = max(
        0,
        min(100, int(float(result["score"])))
    )

    result["is_correct"] = bool(result.get("is_correct", False))

    return result

# ==========================================
# GAME 1: AI PRONUNCIATION
# ==========================================

def generate_pronunciation_activity(word, level="beginner", age=8):
    """Explain the chosen word for a pronunciation game."""

    prompt = f"""
    Create one pronunciation activity for a child aged {age}.
    English level: {level}
    The word is: {word}

    Return only this JSON:

    {{
        "meaning": "a short simple meaning",
        "example_sentence": "a short simple sentence using the word"
    }}
    """

    instruction = """
    You are a friendly English teacher for children aged 6 to 12.
    Use simple words. Return only valid JSON.
    """

    result = generate_json(prompt, instruction)

    return {
        "word": word,
        "meaning": str(result.get("meaning", "")),
        "example_sentence": str(result.get("example_sentence", ""))
    }
    """Generate an English word for pronunciation practice."""

    prompt = f"""
    Create one English pronunciation activity for a child.

    Topic: {topic}
    English level: {level}
    Age: {age}

    Choose one useful and easy English word.

    Return only this JSON structure:

    {{
        "word": "Apple",
        "meaning": "A fruit",
        "example_sentence": "I eat an apple."
    }}
    """

    instruction = """
    You are a friendly English teacher for children aged 6 to 12.
    Choose simple and useful English words.
    Return only valid JSON.
    """

    result = generate_json(prompt, instruction)

    word = result.get("word")

    if not isinstance(word, str) or not word.strip():
        raise RuntimeError("Gemini did not generate a valid word.")

    return {
        "word": word.strip(),
        "meaning": str(result.get("meaning", "")),
        "example_sentence": str(
            result.get("example_sentence", "")
        )
    }


# ==========================================
# EVALUATE THE STUDENT'S VOICE
# ==========================================

def evaluate_pronunciation_audio(
    audio_bytes,
    mime_type,
    target_word,
    level="beginner"
):
    """Evaluate the real audio recording using Gemini."""

    if not audio_bytes:
        raise ValueError("The audio recording is empty.")

    if len(audio_bytes) > 5 * 1024 * 1024:
        raise ValueError("The audio recording is too large.")

    allowed_mime_types = {
        "audio/webm",
        "audio/ogg",
        "audio/mp4",
        "audio/wav",
        "audio/mpeg",
        "audio/aac"
    }

    if mime_type not in allowed_mime_types:
        raise ValueError("Unsupported audio format.")

    if not target_word:
        raise ValueError("The target word is missing.")

    audio_part = types.Part.from_bytes(
        data=audio_bytes,
        mime_type=mime_type
    )

    prompt = f"""
    Listen to the attached audio recording.

    Target English word: {target_word}
    Student level: {level}

    Evaluate whether the student pronounced the target word.

    Return only this JSON:

    {{
        "recognized_word": "Apple",
        "score": 90,
        "pronunciation_ok": true,
        "feedback": "Excellent work!",
        "correction_tip": "Pronounce the final sound clearly.",
        "encouragement": "Keep practicing!"
    }}

    Rules:
    - Evaluate the actual audio.
    - Accept understandable pronunciation.
    - Do not penalize small accent differences.
    - If speech is unclear, say that the student should try again.
    - Never invent what the student said.
    - Score must be between 0 and 100.
    """

    instruction = """
    You are a patient English pronunciation teacher
    for children aged 6 to 12.

    Analyze the real audio recording.
    Give short and encouraging feedback in simple English.
    Return only valid JSON.
    """

    client = get_gemini_client()

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=[
            prompt,
            audio_part
        ],
        config=types.GenerateContentConfig(
            system_instruction=instruction,
            response_mime_type="application/json"
        )
    )

    if not response.text:
        raise RuntimeError("Gemini returned an empty response.")

    try:
        result = json.loads(response.text)
    except json.JSONDecodeError as error:
        raise RuntimeError("Invalid JSON returned by Gemini.") from error

    result["score"] = max(
        0,
        min(100, int(float(result.get("score", 0))))
    )

    heard_ok = _norm(result.get("recognized_word")) == _norm(target_word)
    result["pronunciation_ok"] = heard_ok and result["score"] >= MIN_SCORE.get(level, 80)
    if not heard_ok:
        result["score"] = min(result["score"], 40)

    return result
