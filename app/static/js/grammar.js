(() => {
    "use strict";
    const $ = id => document.getElementById(id);
    const root = $("grammar");
    const stages = [...root.querySelectorAll(".stage")];
    const tasks = [...root.querySelectorAll(".task")];
    const form = $("practice");
    const captions = [...root.querySelectorAll("figcaption")];
    let stage = 0;
    let voiceRequest;
    let audio;
    let clipUrl;
    let exampleRead = false;

    function stopAudio() {
        voiceRequest?.abort();
        audio?.pause();
        if (clipUrl) URL.revokeObjectURL(clipUrl);
        window.speechSynthesis?.cancel();
    }

    async function speak(text) {
        stopAudio();
        Kids.say(text);
        if ($("sound-toggle").getAttribute("aria-pressed") === "false") return;
        const request = new AbortController();
        voiceRequest = request;
        try {
            const response = await fetch(root.dataset.voice, {
                method: "POST", body: new URLSearchParams({text}), signal: request.signal
            });
            if (!response.ok) throw Error();
            const clip = await response.blob();
            if (request.signal.aborted) return;
            clipUrl = URL.createObjectURL(clip);
            audio = new Audio(clipUrl);
            const finished = new Promise(done => { audio.onended = audio.onerror = done; });
            await audio.play();
            return finished;
        } catch {
            if (!request.signal.aborted) {
                if ("speechSynthesis" in window) return new Promise(done => Kids.speak(text, done));
                else $("notice").textContent = "Audio is unavailable. Read with Foxy.";
            }
        }
    }

    function show(index) {
        stopAudio();
        stages[stage].hidden = true;
        stage = index;
        stages[stage].hidden = false;
        stages[stage].querySelector("h2").focus();
        const prompts = [root.querySelector(".rule").textContent, "Tap a speaker to listen.",
                         "Choose the correct sentence.", $("score").textContent];
        Kids.say(prompts[stage]);
    }
    root.querySelectorAll("[data-next]").forEach(b => b.onclick = () => show(stage + 1));
    root.querySelectorAll("[data-back]").forEach(b => b.onclick = () => show(stage - 1));
    root.querySelectorAll("[data-say]").forEach(b => b.onclick = () => speak(b.dataset.say));
    root.querySelectorAll("[data-example]").forEach(b => b.onclick = () => {
        exampleRead = true;
        speak(captions[b.dataset.example].textContent);
    });
    $("sound-toggle").addEventListener("click", stopAudio);
    window.addEventListener("pagehide", stopAudio);

    async function loadExamples() {
        try {
            const response = await fetch(root.dataset.generate, {
                method: "POST", headers: {"Content-Type": "application/json"},
                body: JSON.stringify({grammar_course: root.dataset.slug}), signal: AbortSignal.timeout(8500)
            });
            if (!response.ok) return;
            const {examples} = await response.json();
            if (stage <= 1 && !exampleRead) captions.forEach((c, i) => c.textContent = examples[i]);
        } catch { /* The illustrated practice sentences are already on screen. */ }
    }
    loadExamples();

    function task(index) {
        tasks.forEach((field, i) => field.hidden = i !== index);
        tasks[index].querySelector("button").focus();
        Kids.say(tasks[index].querySelector("legend").textContent);
    }
    form.onchange = () => {
        $("choose").disabled = !form.elements.choice.value;
        updateFinish();
    };
    $("choose").onclick = () => task(1);
    $("ordered").onclick = () => task(2);
    const selection = [];
    function paintOrder() {
        $("built").textContent = selection.map(b => b.textContent).join(" ") || "…";
        $("undo").disabled = !selection.length;
        $("ordered").disabled = selection.length !== $("bank").children.length;
    }
    $("bank").onclick = event => {
        const button = event.target.closest("button");
        if (!button) return;
        button.disabled = true;
        selection.push(button);
        paintOrder();
    };
    $("undo").onclick = () => { selection.pop().disabled = false; paintOrder(); };

    let heard = "";
    let voiceOk = false;
    let listening = false;
    let saving = false;
    let recorder;
    function updateFinish() {
        $("finish").disabled = saving || listening || !(heard || voiceOk || form.elements.adult.checked);
    }
    form.elements.adult.onchange = updateFinish;
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
        $("record").disabled = true;
        $("heard").textContent = "Read to a grown-up on this browser.";
        $("partner").open = true;
    }
    function needsHelp(text) {
        $("heard").textContent = text;
        $("partner").open = true;
    }
    $("record").onclick = async () => {
        if (recorder?.state === "recording") { recorder.stop(); return; }
        stopAudio();
        let stream;
        try {
            stream = await navigator.mediaDevices.getUserMedia({audio: true});
        } catch {
            needsHelp("Foxy needs the microphone. Ask a grown-up to help.");
            return;
        }
        const chunks = [];
        recorder = new MediaRecorder(stream);
        recorder.ondataavailable = e => chunks.push(e.data);
        recorder.onstop = async () => {
            clearTimeout(limit);
            stream.getTracks().forEach(t => t.stop());
            $("record").textContent = "🎙 Speak";
            $("heard").textContent = "Foxy is checking…";
            const body = new FormData();
            body.append("audio", new Blob(chunks, {type: recorder.mimeType}), "voice");
            try {
                const response = await fetch(root.dataset.finish.replace(/finish$/, "check-voice"),
                                             {method: "POST", body});
                if (!response.ok) throw Error();
                const result = await response.json();
                heard = result.heard || "";
                if (result.correct) {
                    voiceOk = true;
                    $("heard").textContent = "Foxy heard: " + heard;
                    Kids.praise(1, 1, {speaker: speak});
                } else {
                    $("heard").textContent = heard ? "Foxy heard: " + heard + ". Listen and try again!"
                                                   : "Foxy could not hear you. Try again!";
                    Kids.oops("Nice try! Listen and say it again.");
                    speak("Nice try! Listen and say it again.").then(() => speak($("target").textContent));
                }
            } catch {
                needsHelp("Foxy is busy. Try again, or read to a grown-up.");
            }
            listening = false;
            updateFinish();
        };
        const limit = setTimeout(() => recorder.state === "recording" && recorder.stop(), 8000);
        recorder.start();
        listening = true;
        $("record").textContent = "⏹ Stop";
        $("heard").textContent = "Foxy is listening…";
        updateFinish();
    };

    form.onsubmit = async event => {
        event.preventDefault();
        if (saving) return;
        saving = true;
        updateFinish();
        $("notice").textContent = "";
        const body = new FormData(form);
        selection.forEach(b => body.append("word", b.textContent));
        try {
            const response = await fetch(root.dataset.finish, {method: "POST", body});
            if (!response.ok) throw Error();
            const result = await response.json();
            $("score").textContent = result.stars + " / 3 ⭐ · Personal best: " + result.best;
            const labels = ["Choose a sentence", "Put words in order", "Say it aloud"];
            result.results.forEach((correct, i) => {
                const li = document.createElement("li");
                li.textContent = labels[i] + (correct ? " · Well done!" : " · Try again");
                $("review").append(li);
            });
            $("next-course").textContent = result.best < 2 ? "Earn two stars to pass this course."
                : root.dataset.slug === "past-continuous" ? "You finished all three courses!" : "Your next course is open!";
            show(3);
            Kids.praise(result.stars, 3, {speaker: speak});
        } catch {
            $("notice").textContent = "Foxy could not save your stars. Please try again.";
        } finally {
            saving = false;
            updateFinish();
        }
    };
})();
