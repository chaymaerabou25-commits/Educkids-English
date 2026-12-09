"""Routes des jeux « AI Oral Quiz » et « AI Vocabulary & Listening ».

Principe : l'IA invente les questions UNE fois (quiz_ai.py), Python les vérifie, puis
pendant la partie c'est Python qui corrige (answer_check.py). La bonne réponse ne quitte
jamais le serveur : le navigateur ne reçoit que la question.
"""

import threading
import time

from flask import jsonify, redirect, render_template, request, session, url_for

from app.services import answer_check, quiz_ai, quiz_store

GAMES = {
    "oral-quiz": {
        "title": "AI Oral Quiz",
        "emoji": "🎓",
        "subtitle": "Listen to the question and answer with your voice!",
        "description": "Your AI teacher asks short questions. Say the answer clearly.",
        "mode": "speak",
    },
    "vocabulary-listening": {
        "title": "AI Vocabulary & Listening",
        "emoji": "🎧",
        "subtitle": "Listen to the sentence and choose the right answer!",
        "description": "Listen carefully. You can tap an answer or say it.",
        "mode": "listen",
    },
}

MAX_ATTEMPTS = 2           # 2 points du premier coup, 1 point au deuxième essai
MAX_ANSWER_CHARS = 200
START_COOLDOWN = 3         # secondes minimum entre deux démarrages d'un même joueur
ALLOWED_COUNTS = (3, 5, 8)

_answer_lock = threading.Lock()
_last_start = {}


def _need_login():
    return "user" not in session


def _public_question(kind, quiz):
    """Ce que le navigateur a le droit de voir. Jamais la réponse ni la preuve."""
    item = quiz["items"][quiz["index"]]
    data = {
        "number": quiz["index"] + 1,
        "total": len(quiz["items"]),
        "question": item["question"],
        "attempts_left": MAX_ATTEMPTS - quiz["attempts"],
    }
    if kind == "vocabulary-listening":
        data["sentence"] = item["sentence"]   # nécessaire pour que le navigateur la prononce
        data["options"] = item["options"]
    return data


def _judge(kind, item, payload):
    """True / False, ou None si la réponse ne peut pas être jugée (aucun essai consommé)."""
    if kind == "oral-quiz":
        text = str(payload.get("answer", ""))[:MAX_ANSWER_CHARS]
        if answer_check.is_unclear(text):
            return None
        return answer_check.is_correct(text, item["expected_answer"], item["accepted_answers"])

    # Listening : un clic (choice) ou une réponse dite (answer).
    if "choice" in payload:
        choice = payload["choice"]
        if isinstance(choice, bool) or not isinstance(choice, int) or not 0 <= choice <= 3:
            return None
        return choice == item["correct_index"]
    text = str(payload.get("answer", ""))[:MAX_ANSWER_CHARS]
    if answer_check.is_unclear(text):
        return None
    matches = [i for i, o in enumerate(item["options"]) if answer_check.is_correct(text, o)]
    if len(matches) != 1:     # rien ou plusieurs choix reconnus : on ne devine pas
        return None
    return matches[0] == item["correct_index"]


def _expected_text(kind, item):
    if kind == "oral-quiz":
        return item["expected_answer"]
    return item["options"][item["correct_index"]]


def _label(score):
    if score >= 90:
        return "Superstar! 🌟"
    if score >= 70:
        return "Great job! 👏"
    if score >= 40:
        return "Good try! Keep practising 💪"
    return "Let's try again, you can do it! 🌱"


def register_quiz_routes(app):
    def make_page(kind):
        def page():
            if _need_login():
                return redirect(url_for("login"))
            return render_template(
                "games/quiz_game.html",
                user=session["user"],
                game=GAMES[kind],
                game_slug=kind,
                topics=quiz_ai.TOPICS,
                levels=quiz_ai.LEVELS,
            )
        page.__name__ = "quiz_page_" + kind.replace("-", "_")
        return page

    def make_start(kind):
        def start():
            if _need_login():
                return jsonify({"error": "Please log in first."}), 401
            user = session["user"]
            now = time.time()
            if now - _last_start.get(user, 0) < START_COOLDOWN:
                return jsonify({"error": "Wait a moment, please."}), 429
            _last_start[user] = now

            data = request.get_json(silent=True) or {}
            try:
                count = int(data.get("count", 5))
                age = int(data.get("age", 8))
            except (TypeError, ValueError):
                return jsonify({"error": "Invalid settings."}), 400
            if count not in ALLOWED_COUNTS:
                count = 5
            try:
                items, source = quiz_ai.build_quiz(
                    kind, data.get("topic"), data.get("level"), age=age, count=count
                )
            except ValueError:
                return jsonify({"error": "Invalid topic or level."}), 400

            quiz_id = quiz_store.create(user, kind, data["level"], items)
            quiz = quiz_store.get(quiz_id, user, kind)
            return jsonify({
                "quiz_id": quiz_id,
                "source": source,
                "question": _public_question(kind, quiz),
            })
        start.__name__ = "quiz_start_" + kind.replace("-", "_")
        return start

    def make_answer(kind):
        def answer():
            if _need_login():
                return jsonify({"error": "Please log in first."}), 401
            payload = request.get_json(silent=True) or {}
            with _answer_lock:
                quiz = quiz_store.get(payload.get("quiz_id"), session["user"], kind)
                if quiz is None or quiz["finished"]:
                    return jsonify({"error": "This quiz is over. Start a new one!"}), 404

                item = quiz["items"][quiz["index"]]
                verdict = _judge(kind, item, payload)

                if verdict is None:
                    return jsonify({
                        "status": "unclear",
                        "message": "I did not understand. Try again!",
                        "question": _public_question(kind, quiz),
                    })

                quiz["attempts"] += 1
                history = quiz.setdefault("history", [])

                if verdict:
                    gained = 2 if quiz["attempts"] == 1 else 1
                    quiz["points"] += gained
                    status, message = "correct", "Yes! Well done! 🎉"
                elif quiz["attempts"] < MAX_ATTEMPTS:
                    return jsonify({
                        "status": "retry",
                        "message": "Not quite. Listen to the hint and try again!",
                        "hint": item.get("hint") or item["question"],
                        "question": _public_question(kind, quiz),
                    })
                else:
                    gained = 0
                    status, message = "revealed", "Not this time. Here is the answer."

                history.append({
                    "question": item["question"],
                    "expected": _expected_text(kind, item),
                    "points": gained,
                })
                quiz["index"] += 1
                quiz["attempts"] = 0
                result = {
                    "status": status,
                    "message": message,
                    "expected": _expected_text(kind, item),
                    "explanation": item["explanation"],
                    "points": gained,
                }

                if quiz["index"] >= len(quiz["items"]):
                    quiz["finished"] = True
                    score = round(100 * quiz["points"] / (2 * len(quiz["items"])))
                    result["finished"] = True
                    result["summary"] = {
                        "score": score,
                        "label": _label(score),
                        "review": history,
                    }
                else:
                    result["finished"] = False
                    result["question"] = _public_question(kind, quiz)
                return jsonify(result)
        answer.__name__ = "quiz_answer_" + kind.replace("-", "_")
        return answer

    for kind in GAMES:
        app.add_url_rule("/games/" + kind, view_func=make_page(kind))
        app.add_url_rule("/api/quiz/" + kind + "/start", view_func=make_start(kind), methods=["POST"])
        app.add_url_rule("/api/quiz/" + kind + "/answer", view_func=make_answer(kind), methods=["POST"])
