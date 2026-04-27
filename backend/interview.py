import random
import re
from typing import List, Dict

from transformers import pipeline


_QUESTION_GENERATOR = None

TECHNICAL_FALLBACK_QUESTIONS = [
	"Explain the difference between a process and a thread.",
	"What is the time complexity of binary search and why?",
	"How would you design a URL shortener service?",
	"What are ACID properties in databases?",
	"What is the difference between authentication and authorization?",
	"How do indexes improve database query performance?",
	"Explain REST and how it differs from GraphQL.",
	"How does a hash table work, and what causes collisions?",
	"What are the benefits of using version control workflows like GitFlow?",
	"How would you debug a memory leak in an application?",
]

HR_FALLBACK_QUESTIONS = [
	"Tell me about yourself and your recent work.",
	"Describe a time you handled a conflict in a team.",
	"Why do you want to join this company?",
	"Describe a project you are most proud of.",
	"How do you prioritize tasks under tight deadlines?",
	"Tell me about a time you received difficult feedback.",
	"How do you handle failure in a professional setting?",
	"What motivates you at work?",
	"Describe your ideal work environment.",
	"Where do you see yourself in the next 3 years?",
]


def _get_generator():
	global _QUESTION_GENERATOR
	if _QUESTION_GENERATOR is None:
		_QUESTION_GENERATOR = pipeline(
			"text2text-generation",
			model="google/flan-t5-small",
		)
	return _QUESTION_GENERATOR


def _extract_questions(text: str) -> List[str]:
	questions: List[str] = []
	for line in text.splitlines():
		cleaned = re.sub(r"^\s*(\d+\.|-|\*)\s*", "", line).strip()
		if not cleaned:
			continue
		if "?" not in cleaned and not cleaned.endswith("."):
			continue
		cleaned = cleaned.replace("  ", " ").strip()
		if cleaned not in questions:
			questions.append(cleaned)
	return questions


def _generate_ai_questions(category: str, role: str, count: int) -> List[str]:
	generator = _get_generator()
	prompt = (
		f"Generate {count} short interview questions for a {role} role. "
		f"Category: {category}. Return only numbered questions."
	)
	output = generator(prompt, max_length=180, do_sample=True, temperature=0.9)
	generated_text = output[0]["generated_text"]
	return _extract_questions(generated_text)[:count]


def _fallback_questions(pool: List[str], count: int) -> List[str]:
	if count <= len(pool):
		return random.sample(pool, count)
	return [random.choice(pool) for _ in range(count)]


def build_interview_questions(role: str = "Software Engineer", total_questions: int = 6) -> List[Dict[str, str]]:
	total_questions = max(2, total_questions)
	technical_count = (total_questions + 1) // 2
	hr_count = total_questions - technical_count

	try:
		technical = _generate_ai_questions("technical", role, technical_count)
	except Exception:
		technical = []

	try:
		hr = _generate_ai_questions("HR and behavioral", role, hr_count)
	except Exception:
		hr = []

	if len(technical) < technical_count:
		needed = technical_count - len(technical)
		technical.extend(_fallback_questions(TECHNICAL_FALLBACK_QUESTIONS, needed))

	if len(hr) < hr_count:
		needed = hr_count - len(hr)
		hr.extend(_fallback_questions(HR_FALLBACK_QUESTIONS, needed))

	technical = technical[:technical_count]
	hr = hr[:hr_count]

	combined: List[Dict[str, str]] = []
	for i in range(max(len(technical), len(hr))):
		if i < len(technical):
			combined.append({"category": "technical", "question": technical[i]})
		if i < len(hr):
			combined.append({"category": "hr", "question": hr[i]})

	return combined[:total_questions]


def get_question() -> str:
	all_questions = TECHNICAL_FALLBACK_QUESTIONS + HR_FALLBACK_QUESTIONS
	return random.choice(all_questions)
