import re
from statistics import mean
from typing import Dict, List

from transformers import pipeline


_EVALUATOR = None


def _get_evaluator():
    global _EVALUATOR
    if _EVALUATOR is None:
        _EVALUATOR = pipeline(
            "text2text-generation",
            model="google/flan-t5-small",
        )
    return _EVALUATOR


def _extract_score(text: str) -> int:
    score_match = re.search(r"(10|[0-9])\s*/\s*10", text)
    if score_match:
        return int(score_match.group(1))
    standalone = re.search(r"\b(10|[0-9])\b", text)
    if standalone:
        return int(standalone.group(1))
    return -1


def _heuristic_score(answer: str) -> int:
    word_count = len(answer.split())
    if word_count < 10:
        return 3
    if word_count < 25:
        return 5
    if word_count < 45:
        return 7
    if word_count < 80:
        return 8
    return 9


def _heuristic_feedback(question: str, answer: str, score: int) -> Dict[str, object]:
    strengths: List[str] = []
    improvements: List[str] = []

    if len(answer.split()) >= 25:
        strengths.append("You provided a reasonably detailed answer.")
    else:
        improvements.append("Add more depth with a concrete example or experience.")

    if any(keyword in answer.lower() for keyword in ["because", "therefore", "so that", "for example"]):
        strengths.append("Your reasoning flow is clear.")
    else:
        improvements.append("Explain your reasoning more explicitly.")

    if not strengths:
        strengths.append("Your answer addresses the question topic.")
    if not improvements:
        improvements.append("Quantify impact with measurable results when possible.")

    feedback = (
        f"Score: {score}/10\n"
        f"Strengths: {' '.join(strengths)}\n"
        f"Improvements: {' '.join(improvements)}\n"
        f"Question context: {question}"
    )
    return {
        "score": score,
        "feedback": feedback,
        "strengths": strengths,
        "improvements": improvements,
    }


def evaluate_answer(question: str, answer: str, category: str = "general") -> Dict[str, object]:
    prompt = (
        "You are a senior interviewer. Evaluate the candidate answer. "
        "Respond with exactly this structure:\n"
        "Score: X/10\n"
        "Strengths: sentence\n"
        "Improvements: sentence\n"
        "Tip: sentence\n\n"
        f"Category: {category}\n"
        f"Question: {question}\n"
        f"Candidate Answer: {answer}"
    )

    try:
        model = _get_evaluator()
        result = model(prompt, max_length=220, do_sample=False)[0]["generated_text"]
        score = _extract_score(result)
        if score == -1:
            score = _heuristic_score(answer)
        strengths_line = next((line for line in result.splitlines() if line.lower().startswith("strengths:")), "")
        improvements_line = next((line for line in result.splitlines() if line.lower().startswith("improvements:")), "")
        strengths = [strengths_line.replace("Strengths:", "").strip()] if strengths_line else []
        improvements = [improvements_line.replace("Improvements:", "").strip()] if improvements_line else []

        if not strengths or not improvements:
            heuristic = _heuristic_feedback(question, answer, score)
            return {
                "score": score,
                "feedback": result,
                "strengths": heuristic["strengths"],
                "improvements": heuristic["improvements"],
            }

        return {
            "score": score,
            "feedback": result,
            "strengths": strengths,
            "improvements": improvements,
        }
    except Exception:
        score = _heuristic_score(answer)
        return _heuristic_feedback(question, answer, score)


def summarize_session_feedback(answer_records: List[Dict[str, object]]) -> Dict[str, object]:
    scores = [int(item.get("score", 0)) for item in answer_records]
    overall_score = round(mean(scores), 1) if scores else 0

    strengths: List[str] = []
    improvements: List[str] = []
    for item in answer_records:
        strengths.extend(item.get("strengths", []))
        improvements.extend(item.get("improvements", []))

    dedup_strengths = list(dict.fromkeys([s for s in strengths if s]))[:3]
    dedup_improvements = list(dict.fromkeys([i for i in improvements if i]))[:3]

    if not dedup_strengths:
        dedup_strengths = ["You attempted all interview questions consistently."]
    if not dedup_improvements:
        dedup_improvements = ["Add measurable outcomes and specific examples in your answers."]

    if overall_score >= 8:
        verdict = "Strong performance with good interview readiness."
    elif overall_score >= 6:
        verdict = "Good foundation, but refine structure and depth in answers."
    else:
        verdict = "Needs improvement; practice concise, structured responses."

    return {
        "overall_score": overall_score,
        "verdict": verdict,
        "strengths": dedup_strengths,
        "improvements": dedup_improvements,
        "question_feedback": answer_records,
    }