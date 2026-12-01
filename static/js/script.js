const words = ["Apple", "Lion", "Rainbow", "Rocket", "Elephant", "Star"];
let currentIndex = 0;
let stars = 0;

function speakWord(word) {
    const utterance = new SpeechSynthesisUtterance(word);
    utterance.lang = "en-US";
    utterance.rate = 0.9;
    window.speechSynthesis.speak(utterance);
}

function speakCurrentTarget() {
    speakWord(words[currentIndex]);
}

function nextWord() {
    currentIndex = (currentIndex + 1) % words.length;
    document.getElementById("target-word").innerText = words[currentIndex];
    document.getElementById("voice-feedback").innerText = "Nouveau mot ! À toi de le prononcer 🎤";
    document.getElementById("voice-feedback").style.background = "#f8f9fa";
}

function startVoiceCheck() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    const feedback = document.getElementById("voice-feedback");

    if (!SpeechRecognition) {
        feedback.innerText = "⚠️ Ton navigateur ne supporte pas le micro (utilise Chrome ou Edge).";
        return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = "en-US";
    recognition.interimResults = false;

    feedback.innerText = "🎧 J'écoute... Dis le mot : " + words[currentIndex];
    feedback.style.background = "#e7f5ff";

    recognition.onresult = function(event) {
        const spoken = event.results[0][0].transcript.trim().toLowerCase();
        const target = words[currentIndex].toLowerCase();

        if (spoken.includes(target)) {
            stars += 1;
            document.getElementById("stars-count").innerText = stars;
            feedback.innerText = `🎉 Bravo ! Tu as bien dit "${words[currentIndex]}" (+1 ⭐)`;
            feedback.style.background = "#d3f9d8";
        } else {
            feedback.innerText = `😅 J'ai entendu "${spoken}". Réessaie de dire "${words[currentIndex]}" !`;
            feedback.style.background = "#ffe3e3";
        }
    };

    recognition.onerror = function() {
        feedback.innerText = "❌ Micro non détecté ou autorisation refusée. Vérifie ton micro !";
        feedback.style.background = "#ffe3e3";
    };

    recognition.start();
}