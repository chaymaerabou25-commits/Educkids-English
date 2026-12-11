"""Jeu « AI Reading » : l'IA lit, l'enfant lit, l'IA corrige, puis compréhension."""
import json
import random
import re
import secrets

from flask import jsonify, redirect, render_template, request, session, url_for
from google.genai import types

from app.services import answer_check
from app.services.ai_service import MODEL_NAME, generate_json, get_gemini_client
from app.services.progress import save_answer
from app.services.reading_bank import TEXTS

BLOCKED = {"kill", "gun", "blood", "die", "dead", "drug", "drugs", "sex", "hate"}

PROMPT = """A child (English level: {level}) reads this text aloud:
"{text}"
Listen to the audio. Return only JSON:
{{"heard": "exactly what the child said",
  "mistakes": [{{"word": "word from the text", "tip": "very short, simple advice"}}]}}
List only words that were skipped, replaced or clearly mispronounced.
Ignore small accent differences. Never invent speech. If silent, "heard" is ""."""


def _words(text):
    return re.findall(r"[a-z']+", str(text).lower())


STORIES = {}  # histoires générées, gardées côté serveur
THEMES = ["animals", "food", "school", "family", "the park", "the beach", "toys",
          "weather", "a birthday", "the farm", "space", "sports"]
SIZES = {"beginner": "4 very short sentences, present tense",
         "elementary": "5 simple sentences",
         "intermediate": "6 sentences, some in the past tense"}


def new_story(level, old_titles):
    """Demande à Gemini une histoire nouvelle et vérifie sa forme."""
    prompt = f"""Write a new story for a child aged 6 to 12 learning English.
Theme: {random.choice(THEMES)}. Length: {SIZES[level]}.
Do not reuse these titles: {old_titles}.
Add 3 comprehension questions answered by the story, each with 3 short, different options.
JSON: {{"title": "", "text": "", "questions": [{{"question": "", "options": ["", "", ""], "answer": 0}}]}}
"answer" is the position (0, 1 or 2) of the only correct option."""
    s = generate_json(prompt, "You are a kind English teacher. Return only JSON.")
    questions = [{"question": str(q["question"]), "options": [str(o) for o in q["options"]],
                  "answer": int(q["answer"])} for q in s["questions"]]
    if not _words(s["text"]) or not questions or any(
            len(set(q["options"])) != 3 or q["answer"] not in (0, 1, 2) for q in questions):
        raise ValueError("Invalid story")
    everything = [s["title"], s["text"]] + [x for q in questions for x in [q["question"], *q["options"]]]
    if BLOCKED & set(_words(" ".join(map(str, everything)))):
        raise ValueError("Unsafe story")
    return {"level": level, "title": str(s["title"]), "text": " ".join(str(s["text"]).split()),
            "questions": questions}


def register_reading_routes(app):
    @app.route("/games/reading")
    def reading_page():
        if "user" not in session:
            return redirect(url_for("login"))
        return render_template("games/reading_game.html", user=session["user"])

    @app.route("/api/reading/start", methods=["POST"])
    def reading_start():
        if "user" not in session:
            return jsonify({"error": "Please log in."}), 401
        level = (request.get_json(silent=True) or {}).get("level")
        ids = [k for k, t in TEXTS.items() if t["level"] == level]
        if not ids:
            return jsonify({"error": "Invalid level."}), 400
        old = session.get("story_titles", [])
        try:
            t = new_story(level, old)
            text_id = secrets.token_urlsafe(8)
            STORIES[text_id] = t
            while len(STORIES) > 300:
                STORIES.pop(next(iter(STORIES)))
        except Exception:
            app.logger.exception("Story generation failed")
            text_id = random.choice(ids)  # secours : textes de reading_bank.py
            t = TEXTS[text_id]
        session["story_titles"] = (old + [t["title"]])[-8:]
        return jsonify({
            "id": text_id, "title": t["title"], "text": t["text"],
            # la bonne réponse n'est jamais envoyée au navigateur
            "questions": [{"question": q["question"], "options": q["options"]} for q in t["questions"]],
        })

    @app.route("/api/reading/evaluate", methods=["POST"])
    def reading_evaluate():
        if "user" not in session:
            return jsonify({"error": "Please log in."}), 401
        key = request.form.get("id")
        t = STORIES.get(key) or TEXTS.get(key)
        audio = request.files.get("audio")
        if not t or not audio:
            return jsonify({"error": "Missing text or audio."}), 400
        try:
            response = get_gemini_client().models.generate_content(
                model=MODEL_NAME,
                contents=[PROMPT.format(level=t["level"], text=t["text"]),
                          types.Part.from_bytes(data=audio.read(), mime_type=audio.mimetype)],
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            result = json.loads(response.text)
            if not _words(result.get("heard", "")):
                return jsonify({"error": "I could not hear you. Please read again."}), 400
            words = _words(t["text"])
            mistakes = [{"word": str(m.get("word", "")), "tip": str(m.get("tip", ""))}
                        for m in result.get("mistakes", [])
                        if set(_words(m.get("word"))) & set(words)]
        except Exception:
            app.logger.exception("Reading evaluation failed")
            return jsonify({"error": "The AI teacher is busy. Please try again."}), 502
        score = max(0, round(100 * (1 - len(mistakes) / len(words))))
        return jsonify({"score": score, "mistakes": mistakes})

    @app.route("/api/reading/answer", methods=["POST"])
    def reading_answer():
        if "user" not in session:
            return jsonify({"error": "Please log in."}), 401
        data = request.get_json(silent=True) or {}
        try:
            q = (STORIES.get(data["id"]) or TEXTS[data["id"]])["questions"][int(data["number"])]
        except (KeyError, IndexError, TypeError, ValueError):
            return jsonify({"error": "Invalid question."}), 400
        choice = data.get("choice")
        if choice is None:  # réponse dite à voix haute
            said = str(data.get("answer", ""))[:200]
            found = [i for i, o in enumerate(q["options"]) if answer_check.is_correct(said, o)]
            if len(found) != 1:
                return jsonify({"unclear": True})
            choice = found[0]
        save_answer(session["user"], str(data["id"]), int(data["number"]), choice == q["answer"])
        return jsonify({"correct": choice == q["answer"], "expected": q["options"][q["answer"]]})