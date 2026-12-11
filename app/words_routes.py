"""Jeu des mots en images : prononcer un mot, puis relier les sons aux images."""
import json
import random
import re

from flask import jsonify, redirect, render_template, request, session, url_for
from google.genai import types

from app.services.ai_service import MODEL_NAME, get_gemini_client
from app.services.progress import save_answer

WORDS = {"cat": "🐱", "dog": "🐶", "lion": "🦁", "fish": "🐟", "bird": "🐦", "rabbit": "🐰",
         "apple": "🍎", "banana": "🍌", "milk": "🥛", "bread": "🍞", "car": "🚗", "bus": "🚌",
         "ball": "⚽", "book": "📘", "house": "🏠", "sun": "☀️", "moon": "🌙", "tree": "🌳"}


def register_words_routes(app):
    @app.route("/games/words")
    def words_page():
        if "user" not in session:
            return redirect(url_for("login"))
        picked = random.sample(list(WORDS.items()), 8)
        return render_template("games/words_game.html", user=session["user"], words=picked)

    @app.route("/api/words/check", methods=["POST"])
    def words_check():
        if "user" not in session:
            return jsonify({"error": "Please log in."}), 401
        word = request.form.get("word")
        audio = request.files.get("audio")
        if word not in WORDS or not audio:
            return jsonify({"error": "Please try again."}), 400
        prompt = (f'A child learning English tries to say the word "{word}". Listen. Return only JSON: '
                  '{"heard": "what you heard, empty if silent", "correct": true or false}. '
                  "Accept a small accent. Never invent speech.")
        try:
            response = get_gemini_client().models.generate_content(
                model=MODEL_NAME,
                contents=[prompt, types.Part.from_bytes(data=audio.read(), mime_type=audio.mimetype)],
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            result = json.loads(response.text)
            if not re.search("[a-zA-Z]", str(result.get("heard", ""))):
                return jsonify({"error": "I could not hear you."}), 400
        except Exception:
            app.logger.exception("Word check failed")
            return jsonify({"error": "I am busy. Try again."}), 502
        correct = result.get("correct") is True
        if correct:
            save_answer(session["user"], "word-" + word, 0, True)
        return jsonify({"correct": correct})