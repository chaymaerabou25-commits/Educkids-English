import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from app.database.connection import get_db_connection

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

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True)