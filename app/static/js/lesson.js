(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const categorySelect = $("lesson-category");
  if (!categorySelect) return;

  let library = {};
  let activeLesson = null;
  let activeCategory = categorySelect.value || "animals";
  let exerciseIndex = 0;
  let wrongAttempts = 0;
  let answered = new Set();
  let audioUnlocked = false;
  let audioContext = null;
  let quizAnswered = false;

  function unlockAudio() {
    if (audioUnlocked) return;
    audioUnlocked = true;
    try {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (Ctx) {
        audioContext = audioContext || new Ctx();
        if (audioContext.state === "suspended") audioContext.resume();
      }
      if ("speechSynthesis" in window) {
        const u = new SpeechSynthesisUtterance("Hello!");
        u.lang = "en-US"; u.volume = 0;
        speechSynthesis.speak(u);
      }
    } catch (_) { /* The visible controls will explain unavailable audio. */ }
  }

  function playSound(type) {
    try {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return;
      audioContext = audioContext || new Ctx();
      if (audioContext.state === "suspended") audioContext.resume();
      const patterns = {
        correct: [[660, 0], [880, .1]],
        wrong: [[330, 0]],
        star: [[1047, 0], [1319, .08], [1568, .16]]
      };
      (patterns[type] || []).forEach(([hz, delay]) => {
        const osc = audioContext.createOscillator();
        const gain = audioContext.createGain();
        const start = audioContext.currentTime + delay;
        osc.frequency.value = hz;
        gain.gain.setValueAtTime(.08, start);
        gain.gain.exponentialRampToValueAtTime(.001, start + .18);
        osc.connect(gain).connect(audioContext.destination);
        osc.start(start); osc.stop(start + .2);
      });
    } catch (_) { /* sound is optional */ }
  }

  function speak(text) {
    unlockAudio();
    if (!("speechSynthesis" in window) || !("SpeechSynthesisUtterance" in window)) {
      const msg = "Audio is not available on this browser. You can still read and answer.";
      if ($("feedback")) $("feedback").textContent = msg;
      if ($("quiz-feedback")) $("quiz-feedback").textContent = msg;
      return false;
    }
    try {
      speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(String(text || ""));
      utterance.lang = "en-US";
      utterance.rate = 0.78;
      utterance.pitch = 1.08;
      utterance.onerror = () => {
        if ($("feedback")) $("feedback").textContent = "Audio could not play. Please check your device sound.";
      };
      speechSynthesis.speak(utterance);
      return true;
    } catch (_) {
      if ($("feedback")) $("feedback").textContent = "Audio is not available right now.";
      return false;
    }
  }

  function showFoxy(message, mood) {
    if (window.Kids && typeof Kids.say === "function") Kids.say(message, mood || null);
    else if ($("feedback")) $("feedback").textContent = message;
  }

  function fallbackLesson(slug) { return library[slug] || library.animals; }

  function normaliseLesson(lesson, slug) {
    const vocab = Array.isArray(lesson.vocabulary) ? lesson.vocabulary : [];
    const exercises = Array.isArray(lesson.exercises) ? lesson.exercises : [];
    return {
      slug,
      title: String(lesson.title || slug),
      description: String(lesson.description || "Let's learn together!"),
      vocabulary: vocab,
      exercises: exercises,
      quiz: lesson.quiz || exercises[0]
    };
  }

  function renderVocabulary() {
    const host = $("vocabulary-list");
    host.replaceChildren();
    activeLesson.vocabulary.forEach(item => {
      const card = document.createElement("button");
      card.type = "button";
      card.className = "vocabulary-card";
      card.innerHTML = `<span class="vocabulary-image" aria-hidden="true"></span><strong></strong><small></small><span class="vocabulary-audio">🔊 Listen</span>`;
      card.querySelector(".vocabulary-image").textContent = item.image || "🌟";
      card.querySelector("strong").textContent = item.word || "";
      card.querySelector("small").textContent = item.sentence || "";
      card.addEventListener("click", () => speak(`${item.word}. ${item.sentence}`));
      host.appendChild(card);
    });
  }

  function questionAt(index) {
    return activeLesson.exercises[index];
  }

  function renderExercise() {
    const q = questionAt(exerciseIndex);
    wrongAttempts = 0;
    $("feedback").textContent = "";
    $("hint").hidden = true;
    $("next-exercise").hidden = true;
    $("question").textContent = q.question;
    $("sentence").textContent = q.sentence;
    const host = $("answers");
    host.replaceChildren();
    q.answers.forEach(answer => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "lesson-answer";
      button.textContent = answer;
      button.addEventListener("click", () => chooseAnswer(answer, button, q, "exercise", exerciseIndex));
      host.appendChild(button);
    });
  }

  async function recordAnswer(answer, kind, number) {
    try {
      const response = await fetch("/api/lesson/answer", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({topic: activeCategory, kind, number, answer})
      });
      if (!response.ok) throw new Error("Could not save progress");
      return await response.json();
    } catch (error) {
      throw error;
    }
  }

  async function chooseAnswer(answer, button, q, kind, number) {
    if (button.disabled) return;
    unlockAudio();
    let result;
    try {
      result = await recordAnswer(answer, kind, number);
    } catch (_) {
      const target = kind === "quiz" ? $("quiz-feedback") : $("feedback");
      target.textContent = "Your answer could not be saved. Please check your connection and try again.";
      return;
    }
    const host = kind === "quiz" ? $("quiz-area") : $("answers");
    const feedback = kind === "quiz" ? $("quiz-feedback") : $("feedback");

    if (result.correct) {
      host.querySelectorAll("button").forEach(b => b.disabled = true);
      button.classList.add("is-correct");
      feedback.textContent = "🌟 Excellent! You earned a star!";
      playSound("correct"); playSound("star");
      if (window.Kids && typeof Kids.addStar === "function") Kids.addStar(1);
      showFoxy("Well done! You earned a star!", "happy");
      if (kind === "exercise") $("next-exercise").hidden = false;
      else {
        quizAnswered = true;
        $("start-quiz").textContent = "Quiz completed ⭐";
        $("start-quiz").disabled = true;
      }
      return;
    }

    button.disabled = true;
    button.classList.add("is-wrong");
    wrongAttempts++;
    playSound("wrong");

    if (wrongAttempts === 1) {
      feedback.textContent = "Try again! Listen once more and choose another answer. 🦊";
      showFoxy("Try again! Listen carefully. 🦊", "oops");
      speak(q.sentence || q.question);
    } else {
      const hint = result.hint || q.hint || "Listen carefully to the sentence.";
      if (kind === "exercise") {
        $("hint").hidden = false;
        $("hint").textContent = "💡 Hint: " + hint;
      }
      feedback.textContent = `💡 ${hint} The correct answer is: ${result.expected || q.correct}.`;
      host.querySelectorAll("button").forEach(b => b.disabled = true);
      const correctButton = [...host.querySelectorAll("button")].find(b => b.textContent === (result.expected || q.correct));
      if (correctButton) correctButton.classList.add("is-revealed");
      showFoxy(`Good try! The answer is ${result.expected || q.correct}. Let's keep learning!`);
      if (kind === "exercise") $("next-exercise").hidden = false;
      else {
        quizAnswered = true;
        $("start-quiz").textContent = "Quiz completed";
        $("start-quiz").disabled = true;
      }
    }
  }

  function startQuiz() {
    quizAnswered = false;
    wrongAttempts = 0;
    const q = activeLesson.quiz;
    const host = $("quiz-area");
    host.replaceChildren();
    const prompt = document.createElement("p");
    prompt.className = "lesson-question";
    prompt.textContent = q.question;
    host.appendChild(prompt);
    const answers = document.createElement("div");
    answers.className = "lesson-answers";
    q.answers.forEach(answer => {
      const btn = document.createElement("button");
      btn.type = "button"; btn.className = "lesson-answer"; btn.textContent = answer;
      btn.addEventListener("click", () => chooseAnswer(answer, btn, q, "quiz", 0));
      answers.appendChild(btn);
    });
    host.appendChild(answers);
  }

  function loadLesson(slug) {
    activeCategory = slug;
    fetch("/api/lesson/select", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({topic: slug})
    }).catch(() => {});
    activeLesson = normaliseLesson(fallbackLesson(slug), slug);
    exerciseIndex = 0;
    $("lesson-title").textContent = activeLesson.title;
    $("lesson-description").textContent = activeLesson.description;
    renderVocabulary();
    renderExercise();
    $("quiz-area").innerHTML = '<button id="start-quiz" class="kids-btn kids-btn-green" type="button">Start final quiz ⭐</button>';
    $("start-quiz").addEventListener("click", startQuiz);
    $("quiz-feedback").textContent = "";
  }

  async function createAILesson() {
    const btn = $("create-ai-lesson");
    btn.disabled = true;
    btn.textContent = "🦊 Foxy is preparing...";
    try {
      const response = await fetch("/api/generate-lesson", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({topic: activeCategory, level: $("lesson-level").value})
      });
      if (!response.ok) throw new Error("AI is unavailable");
      const lesson = await response.json();
      activeLesson = normaliseLesson(lesson, activeCategory);
      exerciseIndex = 0;
      $("lesson-title").textContent = activeLesson.title;
      $("lesson-description").textContent = activeLesson.description;
      renderVocabulary(); renderExercise();
      $("quiz-area").innerHTML = '<button id="start-quiz" class="kids-btn kids-btn-green" type="button">Start final quiz ⭐</button>';
      $("start-quiz").addEventListener("click", startQuiz);
      showFoxy("Your new lesson is ready! Let's learn together! 🦊", "happy");
    } catch (_) {
      loadLesson(activeCategory);
      showFoxy("AI is taking a little break. Let's use our ready-made lesson!");
    } finally {
      btn.disabled = false;
      btn.textContent = "✨ Create a lesson with AI";
    }
  }

  async function init() {
    try {
      const response = await fetch("/static/data/lessons.json");
      if (!response.ok) throw new Error("Lesson library unavailable");
      library = await response.json();
      loadLesson(activeCategory);
    } catch (_) {
      $("feedback").textContent = "The lesson could not be loaded. Please refresh the page.";
    }
  }

  document.addEventListener("click", unlockAudio, {once: true});
  $("listen-sentence").addEventListener("click", () => speak($("sentence").textContent));
  $("next-exercise").addEventListener("click", () => {
    if (exerciseIndex + 1 < activeLesson.exercises.length) {
      exerciseIndex++; renderExercise();
    } else {
      $("feedback").textContent = "🎉 Practice complete! Try the final quiz.";
      $("next-exercise").hidden = true;
    }
  });
  $("create-ai-lesson").addEventListener("click", createAILesson);
  categorySelect.addEventListener("change", () => loadLesson(categorySelect.value));
  init();
})();
