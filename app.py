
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
from app.services.ai_service import get_gemini_client
from app.services.progress import get_stats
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
# 3. COURSES PAGE
# ==========================================

@app.route("/courses")
def courses_home():

    if "user" not in session:
        return redirect(url_for("login"))

    return render_template(
        "main/courses.html",
        grammar_courses=course_cards(),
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
    payload = request.get_json(silent=True)
    if isinstance(payload, dict) and "grammar_course" in payload:
        return generate_examples(payload["grammar_course"])
    try:
        data = request.get_json() or {}

        level = data.get("level", "beginner")
        topic = data.get("topic", "animals")

        prompt = f"""
        You are a friendly English teacher for children.
        Create one original English lesson.
        Level: {level}
        Topic: {topic}

        Return ONLY valid JSON with these keys:
        sentence: a short English sentence
        question: a question about the sentence
        answers: an array of exactly 3 possible answers
        correct_answer: the correct answer
        """

        response = get_gemini_client().models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={"response_mime_type": "application/json"}
        )

        lesson = json.loads(response.text)

        return jsonify(lesson)

    except Exception as e:
        app.logger.exception("Lesson generation failed")
        return jsonify({"error": str(e)}), 500
# ==========================================
# ENGLISH AI LESSON
# ==========================================

@app.route("/lesson")
def english_lesson():

    if "user" not in session:
        return redirect(url_for("login"))

    return render_template(
        "lesson.html",
        user=session["user"]
    )
if __name__ == "__main__":

    app.run(debug=True)
