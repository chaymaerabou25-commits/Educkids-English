// EduKids English — outils communs à toutes les pages.
// Chargé par base.html. Donne l'objet global « Kids » :
//   Kids.say(texte, humeur)  -> Foxy parle (humeur : "happy", "oops", "thinking" ou rien)
//   Kids.react(texte)        -> Foxy devine l'humeur toute seule et réagit (son, étoile, confettis)
//   Kids.cheer(texte)        -> bravo : Foxy saute, son joyeux, étoile qui vole
//   Kids.oops(texte)         -> on réessaie : Foxy penche la tête, petit son doux
//   Kids.confetti()          -> pluie de confettis
//   Kids.addStar(n)          -> +n sur le compteur d'étoiles en haut (affichage seulement)
//   Kids.speak(texte, fin)   -> lit le texte en anglais (voix du navigateur)
//   Kids.sound(nom)          -> "win", "oops", "pop", "star"
//
// Dans une page, il suffit d'ajouter data-fox à un élément :
// chaque fois que son texte change, Foxy le dit et réagit.
// (data-fox="quiet" : Foxy le dit, sans son ni effet.)
(function () {
    "use strict";

    const $ = (id) => document.getElementById(id);
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    // ---------- Son on / off (mémorisé dans le navigateur) ----------
    let muted = false;
    try { muted = localStorage.getItem("ek-muted") === "1"; } catch (e) { /* stockage indisponible */ }

    // ---------- Petits sons fabriqués par le navigateur (pas de fichiers) ----------
    const NOTES = {
        win:  [[523, 0], [659, .09], [784, .18], [1047, .27]],
        star: [[1319, 0], [1568, .08]],
        oops: [[392, 0], [330, .16]],
        pop:  [[660, 0]],
    };
    let audio = null;

    function sound(name) {
        if (muted || !NOTES[name]) return;
        try {
            audio = audio || new (window.AudioContext || window.webkitAudioContext)();
            const now = audio.currentTime;
            NOTES[name].forEach(([freq, at]) => {
                const osc = audio.createOscillator();
                const gain = audio.createGain();
                osc.type = name === "oops" ? "triangle" : "sine";
                osc.frequency.value = freq;
                const vol = name === "pop" ? 0.05 : 0.12;
                gain.gain.setValueAtTime(vol, now + at);
                gain.gain.exponentialRampToValueAtTime(0.001, now + at + 0.22);
                osc.connect(gain).connect(audio.destination);
                osc.start(now + at);
                osc.stop(now + at + 0.25);
            });
        } catch (e) { /* pas de son sur ce navigateur : ce n'est pas grave */ }
    }

    // ---------- Voix anglaise ----------
    function speak(text, onEnd, rate) {
        if (!("speechSynthesis" in window) || !text) { if (onEnd) onEnd(); return; }
        window.speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(text);
        u.lang = "en-US";
        u.rate = rate || 0.85;
        if (onEnd) { u.onend = onEnd; u.onerror = onEnd; }
        window.speechSynthesis.speak(u);
    }

    // ---------- Foxy ----------
    let moodTimer = null;

    function setMood(mood) {
        const teacher = $("teacher");
        if (!teacher) return;
        teacher.classList.remove("is-happy", "is-oops", "is-thinking");
        clearTimeout(moodTimer);
        if (!mood) return;
        void teacher.offsetWidth; // relance l'animation
        teacher.classList.add("is-" + mood);
        if (mood !== "thinking") {
            moodTimer = setTimeout(() => teacher.classList.remove("is-" + mood), 1800);
        }
    }

    function say(text, mood) {
        const bubble = $("bubble");
        if (bubble && text) {
            bubble.textContent = text;
            bubble.classList.remove("pop");
            void bubble.offsetWidth;
            bubble.classList.add("pop");
        }
        setMood(mood);
    }

    // Mots qui disent à Foxy comment réagir (le texte des jeux est en anglais).
    const OOPS = /try again|not quite|not this time|answer is|could not|did not|practi[cs]e again|good try|oops|allow the/i;
    const HAPPY = /well done|great|yes!|perfect|excellent|super|bravo|you did it|correct|wow|good job|proud|🎉|⭐|✅/i;
    const BIG = /perfect|superstar|you did it|100\/100|great job|excellent|level complete/i;
    const THINK = /checking|listening|preparing|writing|let me|thinking|\.\.\.$/i;

    function moodOf(text) {
        if (OOPS.test(text)) return "oops";
        if (HAPPY.test(text)) return "happy";
        if (THINK.test(text)) return "thinking";
        return null;
    }

    function cheer(text, big) {
        say(text, "happy");
        sound("win");
        flyStar();
        if (big) confetti();
    }

    function oops(text) {
        say(text, "oops");
        sound("oops");
    }

    function react(text) {
        text = String(text || "").trim();
        if (!text) return;
        const mood = moodOf(text);
        if (mood === "happy") cheer(text, BIG.test(text));
        else if (mood === "oops") oops(text);
        else say(text, mood);
    }

    // ---------- Félicitations à voix haute (fin de partie) ----------
    const PRAISE = {
        top: ["Amazing!", "Great job!", "Well done!", "Super!"],
        good: ["Good job!", "Nice work!"],
        low: ["Keep trying!", "Nice try! Let us play again."]
    };
    let lastPraise = "";
    try { lastPraise = sessionStorage.getItem("ek-praise") || ""; } catch (e) { /* rien */ }

    // praise(score, total, {speaker}) : son + confettis + Foxy félicite à voix haute.
    // Renvoie une promesse qui se termine quand Foxy a fini de parler.
    function praise(score, total, options) {
        const ratio = total ? score / total : 0;
        const list = ratio >= 0.99 ? PRAISE.top : ratio >= 0.6 ? PRAISE.good : PRAISE.low;
        const fresh = list.filter(t => t !== lastPraise);  // jamais deux fois la même de suite
        const text = (fresh.length ? fresh : list)[Math.floor(Math.random() * (fresh.length || list.length))];
        lastPraise = text;
        try { sessionStorage.setItem("ek-praise", text); } catch (e) { /* rien */ }
        if (ratio >= 0.6) cheer(text, ratio >= 0.99); else oops(text);
        if (muted) return Promise.resolve(text);
        const speaker = options && options.speaker;
        return speaker ? Promise.resolve(speaker(text)) : new Promise(done => speak(text, done));
    }

    // ---------- Confettis ----------
    const COLORS = ["#5c9df5", "#ffd45c", "#70d5a0", "#ff9db8", "#9871e8", "#ffb347"];

    function confetti() {
        if (reduceMotion) { flyStar(); return; }
        const box = document.createElement("div");
        box.className = "confetti";
        box.setAttribute("aria-hidden", "true");
        for (let i = 0; i < 80; i++) {
            const piece = document.createElement("i");
            piece.style.left = Math.random() * 100 + "%";
            piece.style.background = COLORS[i % COLORS.length];
            piece.style.setProperty("--d", (Math.random() * 0.6).toFixed(2) + "s");
            piece.style.setProperty("--t", (1.8 + Math.random() * 1.4).toFixed(2) + "s");
            piece.style.setProperty("--r", Math.round(300 + Math.random() * 600) + "deg");
            box.appendChild(piece);
        }
        document.body.appendChild(box);
        setTimeout(() => box.remove(), 3600);
    }

    // Une étoile part de Foxy et vole vers le compteur d'étoiles.
    function flyStar() {
        const pill = document.querySelector(".star-pill");
        const fox = $("fox");
        if (!pill || reduceMotion) { bumpCounter(); return; }
        const from = (fox || document.body).getBoundingClientRect();
        const to = pill.getBoundingClientRect();
        const star = document.createElement("span");
        star.className = "fly-star";
        star.textContent = "⭐";
        star.setAttribute("aria-hidden", "true");
        star.style.left = from.left + from.width / 2 + "px";
        star.style.top = from.top + "px";
        document.body.appendChild(star);
        requestAnimationFrame(() => requestAnimationFrame(() => {
            star.style.transform = "translate(" + (to.left - from.left - from.width / 2) + "px," +
                (to.top - from.top) + "px) scale(.6)";
            star.style.opacity = "0.2";
        }));
        setTimeout(() => { star.remove(); bumpCounter(); sound("star"); }, 900);
    }

    function bumpCounter() {
        const pill = document.querySelector(".star-pill");
        if (!pill) return;
        pill.classList.remove("bump");
        void pill.offsetWidth;
        pill.classList.add("bump");
    }

    function addStar(n) {
        const count = $("star-count");
        if (count) count.textContent = (parseInt(count.textContent, 10) || 0) + (n || 1);
        flyStar();
    }

    // ---------- Surveillance automatique des éléments data-fox ----------
    let lastText = "";
    let lastTime = 0;

    function watch(el) {
        const quiet = el.dataset.fox === "quiet";
        new MutationObserver(() => {
            const text = el.textContent.trim();
            const now = Date.now();
            if (!text || (text === lastText && now - lastTime < 600)) return;
            lastText = text;
            lastTime = now;
            if (quiet) say(text, moodOf(text) === "thinking" ? "thinking" : null);
            else react(text);
        }).observe(el, { childList: true, characterData: true, subtree: true });
    }

    // ---------- Démarrage ----------
    document.addEventListener("DOMContentLoaded", () => {
        document.querySelectorAll("[data-fox]").forEach(watch);

        const toggle = $("sound-toggle");
        if (toggle) {
            const paint = () => {
                toggle.textContent = muted ? "🔇" : "🔊";
                toggle.setAttribute("aria-pressed", String(!muted));
            };
            paint();
            toggle.addEventListener("click", () => {
                muted = !muted;
                try { localStorage.setItem("ek-muted", muted ? "1" : "0"); } catch (e) { /* rien */ }
                paint();
                sound("pop");
            });
        }

        // Petit « pop » quand on appuie sur un gros bouton.
        document.addEventListener("click", (event) => {
            if (event.target.closest(".kids-btn, .icon-btn, .tile")) sound("pop");
        });
    });

    window.Kids = { say, react, cheer, oops, confetti, addStar, speak, sound, praise, mood: setMood };
})();
