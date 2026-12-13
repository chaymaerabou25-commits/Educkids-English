// Jeux « AI Oral Quiz » et « AI Vocabulary & Listening ».
// Le navigateur ne connaît JAMAIS la bonne réponse : il envoie ce que l'enfant dit
// (ou le numéro du choix) et le serveur Python corrige.
(function () {
    "use strict";

    const app = document.getElementById("quiz-app");
    if (!app) return;

    const kind = app.dataset.kind;
    const mode = app.dataset.mode;               // "speak" ou "listen"
    const $ = (id) => document.getElementById(id);

    let quizId = null;
    let current = null;
    let busy = false;
    let recognition = null;

    // ---------- petits outils ----------
    function show(el, visible) { el.hidden = !visible; }
    function status(text) { $("game-status").textContent = text || ""; }

    async function postJson(url, body) {
        try {
            const res = await fetch(url, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(body),
            });
            const data = await res.json().catch(() => ({}));
            if (!res.ok) return { error: data.error || "Something went wrong. Try again!" };
            return data;
        } catch (e) {
            return { error: "No connection. Check the server and try again." };
        }
    }

    function speak(text, onEnd) {
        if (!("speechSynthesis" in window)) { if (onEnd) onEnd(); return; }
        window.speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(text);
        u.lang = "en-US";
        u.rate = 0.85;
        if (onEnd) { u.onend = onEnd; u.onerror = onEnd; }
        window.speechSynthesis.speak(u);
    }

    // ---------- affichage d'une question ----------
    function showQuestion(q) {
        current = q;
        $("progress-text").textContent = "Question " + q.number + " of " + q.total;
        $("progress-bar").style.width = Math.round(((q.number - 1) / q.total) * 100) + "%";
        $("question-text").textContent = q.question;
        show($("feedback-panel"), false);
        show($("answer-area"), true);
        $("answer-input").value = "";
        $("mic-status").textContent = "Tap the microphone and speak.";

        const box = $("options");
        box.textContent = "";
        if (mode === "listen") {
            // La phrase n'est PAS affichée : l'enfant doit l'écouter.
            $("question-text").textContent = "Listen carefully, then answer: " + q.question;
            q.options.forEach((text, index) => {
                const b = document.createElement("button");
                b.type = "button";
                b.className = "kids-btn kids-btn-primary";
                b.textContent = text;
                b.addEventListener("click", () => sendAnswer({ choice: index }));
                box.appendChild(b);
            });
            show(box, true);
        } else {
            show(box, false);
        }
        sayCurrent();
    }

    function sayCurrent() {
        if (!current) return;
        if (mode === "listen") {
            speak(current.sentence, () => speak(current.question));
        } else {
            speak(current.question);
        }
    }

    // ---------- envoi d'une réponse ----------
    async function sendAnswer(payload) {
        if (busy || !quizId) return;
        busy = true;
        status("Checking...");
        const data = await postJson(app.dataset.answerUrl, Object.assign({ quiz_id: quizId }, payload));
        busy = false;
        status("");

        if (data.error) { status(data.error); return; }
        if (data.question) current = data.question;

        const panel = $("feedback-panel");
        $("fb-message").textContent = data.message || "";
        $("fb-detail").textContent = "";
        show($("next-btn"), false);
        show(panel, true);

        if (data.status === "unclear") {
            $("fb-detail").textContent = mode === "listen"
                ? "Tap one of the answers or say it clearly."
                : "Say only the answer, for example: \"blue\".";
            return;
        }
        if (data.status === "retry") {
            $("fb-detail").textContent = "Hint: " + data.hint;
            speak(data.hint);
            return;
        }

        // correct ou révélée : la question est terminée
        const detail = (data.status === "revealed" ? "Answer: " + data.expected + ". " : "") + (data.explanation || "");
        $("fb-detail").textContent = detail;
        speak(data.message + " " + (data.explanation || ""));
        $("progress-bar").style.width = Math.round(((current.number) / current.total) * 100) + "%";

        const nextBtn = $("next-btn");
        nextBtn.textContent = data.finished ? "See my score" : "Next";
        nextBtn.onclick = () => {
            if (data.finished) showResult(data.summary);
            else showQuestion(data.question);
        };
        show(nextBtn, true);
        show($("options"), false);
        show($("answer-area"), false);
    }

    function showResult(summary) {
        show($("game-panel"), false);
        show($("result-panel"), true);
        $("final-score").textContent = summary.score + "/100";
        $("final-label").textContent = summary.label;
        const review = $("review");
        review.textContent = "";
        summary.review.forEach((r, i) => {
            const p = document.createElement("p");
            const ok = r.points > 0;
            p.className = ok ? "quiz-ok" : "quiz-bad";
            p.textContent = (ok ? "✅ " : "❌ ") + (i + 1) + ". " + r.question + " → " + r.expected;
            review.appendChild(p);
        });
        Kids.praise(summary.score, 100);
    }

    // ---------- micro ----------
    function setupMic() {
        const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SR) {
            $("mic-btn").hidden = true;
            $("mic-status").textContent = "Your browser has no microphone support (use Chrome). Type your answer.";
            return;
        }
        recognition = new SR();
        recognition.lang = "en-US";
        recognition.interimResults = false;
        recognition.maxAlternatives = 1;     // stricte : on ne garde que la meilleure transcription

        recognition.onresult = (event) => {
            const text = event.results[0][0].transcript;
            $("mic-status").textContent = "I heard: " + text;
            sendAnswer({ answer: text });
        };
        recognition.onerror = () => { $("mic-status").textContent = "I could not hear you. Try again or type."; };
        recognition.onend = () => { $("mic-btn").disabled = false; };

        $("mic-btn").addEventListener("click", () => {
            if (busy) return;
            window.speechSynthesis && window.speechSynthesis.cancel();
            $("mic-btn").disabled = true;
            $("mic-status").textContent = "Listening...";
            try { recognition.start(); } catch (e) { $("mic-btn").disabled = false; }
        });
    }

    // ---------- démarrage ----------
    async function startQuiz() {
        if (busy) return;
        busy = true;
        $("start-btn").disabled = true;
        status("Your AI teacher is preparing the quiz...");
        const data = await postJson(app.dataset.startUrl, {
            topic: $("topic").value,
            level: $("level").value,
            count: parseInt($("count").value, 10),
        });
        busy = false;
        $("start-btn").disabled = false;
        if (data.error) { status(data.error); return; }

        status("");
        quizId = data.quiz_id;
        $("source-badge").textContent = data.source === "gemini"
            ? "Questions made by AI ✨"
            : "Questions from the backup bank 📚";
        show($("setup-panel"), false);
        show($("result-panel"), false);
        show($("game-panel"), true);
        show($("answer-area"), true);
        showQuestion(data.question);
    }

    $("start-btn").addEventListener("click", startQuiz);
    $("listen-btn").addEventListener("click", sayCurrent);
    $("send-btn").addEventListener("click", () => {
        const text = $("answer-input").value.trim();
        if (text) sendAnswer({ answer: text });
    });
    $("answer-input").addEventListener("keydown", (e) => {
        if (e.key === "Enter") { e.preventDefault(); $("send-btn").click(); }
    });
    $("again-btn").addEventListener("click", () => {
        show($("result-panel"), false);
        show($("setup-panel"), true);
        $("source-badge").textContent = "";
    });

    setupMic();
})();
