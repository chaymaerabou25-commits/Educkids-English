
const fallbackLessons = [
    {
        sentence: "The little rabbit is eating a big red apple.",
        question: "What is the rabbit eating?",
        answers: ["An apple", "A banana", "A cake"],
        correct: "An apple"
    },
    {
        sentence: "The happy dog is playing with a blue ball.",
        question: "What is the dog playing with?",
        answers: ["A book", "A blue ball", "A toy car"],
        correct: "A blue ball"
    },
    {
        sentence: "The little girl is reading a story in her room.",
        question: "Where is the girl reading?",
        answers: ["In the garden", "At school", "In her room"],
        correct: "In her room"
    }
];

let currentLesson = fallbackLessons[0];

function displayLesson(lesson) {
    currentLesson = lesson;

    document.getElementById("sentence").textContent = lesson.sentence;
    document.getElementById("question").textContent = lesson.question;
    document.getElementById("feedback").textContent = "";

    const answers = document.getElementById("answers");
    answers.innerHTML = "";

    lesson.answers.forEach(answer => {
        const button = document.createElement("button");
        button.className = "kids-btn answer-btn";
        button.textContent = answer;

        button.onclick = () => checkAnswer(answer, button);
        answers.appendChild(button);
    });
}

function listenSentence() {
    if (!("speechSynthesis" in window)) {
        alert("Audio is not supported by your browser.");
        return;
    }

    speechSynthesis.cancel();

    const speech = new SpeechSynthesisUtterance(
        currentLesson.sentence
    );

    speech.lang = "en-US";
    speech.rate = 0.85;
    speech.pitch = 1.1;

    speechSynthesis.speak(speech);
}

function checkAnswer(answer, clickedButton) {
    const feedback = document.getElementById("feedback");

    document.querySelectorAll(".answer-btn").forEach(button => {
        button.disabled = true;
    });

    if (answer === currentLesson.correct) {
        feedback.textContent = "🎉 Excellent! Foxy is proud of you!";
        feedback.style.color = "#20a56b";
    } else {
        feedback.textContent =
            "😊 Good try! Let's listen and try again in the next lesson.";
        feedback.style.color = "#e58b35";
    }
}

async function generateSentence() {
    const button = document.querySelector(".new-btn");
    button.disabled = true;
    button.textContent = "🦊 Foxy is preparing a new lesson...";

    try {
        const response = await fetch("/api/generate-lesson", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                level: "beginner",
                topic: "animals"
            })
        });

        if (!response.ok) {
            throw new Error("AI service unavailable");
        }

        const lesson = await response.json();
        // Le serveur envoie "correct_answer" : on le range dans "correct".
        lesson.correct = lesson.correct || lesson.correct_answer;

        if (
            !lesson.sentence ||
            !lesson.question ||
            !Array.isArray(lesson.answers) ||
            lesson.answers.length < 2 ||
            !lesson.answers.includes(lesson.correct)
        ) {
            throw new Error("Invalid lesson format");
        }

        displayLesson(lesson);

    } catch (error) {
        console.error(error);

        const availableLessons = fallbackLessons.filter(
            lesson => lesson.sentence !== currentLesson.sentence
        );

        const nextLesson = availableLessons[
            Math.floor(Math.random() * availableLessons.length)
        ];

        displayLesson(nextLesson);

        document.getElementById("feedback").textContent =
            "Foxy is using a practice lesson. AI is temporarily unavailable.";
    } finally {
        button.disabled = false;
        button.textContent = "✨ Give me a new sentence!";
    }
}

displayLesson(currentLesson);
// CHILD AVATAR SELECTION

const avatarButtons = document.querySelectorAll(".avatar-btn");

avatarButtons.forEach(button => {

    button.addEventListener("click", () => {

        // Remove previous selection
        avatarButtons.forEach(btn => {
            btn.classList.remove("selected");
        });

        // Select new avatar
        button.classList.add("selected");

        const avatar = button.dataset.avatar;

        document.getElementById("teacher-avatar").textContent = avatar;

        document.getElementById("teacher-message").textContent =
            "Hello! I'm your learning buddy. Let's learn English together!";
    });

});