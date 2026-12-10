"""Jeu « AI Reading » : l'IA lit, l'enfant lit, l'IA corrige, puis compréhension."""
import json
import random
import re

from flask import jsonify, redirect, render_template, request, session, url_for
from google.genai import types

from app.services import answer_check
from app.services.ai_service import MODEL_NAME, get_gemini_client
from app.services.reading_bank import TEXTS

PROMPT = """A child (English level: {level}) reads this text aloud:
"{text}"
Listen to the audio. Return only JSON:
{{"heard": "exactly what the child said",
  "mistakes": [{{"word": "word from the text", "tip": "very short, simple advice"}}]}}
List only words that were skipped, replaced or clearly mispronounced.
Ignore small accent differences. Never invent speech. If silent, "heard" is ""."""


def _words(text):
    return re.findall(r"[a-z']+", str(text).lower())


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
        text_id = random.choice(ids)
        t = TEXTS[text_id]
        return jsonify({
            "id": text_id, "title": t["title"], "text": t["text"],
            # la bonne réponse n'est jamais envoyée au navigateur
            "questions": [{"question": q["question"], "options": q["options"]} for q in t["questions"]],
        })

    @app.route("/api/reading/evaluate", methods=["POST"])
    def reading_evaluate():
        if "user" not in session:
            return jsonify({"error": "Please log in."}), 401
        t = TEXTS.get(request.form.get("id"))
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
            q = TEXTS[data["id"]]["questions"][int(data["number"])]
        except (KeyError, IndexError, TypeError, ValueError):
            return jsonify({"error": "Invalid question."}), 400
        choice = data.get("choice")
        if choice is None:  # réponse dite à voix haute
            said = str(data.get("answer", ""))[:200]
            found = [i for i, o in enumerate(q["options"]) if answer_check.is_correct(said, o)]
            if len(found) != 1:
                return jsonify({"unclear": True})
            choice = found[0]
        return jsonify({"correct": choice == q["answer"], "expected": q["options"][q["answer"]]})