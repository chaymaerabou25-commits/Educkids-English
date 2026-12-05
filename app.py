import sqlite3

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)

from werkzeug.security import generate_password_hash, check_password_hash

from app.database.connection import get_db_connection

from app.services.ai_service import (
    generate_oral_quiz,
    evaluate_oral_answer
)
app = Flask(__name__, template_folder="app/templates", static_folder="app/static")
app.secret_key = "edukids_secret_key_2026"

@app.route("/", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "").strip()
        action = request.form.get("action")

        if not username or not password:
            error = "Remplis ton prénom et ton mot de passe !"
            return render_template("auth/login.html", error=error)

        conn = get_db_connection()

        if action == "register":
            try:
                password_hash = generate_password_hash(password)
                conn.execute(
                    "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                    (username, password_hash)
                )
                conn.commit()
                session["user"] = username.capitalize()
                conn.close()
                return redirect(url_for("dashboard"))
            except sqlite3.IntegrityError:
                error = "Ce prénom existe déjà ! Choisis-en un autre ou connecte-toi."
        else:
            user = conn.execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()
            if user and check_password_hash(user["password_hash"], password):
                session["user"] = user["username"].capitalize()
                conn.close()
                return redirect(url_for("dashboard"))
            error = "Prénom ou mot de passe incorrect ! (Essaie : sara / 1234)"

        conn.close()

    return render_template("auth/login.html", error=error)

@app.route("/learn")
def dashboard():
    if "user" not in session:
        return redirect(url_for("login"))
    return render_template("main/index.html", user=session["user"])


# ==========================================
# GAME 1 : AI ORAL QUIZ
# ==========================================

@app.route("/games/oral-quiz", methods=["GET", "POST"])
def oral_quiz():

    if "user" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        topic = request.form.get("topic", "").strip()
        level = request.form.get("level", "beginner")

        if level not in ["beginner", "elementary", "intermediate"]:
            level = "beginner"

        try:
            age = int(request.form.get("age", 8))
            number_questions = int(
                request.form.get("number_questions", 3)
            )
        except ValueError:
            age = 8
            number_questions = 3

        if not topic:
            flash("Please enter a topic.")
            return redirect(url_for("oral_quiz"))

        try:
            quiz = generate_oral_quiz(
                topic=topic,
                level=level,
                age=age,
                number_questions=number_questions
            )

            # Sauvegarder temporairement le quiz dans la session
            session["oral_quiz"] = quiz
            session["oral_quiz_index"] = 0
            session["oral_quiz_results"] = []

            return redirect(url_for("oral_quiz_play"))

        except Exception:
            app.logger.exception("Oral quiz generation failed")
            flash("Sorry! The AI could not generate the quiz. Please try again.")
            return redirect(url_for("oral_quiz"))

    return render_template("games/oral_quiz_start.html")


@app.route("/games/oral-quiz/play", methods=["GET", "POST"])
def oral_quiz_play():

    if "user" not in session:
        return redirect(url_for("login"))

    quiz = session.get("oral_quiz")

    if not quiz:
        return redirect(url_for("oral_quiz"))

    questions = quiz["questions"]
    index = session.get("oral_quiz_index", 0)

    if index >= len(questions):
        return redirect(url_for("oral_quiz_result"))

    if request.method == "POST":

        student_answer = request.form.get(
            "student_answer", ""
        ).strip()

        if not student_answer:
            flash("Please write your answer before continuing.")
            return redirect(url_for("oral_quiz_play"))

        question = questions[index]

        try:
            evaluation = evaluate_oral_answer(
                question=question["question"],
                expected_answer=question["expected_answer"],
                student_answer=student_answer,
                level=quiz["level"]
            )

            results = session.get("oral_quiz_results", [])

            results.append({
                "question": question["question"],
                "student_answer": student_answer,
                "expected_answer": question["expected_answer"],
                "evaluation": evaluation
            })

            session["oral_quiz_results"] = results
            session["oral_quiz_index"] = index + 1

            if index + 1 >= len(questions):
                return redirect(url_for("oral_quiz_result"))

            flash(
                f"Your answer has been evaluated! Score: {evaluation['score']}/100"
            )

            return redirect(url_for("oral_quiz_play"))

        except Exception:
            app.logger.exception("Oral answer evaluation failed")
            flash("The answer could not be evaluated. Please try again.")
            return redirect(url_for("oral_quiz_play"))

    return render_template(
        "games/oral_quiz_play.html",
        question=questions[index],
        current=index + 1,
        total=len(questions),
        quiz_title=quiz["title"]
    )


@app.route("/games/oral-quiz/result")
def oral_quiz_result():

    if "user" not in session:
        return redirect(url_for("login"))

    quiz = session.get("oral_quiz")
    results = session.get("oral_quiz_results", [])

    if not quiz or not results:
        return redirect(url_for("oral_quiz"))

    total_score = sum(
        item["evaluation"]["score"] for item in results
    )

    final_score = round(total_score / len(results))

    if final_score >= 85:
        result_label = "Excellent work!"
    elif final_score >= 70:
        result_label = "Good work!"
    elif final_score >= 50:
        result_label = "Keep practicing!"
    else:
        result_label = "Let's practice more!"

    return render_template(
        "games/oral_quiz_result.html",
        quiz=quiz,
        results=results,
        final_score=final_score,
        result_label=result_label
    )

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True)