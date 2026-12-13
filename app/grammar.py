"""Fixed teaching rules, illustrated examples and grammar exercises."""
import base64
import json
import logging
import os
import random
import re
from urllib.request import Request, urlopen
from functools import lru_cache

from google.genai import types
from flask import Blueprint, abort, jsonify, redirect, render_template, request, session, url_for

from app.services.ai_service import MODEL_NAME, get_gemini_client
from app.services.progress import grammar_scores, save_grammar_score

grammar = Blueprint("grammar", __name__, url_prefix="/courses/grammar")

# The teacher reviews these rules. Gemini only supplies illustrated examples.
COURSES = {
    "present-simple": {
        "title": "Present Simple", "icon": "🌞", "color": "yellow",
        "rule": ["For habits, use the ", "base verb", " and add ", "-s or -es", " with he, she or it."],
        "stems": ["She flies", "He reads", "They water"],
        "backup": ["She flies a kite every day.", "He reads a book after school.", "They water the flowers on Sundays."],
        "time": ["every day", "on Sundays", "after school"],
        "choice": ["He reads after school.", "He readed after school.", "He reading after school."],
        "order": "They play in the park", "spoken": "She flies a kite every day.",
    },
    "future-simple": {
        "title": "Future Simple (will)", "icon": "🚀", "color": "blue",
        "rule": ["To say what you think will happen, use ", "will", " followed by the ", "base verb", "."],
        "stems": ["She will fly", "He will read", "They will water"],
        "backup": ["She will fly a kite tomorrow.", "He will read his book after lunch.", "They will water the flowers next week."],
        "time": ["tomorrow", "next week", "after lunch"],
        "choice": ["He will read tomorrow.", "He will reads tomorrow.", "He will reading tomorrow."],
        "order": "They will play after lunch", "spoken": "She will fly a kite tomorrow.",
    },
    "past-continuous": {
        "title": "Past Continuous", "icon": "⏳", "color": "green",
        "rule": ["For an action in progress in the past, use ", "was or were", " and a verb ending in ", "-ing", "."],
        "stems": ["She was flying", "He was reading", "They were watering"],
        "backup": ["She was flying her kite at noon.", "He was reading a story when I arrived.", "They were watering the flowers at ten yesterday."],
        "time": ["at noon", "at ten yesterday", "when I arrived"],
        "choice": ["They were reading at noon.", "They was reading at noon.", "They were read at noon."],
        "order": "He was playing at noon", "spoken": "She was flying a kite at noon.",
    },
}
OBJECTS = [
    ["a kite", "her kite", "a colorful kite"],
    ["a book", "his book", "a story"],
    ["the flowers", "some flowers", "their flowers"],
]
SCENES = ["A girl flying a kite", "A boy reading a book", "Two children watering flowers"]


def variants(course):
    return [[f"{stem} {obj} {time}." for obj in objects for time in course["time"]]
            for stem, objects in zip(course["stems"], OBJECTS)]


def defaults(course):
    return course["backup"]


def course_cards():
    scores = grammar_scores(session["user"])
    cards = []
    previous = None
    for slug, course in COURSES.items():
        cards.append(dict(slug=slug, **course, stars=scores.get(slug, 0),
                          unlocked=previous is None or scores.get(previous, 0) >= 2,
                          previous=COURSES[previous]["title"] if previous else ""))
        previous = slug
    return cards


def allowed(slug):
    if "user" not in session:
        abort(401)
    card = next((c for c in course_cards() if c["slug"] == slug), None)
    if card is None:
        abort(404)
    if not card["unlocked"]:
        abort(403)
    return COURSES[slug]


def generate_examples(slug):
    course = allowed(slug)
    examples = defaults(course)
    options = variants(course)
    prompt = (f"Write three short {course['title']} sentences for children. "
              "For each scene, combine the given subject and verb, one object and one time phrase. "
              "Keep that order and end each sentence with a period. Return a JSON array of strings. "
              + json.dumps(dict(stems=course["stems"], objects=OBJECTS, times=course["time"])))
    try:
        result = get_gemini_client().models.generate_content(
            model=MODEL_NAME, contents=prompt,
            config={"response_mime_type": "application/json", "http_options": {"timeout": 7000}})
        rows = json.loads(result.text)
        if isinstance(rows, list) and len(rows) == 3:
            examples = [row if row in valid else backup
                        for row, valid, backup in zip(rows, options, examples)]
    except (RuntimeError, ValueError, TypeError):
        pass
    except Exception:
        logging.getLogger(__name__).info("Using the illustrated grammar examples")
    return jsonify(examples=examples)


@grammar.get("/<slug>")
def lesson(slug):
    if "user" not in session:
        return redirect(url_for("login"))
    course = allowed(slug)
    choices = random.sample(course["choice"], 3)
    words = course["order"].split()
    mixed = random.sample(words, len(words))
    if mixed == words:
        mixed = words[1:] + words[:1]
    return render_template("grammar.html", course=course, slug=slug, scenes=SCENES,
                           examples=defaults(course), choices=choices, words=mixed)


@lru_cache(maxsize=128)
def voice_clip(text):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("Voice key missing")
    payload = {
        "model": os.getenv("GRAMMAR_TTS_MODEL", "gemini-3.8-flash-tts"),
        "input": [{"type": "user_input", "content": [{"type": "text", "text": text,
                   "annotations": [{"type": "speech_metadata", "style": "warm, slow and clear"}]}]}],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": "Kore"}]},
    }
    req = Request("https://generativelanguage.googleapis.com/v1beta/interactions",
                  data=json.dumps(payload).encode(),
                  headers={"Content-Type": "application/json", "x-goog-api-key": key})
    with urlopen(req, timeout=8) as response:
        steps = json.load(response)["steps"]
    for step in reversed(steps):
        if step["type"] == "model_output":
            for block in step["content"]:
                if block["type"] == "audio" and block.get("data"):
                    return base64.b64decode(block["data"], validate=True)
    raise ValueError("Empty audio")


SAYINGS = {"Amazing!", "Great job!", "Well done!", "Super!", "Good job!", "Nice work!", "Keep trying!",
           "Nice try! Let us play again.", "Nice try! Listen and say it again."}


@grammar.post("/<slug>/voice")
def voice(slug):
    course = allowed(slug)
    text = request.form.get("text", "")
    if text not in SAYINGS and text not in ["".join(course["rule"]), course["spoken"]] and not any(
            text in row for row in variants(course)):
        abort(400)
    try:
        return voice_clip(text), 200, {"Content-Type": "audio/wav"}
    except Exception:
        return jsonify(error="Voice unavailable"), 503


def words_of(text):
    return re.findall(r"[a-z']+", str(text).lower())


def judge_voice(audio, mime, sentence):
    """Demande à Gemini si l'enfant a dit la phrase. Renvoie (ce qui a été entendu, juste ou non)."""
    prompt = (f'A child learning English tries to say: "{sentence}". Listen to the audio. '
              'Return only JSON: {"heard": "exactly what you heard, empty if silent", "correct": true or false}. '
              "Accept a small accent. Never invent speech.")
    result = get_gemini_client().models.generate_content(
        model=MODEL_NAME,
        contents=[prompt, types.Part.from_bytes(data=audio, mime_type=mime)],
        config=types.GenerateContentConfig(response_mime_type="application/json"))
    data = json.loads(result.text)
    heard = str(data.get("heard", "")).strip()
    # Gemini doit dire "juste" ET tous les mots de la phrase doivent avoir été entendus.
    ok = data.get("correct") is True and set(words_of(sentence)) <= set(words_of(heard))
    return heard, ok


@grammar.post("/<slug>/check-voice")
def check_voice(slug):
    course = allowed(slug)
    audio = request.files.get("audio")
    data = audio.read() if audio else b""
    if not data:
        abort(400)
    mime = audio.mimetype if audio.mimetype.startswith(("audio/", "video/")) else "audio/webm"
    try:
        heard, ok = judge_voice(data, mime, course["spoken"])
    except Exception:
        logging.getLogger(__name__).exception("Voice check failed")
        return jsonify(error="Voice check unavailable"), 503
    if ok:  # la bonne réponse est gardée côté serveur, pas envoyée par le navigateur
        session["grammar_voice"] = sorted({*session.get("grammar_voice", []), slug})
    return jsonify(heard=heard, correct=ok)


@grammar.post("/<slug>/finish")
def finish(slug):
    course = allowed(slug)
    form = request.form
    choice = form.get("choice")
    words = form.getlist("word")
    if choice not in course["choice"] or sorted(words) != sorted(course["order"].split()):
        abort(400)
    adult = form.get("adult") == "yes"
    voiced = slug in session.get("grammar_voice", [])
    results = [choice == course["choice"][0], " ".join(words) == course["order"], voiced or adult]
    if voiced:  # la validation vocale sert une seule fois
        session["grammar_voice"] = [x for x in session["grammar_voice"] if x != slug]
    stars = sum(results)
    best = save_grammar_score(session["user"], slug, stars)
    return jsonify(results=results, stars=stars, best=best)
