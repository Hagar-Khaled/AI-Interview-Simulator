import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

from evaluator import evaluate_answer, summarize_session_feedback
from interview import build_interview_questions, get_question

app = FastAPI()


def _get_allowed_origins():
    env_origins = os.getenv("ALLOWED_ORIGINS", "")
    configured = [origin.strip() for origin in env_origins.split(",") if origin.strip()]
    if configured:
        return configured
    return [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5500",
        "http://127.0.0.1:5500",
    ]


SESSION_TTL_MINUTES = int(os.getenv("SESSION_TTL_MINUTES", "45"))
SESSION_TTL = timedelta(minutes=SESSION_TTL_MINUTES)


def _utc_now():
    return datetime.now(timezone.utc)


def _is_expired(session: dict) -> bool:
    last_activity = session.get("last_activity")
    if not isinstance(last_activity, datetime):
        return True
    return (_utc_now() - last_activity) > SESSION_TTL


def _cleanup_expired_sessions():
    expired_ids = [sid for sid, session in SESSIONS.items() if _is_expired(session)]
    for sid in expired_ids:
        SESSIONS.pop(sid, None)


def _get_active_session_or_raise(session_id: str):
    _cleanup_expired_sessions()
    session = SESSIONS.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found or expired.")
    if _is_expired(session):
        SESSIONS.pop(session_id, None)
        raise HTTPException(status_code=404, detail="Session expired. Please start a new interview.")
    session["last_activity"] = _utc_now()
    return session

app.add_middleware(
    CORSMiddleware,
    allow_origins=_get_allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SESSIONS = {}


class StartInterviewRequest(BaseModel):
    role: str = "Software Engineer"
    total_questions: int = Field(default=6, ge=2, le=12)


class AnswerRequest(BaseModel):
    session_id: str
    answer: str = Field(min_length=1)

    @field_validator("answer")
    @classmethod
    def validate_non_empty_answer(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Answer cannot be empty.")
        return cleaned


class LegacyAnswerRequest(BaseModel):
    question: str
    answer: str


@app.get("/")
def root():
    return {"message": "AI Interview Simulator backend is running."}


@app.post("/start")
def start_interview(req: StartInterviewRequest):
    _cleanup_expired_sessions()
    questions = build_interview_questions(role=req.role, total_questions=req.total_questions)
    session_id = str(uuid4())
    SESSIONS[session_id] = {
        "role": req.role,
        "questions": questions,
        "current_index": 0,
        "answers": [],
        "created_at": _utc_now(),
        "last_activity": _utc_now(),
    }

    first_question = questions[0]
    return {
        "session_id": session_id,
        "question_number": 1,
        "total_questions": len(questions),
        "category": first_question["category"],
        "question": first_question["question"],
    }


@app.post("/answer")
def submit_answer(req: AnswerRequest):
    session = _get_active_session_or_raise(req.session_id)

    current_index = session["current_index"]
    questions = session["questions"]
    if current_index >= len(questions):
        raise HTTPException(status_code=400, detail="Interview already completed.")

    current = questions[current_index]
    evaluation = evaluate_answer(
        question=current["question"],
        answer=req.answer,
        category=current["category"],
    )

    session["answers"].append(
        {
            "question": current["question"],
            "category": current["category"],
            "answer": req.answer,
            "score": evaluation["score"],
            "feedback": evaluation["feedback"],
            "strengths": evaluation["strengths"],
            "improvements": evaluation["improvements"],
        }
    )
    session["current_index"] += 1

    is_done = session["current_index"] >= len(questions)
    response = {
        "done": is_done,
        "question_feedback": {
            "question": current["question"],
            "score": evaluation["score"],
            "feedback": evaluation["feedback"],
        },
    }

    if not is_done:
        next_question = questions[session["current_index"]]
        response["next_question"] = {
            "question_number": session["current_index"] + 1,
            "total_questions": len(questions),
            "category": next_question["category"],
            "question": next_question["question"],
        }

    return response


@app.get("/result/{session_id}")
def get_result(session_id: str):
    session = _get_active_session_or_raise(session_id)
    if not session["answers"]:
        raise HTTPException(status_code=400, detail="No answers submitted yet.")
    if session["current_index"] < len(session["questions"]):
        raise HTTPException(status_code=400, detail="Interview not completed yet.")

    return summarize_session_feedback(session["answers"])

@app.get("/question")
def question():
    return {"question": get_question()}

@app.post("/evaluate")
def evaluate(req: LegacyAnswerRequest):
    feedback = evaluate_answer(req.question, req.answer)
    return feedback