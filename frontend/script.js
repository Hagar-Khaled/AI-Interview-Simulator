const API_BASE = "http://127.0.0.1:8000";

let activeSessionId = null;

function setQuestionView(payload) {
    document.getElementById("question").innerText = payload.question;
    document.getElementById("progress").innerText = `Question ${payload.question_number} / ${payload.total_questions}`;
    document.getElementById("category").innerText = payload.category.toUpperCase();
}

function resetFeedback() {
    document.getElementById("feedback").innerText = "Your per-question feedback will appear here.";
}

function renderFinalResult(result) {
    document.getElementById("resultPanel").classList.remove("hidden");
    document.getElementById("overallScore").innerText = `Overall Score: ${result.overall_score} / 10`;
    document.getElementById("verdict").innerText = `Verdict: ${result.verdict}`;

    const strengthsList = document.getElementById("strengths");
    const improvementsList = document.getElementById("improvements");
    strengthsList.innerHTML = "";
    improvementsList.innerHTML = "";

    result.strengths.forEach((item) => {
        const li = document.createElement("li");
        li.innerText = item;
        strengthsList.appendChild(li);
    });

    result.improvements.forEach((item) => {
        const li = document.createElement("li");
        li.innerText = item;
        improvementsList.appendChild(li);
    });
}

async function startInterview() {
    const role = document.getElementById("role").value.trim() || "Software Engineer";
    const totalQuestions = Number(document.getElementById("totalQuestions").value) || 6;

    const res = await fetch(`${API_BASE}/start`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ role, total_questions: totalQuestions }),
    });

    if (!res.ok) {
        document.getElementById("feedback").innerText = "Failed to start interview. Make sure backend is running.";
        return;
    }

    const data = await res.json();
    activeSessionId = data.session_id;
    setQuestionView(data);
    resetFeedback();
    document.getElementById("answer").value = "";
    document.getElementById("submitBtn").disabled = false;
    document.getElementById("resultPanel").classList.add("hidden");
}

async function submitAnswer() {
    if (!activeSessionId) {
        document.getElementById("feedback").innerText = "Start an interview session first.";
        return;
    }

    const answer = document.getElementById("answer").value.trim();
    if (!answer) {
        document.getElementById("feedback").innerText = "Please type your answer before submitting.";
        return;
    }

    const res = await fetch(`${API_BASE}/answer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: activeSessionId, answer }),
    });

    if (!res.ok) {
        document.getElementById("feedback").innerText = "Failed to submit answer. Try restarting the interview.";
        return;
    }

    const data = await res.json();
    const qFeedback = data.question_feedback;
    document.getElementById("feedback").innerText = `Score: ${qFeedback.score}/10\n${qFeedback.feedback}`;
    document.getElementById("answer").value = "";

    if (data.done) {
        document.getElementById("submitBtn").disabled = true;
        document.getElementById("question").innerText = "Interview completed.";
        document.getElementById("category").innerText = "DONE";
        document.getElementById("progress").innerText = "Completed";
        await fetchFinalResult();
        return;
    }

    setQuestionView(data.next_question);
}

async function fetchFinalResult() {
    const res = await fetch(`${API_BASE}/result/${activeSessionId}`);
    if (!res.ok) {
        document.getElementById("feedback").innerText = "Could not load final report.";
        return;
    }
    const data = await res.json();
    renderFinalResult(data);
}