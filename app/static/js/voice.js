
document.addEventListener("DOMContentLoaded", () => {

    const app = document.getElementById("pronunciation-app");

    if (!app) return;

    const startUrl = app.dataset.startUrl;
    const evaluateUrl = app.dataset.evaluateUrl;

    const setupPanel = document.getElementById("setup-panel");
    const activityPanel = document.getElementById("activity-panel");

    const topicSelect = document.getElementById("topic");
    const levelSelect = document.getElementById("level");

    const generateButton = document.getElementById("generate-word");
    const speakButton = document.getElementById("speak-word");
    const recordButton = document.getElementById("record-button");

    const nextButton = document.getElementById("next-word");
    const retryButton = document.getElementById("retry-button");

    const targetWord = document.getElementById("target-word");
    const recordStatus = document.getElementById("record-status");
    const gameStatus = document.getElementById("game-status");

    const feedbackPanel = document.getElementById("feedback-panel");
    const scoreElement = document.getElementById("pronunciation-score");
    const feedbackElement = document.getElementById("pronunciation-feedback");
    const correctionElement = document.getElementById("correction-tip");
    const encouragementElement = document.getElementById("encouragement");

    const meaningElement = document.getElementById("word-meaning");
    const exampleElement = document.getElementById("word-example");

    let currentActivity = null;
    let mediaRecorder = null;
    let audioStream = null;
    let audioChunks = [];
    let recordingTimer = null;

    const MAX_RECORDING_TIME = 8000;


    // =====================================
    // AI TEACHER SPEAKING
    // =====================================

    function speakText(text) {

        if (!("speechSynthesis" in window)) {
            gameStatus.textContent =
                "Audio speech is not supported by this browser.";
            return;
        }

        window.speechSynthesis.cancel();

        const speech = new SpeechSynthesisUtterance(text);

        speech.lang = "en-US";
        speech.rate = 0.85;
        speech.pitch = 1.05;

        speech.onstart = () => {
            gameStatus.textContent = "🔊 AI teacher is speaking...";
        };

        speech.onend = () => {
            gameStatus.textContent = "Your turn! 🎤";
        };

        window.speechSynthesis.speak(speech);
    }


    // =====================================
    // GENERATE A WORD WITH GEMINI
    // =====================================

    async function generateWord() {

        generateButton.disabled = true;
        feedbackPanel.hidden = true;

        gameStatus.textContent =
            "🤖 Your AI teacher is preparing a word...";

        try {

            const response = await fetch(startUrl, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    topic: topicSelect.value,
                    level: levelSelect.value,
                    age: 8
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "Unable to generate a word.");
            }

            currentActivity = data.activity;

            targetWord.textContent = currentActivity.word;

            activityPanel.hidden = false;
            setupPanel.hidden = true;

            meaningElement.textContent = currentActivity.meaning;
            exampleElement.textContent =
                currentActivity.example_sentence;

            recordButton.disabled = false;
            recordButton.textContent = "🎙️";

            speakText(
                "Listen carefully. Repeat after me. "
                + currentActivity.word
            );

        } catch (error) {

            gameStatus.textContent = "⚠️ " + error.message;

        } finally {

            generateButton.disabled = false;
        }
    }


    // =====================================
    // SPEAK THE TARGET WORD
    // =====================================

    function speakCurrentWord() {

        if (!currentActivity) return;

        speakText(
            "Listen carefully. "
            + currentActivity.word
        );
    }


    // =====================================
    // FIND A SUPPORTED AUDIO FORMAT
    // =====================================

    function getSupportedMimeType() {

        if (!window.MediaRecorder) return "";

        const formats = [
            "audio/webm;codecs=opus",
            "audio/ogg;codecs=opus",
            "audio/mp4"
        ];

        return formats.find(
            type => MediaRecorder.isTypeSupported(type)
        ) || "";
    }


    // =====================================
    // START RECORDING
    // =====================================

    async function startRecording() {

        if (!navigator.mediaDevices ||
            !navigator.mediaDevices.getUserMedia) {

            recordStatus.textContent =
                "Your browser cannot access the microphone. Use Chrome or Edge on localhost.";

            return;
        }

        try {

            audioStream =
                await navigator.mediaDevices.getUserMedia({
                    audio: {
                        echoCancellation: true,
                        noiseSuppression: true,
                        autoGainControl: true
                    }
                });

            audioChunks = [];

            const mimeType = getSupportedMimeType();

            const options = mimeType ? { mimeType } : undefined;

            mediaRecorder = new MediaRecorder(
                audioStream,
                options
            );

            mediaRecorder.ondataavailable = event => {

                if (event.data && event.data.size > 0) {
                    audioChunks.push(event.data);
                }
            };

            mediaRecorder.onstop = async () => {

                const recordingType =
                    mediaRecorder.mimeType || mimeType || "audio/webm";

                const audioBlob = new Blob(
                    audioChunks,
                    { type: recordingType }
                );

                audioStream.getTracks().forEach(track => track.stop());

                audioStream = null;

                recordButton.classList.remove("is-listening");
                recordButton.textContent = "🎙️";

                if (recordingTimer) {
                    clearTimeout(recordingTimer);
                    recordingTimer = null;
                }

                if (audioBlob.size === 0) {

                    recordStatus.textContent =
                        "No voice was recorded. Please try again.";

                    return;
                }

                await sendRecording(audioBlob);
            };

            mediaRecorder.start();

            recordButton.textContent = "⏹️";
            recordButton.classList.add("is-listening");

            recordStatus.textContent =
                "🔴 Recording... Speak now!";

            gameStatus.textContent =
                "The AI teacher is listening.";

            recordingTimer = setTimeout(() => {

                if (mediaRecorder &&
                    mediaRecorder.state === "recording") {

                    mediaRecorder.stop();
                }

            }, MAX_RECORDING_TIME);

        } catch (error) {

            recordStatus.textContent =
                "Microphone permission is required. Please allow access.";

            gameStatus.textContent = error.message;

            if (audioStream) {
                audioStream.getTracks().forEach(track => track.stop());
                audioStream = null;
            }
        }
    }


    // =====================================
    // STOP RECORDING
    // =====================================

    function stopRecording() {

        if (mediaRecorder &&
            mediaRecorder.state === "recording") {

            mediaRecorder.stop();

            recordStatus.textContent =
                "Recording completed. Sending your voice to Gemini...";
        }
    }


    // =====================================
    // SEND AUDIO TO GEMINI THROUGH FLASK
    // =====================================

    async function sendRecording(audioBlob) {

        recordButton.disabled = true;

        recordStatus.textContent =
            "🤖 Your AI teacher is analyzing your pronunciation...";

        const formData = new FormData();

        formData.append(
            "audio",
            audioBlob,
            "pronunciation.webm"
        );

        try {

            const response = await fetch(evaluateUrl, {
                method: "POST",
                body: formData
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "Audio evaluation failed.");
            }

            showEvaluation(data.evaluation);

        } catch (error) {

            recordStatus.textContent =
                "⚠️ " + error.message;

            speakText("Sorry! Something went wrong. Please try again.");

        } finally {

            recordButton.disabled = false;
        }
    }


    // =====================================
    // DISPLAY AND SPEAK AI FEEDBACK
    // =====================================

    function showEvaluation(result) {

        feedbackPanel.hidden = false;

        scoreElement.textContent = result.score + "/100";

        feedbackElement.textContent = result.feedback || "";

        correctionElement.textContent =
            result.correction_tip || "Keep practicing!";

        encouragementElement.textContent =
            result.encouragement || "Great effort!";

        recordStatus.textContent =
            result.pronunciation_ok
            ? "✅ Great pronunciation!"
            : "💪 Let's practice again!";

        gameStatus.textContent =
            "Your pronunciation result is ready.";

        let spokenFeedback = result.pronunciation_ok
            ? "Excellent work! "
            : "Good try! ";

        spokenFeedback += result.feedback || "";

        if (result.correction_tip) {
            spokenFeedback += " Here is a tip. "
                + result.correction_tip;
        }

        if (result.encouragement) {
            spokenFeedback += " " + result.encouragement;
        }

        speakText(spokenFeedback);
    }


    // =====================================
    // TRY THE SAME WORD AGAIN
    // =====================================

    function retryWord() {

        feedbackPanel.hidden = true;

        recordStatus.textContent =
            "Listen again and try to pronounce the word.";

        speakText(
            "Let's try again. "
            + currentActivity.word
        );
    }


    // =====================================
    // EVENT LISTENERS
    // =====================================

    generateButton.addEventListener(
        "click",
        generateWord
    );

    speakButton.addEventListener(
        "click",
        speakCurrentWord
    );

    recordButton.addEventListener(
        "click",
        () => {

            if (mediaRecorder &&
                mediaRecorder.state === "recording") {

                stopRecording();

            } else {

                startRecording();
            }
        }
    );

    retryButton.addEventListener(
        "click",
        retryWord
    );

    nextButton.addEventListener(
        "click",
        generateWord
    );


    // Stop the microphone if the page is closed.

    window.addEventListener("beforeunload", () => {

        window.speechSynthesis?.cancel();

        if (recordingTimer) {
            clearTimeout(recordingTimer);
        }

        if (audioStream) {
            audioStream.getTracks().forEach(track => track.stop());
        }

    });

});
