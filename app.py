from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__)
app.secret_key = "edukids_secret_key_2026"

# Comptes de démonstration + nouveaux inscrits
USERS = {
    "sara": "1234",
    "adam": "1234"
}

@app.route("/", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "").strip()
        action = request.form.get("action")

        if action == "register":
            if username and password:
                USERS[username] = password
                session["user"] = username.capitalize()
                return redirect(url_for("dashboard"))
            error = "Remplis ton prénom et ton mot de passe !"
        else:
            if username in USERS and USERS[username] == password:
                session["user"] = username.capitalize()
                return redirect(url_for("dashboard"))
            error = "Prénom ou mot de passe incorrect ! (Essaie : sara / 1234)"

    return render_template("login.html", error=error)

@app.route("/learn")
def dashboard():
    if "user" not in session:
        return redirect(url_for("login"))
    return render_template("index.html", user=session["user"])

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True)