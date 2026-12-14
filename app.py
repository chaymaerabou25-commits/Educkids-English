
import sqlite3
import os
import json

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    jsonify
)
from app.grammar import grammar, course_cards, generate_examples
from app.services.ai_service import get_gemini_client, generate_json
from app.services.progress import get_stats, save_answer
from app.words_routes import register_words_routes
from dotenv import load_dotenv
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from app.database.connection import get_db_connection
from app.database.init_db import create_tables
from app.services.ai_service import (
    generate_pronunciation_activity,
    evaluate_pronunciation_audio
)
from app.services.word_bank import pick_word
from app.quiz_routes import register_quiz_routes
from app.reading_routes import register_reading_routes
# ==========================================
# FLASK CONFIGURATION
# ==========================================

app = Flask(
    __name__,
    template_folder="app/templates",
    static_folder="app/static"
)
load_dotenv()
app.secret_key = os.getenv("SECRET_KEY", "edukids_secret_key_2026")
create_tables()

app.register_blueprint(grammar)

app.config["MAX_CONTENT_LENGTH"] = 6 * 1024 * 1024
register_quiz_routes(app)
register_reading_routes(app)
register_words_routes(app)


# Le compteur ⭐ de la barre du haut (base.html) est disponible sur toutes les pages.
@app.context_processor
def inject_my_stars():
    if "user" not in session:
        return {}
    try:
        return {"my_stars": get_stats(session["user"])["stars"]}
    except Exception:
        app.logger.exception("Could not read the stars")
        return {"my_stars": 0}


# ==========================================
# 1. LOGIN AND REGISTRATION
# ==========================================

@app.route("/", methods=["GET", "POST"])
def login():

    error = None

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        ).strip()

        action = request.form.get("action")

        if not username or not password:
            error = "Remplis ton prénom et ton mot de passe !"
            return render_template(
                "auth/login.html",
                error=error
            )

        conn = get_db_connection()

        if action == "register":

            try:
                password_hash = generate_password_hash(password)

                conn.execute(
                    """
                    INSERT INTO users (username, password_hash)
                    VALUES (?, ?)
                    """,
                    (username, password_hash)
                )

                conn.commit()

                session["user"] = username.capitalize()

                conn.close()

                return redirect(url_for("dashboard"))

            except sqlite3.IntegrityError:

                error = (
                    "Ce prénom existe déjà ! "
                    "Choisis-en un autre ou connecte-toi."
                )

        else:

            user = conn.execute(
                "SELECT * FROM users WHERE username = ?",
                (username,)
            ).fetchone()

            if user and check_password_hash(
                user["password_hash"],
                password
            ):

                session["user"] = user["username"].capitalize()

                conn.close()

                return redirect(url_for("dashboard"))

            error = "Prénom ou mot de passe incorrect !"

        conn.close()

    return render_template(
        "auth/login.html",
        error=error
    )


# ==========================================
# 2. STUDENT DASHBOARD
# ==========================================

@app.route("/learn")
def dashboard():

    if "user" not in session:
        return redirect(url_for("login"))

    return render_template(
        "main/index.html",
        user=session["user"],
        stats=get_stats(session["user"])
    )

# ==========================================
# ADDITIVE KIDS LESSON LIBRARY
# ==========================================
LESSON_LIBRARY_PATH = os.path.join(app.static_folder, "data", "lessons.json")

def load_lesson_library():
    with open(LESSON_LIBRARY_PATH, encoding="utf-8") as lesson_file:
        return json.load(lesson_file)

LESSON_CATEGORIES = [
    {"slug": "alphabet", "title": "Alphabet", "emoji": "🔤", "bg": "#eaf2ff", "description": "Letters and first sounds."},
    {"slug": "numbers", "title": "Numbers", "emoji": "🔢", "bg": "#fff3d9", "description": "Count from one to ten."},
    {"slug": "colors", "title": "Colors", "emoji": "🎨", "bg": "#fce9f1", "description": "Discover colors around you."},
    {"slug": "animals", "title": "Animals", "emoji": "🦁", "bg": "#e6f6eb", "description": "Meet friendly animals."},
    {"slug": "family", "title": "Family", "emoji": "👨‍👩‍👧", "bg": "#f1eaff", "description": "Talk about your family."},
    {"slug": "food", "title": "Fruits & Food", "emoji": "🍎", "bg": "#fff0e2", "description": "Name food and fruit."},
    {"slug": "body", "title": "Body", "emoji": "🧍", "bg": "#e6f4ff", "description": "Learn parts of the body."},
    {"slug": "routine", "title": "Daily Routine", "emoji": "⏰", "bg": "#fff6dc", "description": "Talk about your day."},
    {"slug": "stories", "title": "Stories", "emoji": "📚", "bg": "#f0eaff", "description": "Listen to tiny stories."},
    {"slug": "songs", "title": "Songs", "emoji": "🎵", "bg": "#e8f8f1", "description": "Learn with rhythm."},
    {"slug": "grammar", "title": "Grammar", "emoji": "✏️", "bg": "#edf0ff", "description": "Build simple sentences."},
    {"slug": "conversation", "title": "Conversation", "emoji": "💬", "bg": "#e9f7ff", "description": "Practise friendly English."},
]

# ==========================================
# 3. COURSES PAGE
# ==========================================

@app.route("/courses")
def courses_home():

    if "user" not in session:
        return redirect(url_for("login"))

    return render_template(
        "main/courses.html",
        grammar_courses=course_cards(),
        lesson_categories=LESSON_CATEGORIES,
        user=session["user"]
    )


# ==========================================
# 4. GAMES PAGE
# ==========================================

@app.route("/games")
def games_home():

    if "user" not in session:
        return redirect(url_for("login"))

    return render_template(
        "games/index.html",
        user=session["user"]
    )

# ==========================================
# AI PRONUNCIATION - GENERATE A WORD
# ==========================================

@app.route("/games/pronunciation/start", methods=["POST"])
def start_pronunciation():

    if "user" not in session:
        return jsonify({"error": "Please log in."}), 401

    data = request.get_json(silent=True) or {}

    topic = str(data.get("topic", "Everyday English")).strip()
    level = str(data.get("level", "beginner")).strip()

    try:
        age = int(data.get("age", 8))
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid age."}), 400

    if not topic or len(topic) > 50:
        return jsonify({"error": "Invalid topic."}), 400

    if level not in ["beginner", "elementary", "intermediate"]:
        return jsonify({"error": "Invalid level."}), 400

    if not 6 <= age <= 12:
        return jsonify({"error": "Age must be between 6 and 12."}), 400

    try:
        recent = session.get("recent_words", [])
        word = pick_word(level, topic, recent)

        activity = generate_pronunciation_activity(
            word=word,
            level=level,
            age=age
        )

        session["recent_words"] = (recent + [word])[-10:]
        session["pronunciation_activity"] = activity
        session["pronunciation_level"] = level

        return jsonify({
            "success": True,
            "activity": activity
        })

    except Exception:
        app.logger.exception("Pronunciation activity generation failed")

        return jsonify({
            "error": "The AI teacher could not prepare a word. Please try again."
        }), 502


# ==========================================
# AI PRONUNCIATION - EVALUATE AUDIO
# ==========================================

@app.route("/games/pronunciation/evaluate", methods=["POST"])
def evaluate_pronunciation():

    if "user" not in session:
        return jsonify({"error": "Please log in."}), 401

    activity = session.get("pronunciation_activity")

    if not activity:
        return jsonify({
            "error": "Please generate a word before recording."
        }), 400

    audio_file = request.files.get("audio")

    if not audio_file:
        return jsonify({
            "error": "No audio recording was received."
        }), 400

    audio_bytes = audio_file.read(5 * 1024 * 1024 + 1)

    if not audio_bytes:
        return jsonify({
            "error": "The audio recording is empty."
        }), 400

    if len(audio_bytes) > 5 * 1024 * 1024:
        return jsonify({
            "error": "The recording is too large. Try a shorter recording."
        }), 413

    mime_type = audio_file.mimetype

    try:
        evaluation = evaluate_pronunciation_audio(
            audio_bytes=audio_bytes,
            mime_type=mime_type,
            target_word=activity["word"],
            level=session.get("pronunciation_level", "beginner")
        )

        session["pronunciation_attempts"] = (
            session.get("pronunciation_attempts", 0) + 1
        )

        return jsonify({
            "success": True,
            "evaluation": evaluation,
            "attempts": session["pronunciation_attempts"]
        })

    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    except Exception:
        app.logger.exception("Audio evaluation failed")

        return jsonify({
            "error": "The AI teacher could not evaluate your recording. Please try again."
        }), 502


# ==========================================
# 5. THREE AI VOICE GAMES
# ==========================================

@app.route("/games/<game_slug>")
def voice_game(game_slug):

    if "user" not in session:
        return redirect(url_for("login"))

    games = {

        "pronunciation": {
            "title": "AI Pronunciation",
            "emoji": "🎤",
            "subtitle": "Listen, repeat and improve your pronunciation!",
            "description": (
                "Your AI teacher says a word. "
                "Listen carefully, repeat it and receive pronunciation feedback."
            ),
            "color": "blue"
        },

        "oral-quiz": {
            "title": "AI Oral Quiz",
            "emoji": "🎓",
            "subtitle": "Listen to questions and answer with your voice!",
            "description": (
                "Your AI teacher asks questions, "
                "listens to your answers and gives you friendly feedback."
            ),
            "color": "yellow"
        },

        "vocabulary-listening": {
            "title": "AI Vocabulary & Listening",
            "emoji": "🎧",
            "subtitle": "Listen, discover words and understand English!",
            "description": (
                "Listen to English words and sentences, "
                "identify their meanings and answer your AI teacher orally."
            ),
            "color": "green"
        }

    }

    game = games.get(game_slug)

    if game is None:
        return redirect(url_for("games_home"))

    return render_template(
        "games/voice_game.html",
        user=session["user"],
        game=game,
        game_slug=game_slug
    )


# ==========================================
# 6. LOGOUT
# ==========================================

@app.route("/logout")
def logout():

    session.pop("user", None)

    return redirect(url_for("login"))


# ==========================================
# RUN FLASK
# ==========================================


@app.route("/api/generate-lesson", methods=["POST"])
def generate_lesson():
    data = request.get_json(silent=True) or {}
    if "grammar_course" in data:
        return generate_examples(data["grammar_course"])

    if "user" not in session:
        return jsonify({"error": "Please log in."}), 401

    topic = str(data.get("topic", "animals")).strip().lower()
    level = str(data.get("level", "beginner")).strip().lower()
    allowed_topics = {item["slug"] for item in LESSON_CATEGORIES}
    if topic not in allowed_topics or level not in {"beginner", "elementary"}:
        return jsonify({"error": "Choose a valid topic and level."}), 400

    prompt = f"""
Create a complete English mini-lesson for children aged 5 to 10.
Topic: {topic}
Level: {level}
Return one JSON object with:
{{
 "title":"short title",
 "description":"one simple sentence",
 "vocabulary":[{{"word":"word","sentence":"very simple example","image":"one relevant emoji"}}],
 "exercises":[
   {{"sentence":"short sentence to listen to","question":"simple question","answers":["A","B","C"],"correct":"A","hint":"short helpful hint"}},
   {{"sentence":"short sentence to listen to","question":"simple question","answers":["A","B","C"],"correct":"A","hint":"short helpful hint"}}
 ],
 "quiz":{{"question":"one final question","answers":["A","B","C"],"correct":"A","hint":"short hint"}}
}}
Requirements: exactly 3 vocabulary items, 2 exercises and 1 quiz. Exactly 3 different answer choices per question. Use simple, positive, age-appropriate English.
"""
    instruction = "You are Foxy, a kind and patient English teacher for children aged 5 to 10. Return valid JSON only."
    try:
        lesson = generate_json(prompt, instruction)
        if not isinstance(lesson.get("vocabulary"), list) or len(lesson["vocabulary"]) != 3:
            raise ValueError("Invalid vocabulary")
        if not isinstance(lesson.get("exercises"), list) or len(lesson["exercises"]) != 2:
            raise ValueError("Invalid exercises")
        if not isinstance(lesson.get("quiz"), dict):
            raise ValueError("Invalid quiz")
        for question in lesson["exercises"] + [lesson["quiz"]]:
            answers = question.get("answers")
            if not isinstance(answers, list) or len(answers) != 3 or len(set(answers)) != 3:
                raise ValueError("Invalid answer choices")
            if question.get("correct") not in answers:
                raise ValueError("Invalid correct answer")
        lesson["slug"] = topic
        lesson["title"] = str(lesson.get("title") or topic.title())[:80]
        lesson["description"] = str(lesson.get("description") or "Let's learn together!")[:180]
        session["active_ai_lesson"] = {"topic": topic, "lesson": lesson}
        return jsonify(lesson)
    except Exception:
        app.logger.exception("AI lesson generation failed")
        return jsonify({"error": "AI lesson is temporarily unavailable. The ready-made lesson is still available."}), 503


@app.route("/api/lesson/select", methods=["POST"])
def select_ready_made_lesson():
    if "user" not in session:
        return jsonify({"error": "Please log in."}), 401
    data = request.get_json(silent=True) or {}
    topic = str(data.get("topic", "")).lower()
    if topic not in {item["slug"] for item in LESSON_CATEGORIES}:
        return jsonify({"error": "Invalid lesson topic."}), 400
    session.pop("active_ai_lesson", None)
    return jsonify({"success": True})


@app.route("/api/lesson/answer", methods=["POST"])
def lesson_answer():
    if "user" not in session:
        return jsonify({"error": "Please log in."}), 401
    data = request.get_json(silent=True) or {}
    topic = str(data.get("topic", "")).lower()
    kind = str(data.get("kind", "exercise"))
    try:
        number = int(data.get("number"))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid question."}), 400
    if topic not in {item["slug"] for item in LESSON_CATEGORIES} or kind not in {"exercise", "quiz"}:
        return jsonify({"error": "Invalid lesson activity."}), 400
    try:
        active = session.get("active_ai_lesson") or {}
        if active.get("topic") == topic:
            lesson = active["lesson"]
        else:
            lesson = load_lesson_library()[topic]
        question = lesson["quiz"] if kind == "quiz" else lesson["exercises"][number]
        if kind == "quiz":
            star_number = 3
        else:
            star_number = number
        answer = str(data.get("answer", ""))[:120]
        correct = answer == str(question.get("correct", ""))
        if correct:
            save_answer(session["user"], "lesson:" + topic, star_number, True)
        return jsonify({
            "correct": correct,
            "expected": question.get("correct", ""),
            "hint": question.get("hint", ""),
            "feedback": "Excellent! You earned a star!" if correct else "Good try! Listen and try again."
        })
    except (KeyError, IndexError, TypeError):
        return jsonify({"error": "This lesson activity could not be found."}), 404


# ==========================================
# ENGLISH AI LESSON
# ==========================================

@app.route("/lesson")
def english_lesson():

    if "user" not in session:
        return redirect(url_for("login"))

    selected_category = request.args.get("category", "animals").lower()
    if selected_category not in {item["slug"] for item in LESSON_CATEGORIES}:
        selected_category = "animals"
    return render_template(
        "lesson.html",
        user=session["user"],
        lesson_categories=LESSON_CATEGORIES,
        selected_category=selected_category
    )
if __name__ == "__main__":

    app.run(debug=True)
