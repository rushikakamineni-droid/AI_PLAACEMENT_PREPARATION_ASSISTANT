
import ast
import json
import re
from pathlib import Path
from datetime import datetime
from threading import Lock

from langchain_google_genai import ChatGoogleGenerativeAI
from config import GOOGLE_API_KEY


# ============================================================
# PlacementAI - AI Interview Engine
# ============================================================

MODEL_NAME = "gemini-3.5-flash-lite"

llm = ChatGoogleGenerativeAI(
    model=MODEL_NAME,
    google_api_key=GOOGLE_API_KEY
)

HISTORY_FILE = Path("interview_history.json")
_history_lock = Lock()

HR_QUESTIONS = [
    "Tell me about yourself.",
    "What are your greatest strengths?",
    "What is one weakness you are working to improve?",
    "What are your short-term and long-term career goals?",
    "Why should we hire you?",
    "Why do you want to join our company?",
    "Describe a situation where you worked successfully in a team.",
    "Tell me about a challenging problem you solved.",
    "What are your salary expectations?",
    "Where do you see yourself in five years?"
]

TECHNICAL_SUBJECTS = [
    "Python",
    "Java",
    "C Programming",
    "Data Structures and Algorithms",
    "DBMS",
    "SQL",
    "Operating Systems",
    "Computer Networks",
    "HTML, CSS and JavaScript",
    "OOP Concepts"
]

DIFFICULTIES = ["Beginner", "Intermediate", "Advanced"]


# ============================================================
# GEMINI CONNECTION
# ============================================================

def call_gemini(prompt):
    """Send a prompt to Gemini and return its text response."""

    try:
        response = llm.invoke(prompt)
        content = response.content

        if isinstance(content, list):
            content = "\n".join(
                str(item.get("text", item))
                if isinstance(item, dict)
                else str(item)
                for item in content
            )

        return str(content).strip()

    except Exception as exc:
        raise RuntimeError(
            f"Gemini API request failed: {exc}"
        ) from exc


# ============================================================
# ROBUST JSON PARSER - FIXES GEMINI JSON ERRORS
# ============================================================

def extract_json(text):
    """Extract JSON or Python-style dictionaries from Gemini."""

    if isinstance(text, dict):
        return text

    if not isinstance(text, str):
        text = str(text)

    text = text.strip()

    # Remove Markdown code fences
    text = re.sub(
        r"^```(?:json|python)?\s*|\s*```$",
        "",
        text,
        flags=re.IGNORECASE
    ).strip()

    # First attempt: standard JSON
    try:
        result = json.loads(text)
        if isinstance(result, dict):
            return result
    except json.JSONDecodeError:
        pass

    # Find the outer dictionary
    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1 or end <= start:
        raise ValueError(
            f"Gemini did not return a valid dictionary: {text[:500]}"
        )

    content = text[start:end + 1]

    # Second attempt: standard JSON
    try:
        result = json.loads(content)
        if isinstance(result, dict):
            return result
    except json.JSONDecodeError:
        pass

    # Third attempt: Python-style dictionary
    try:
        result = ast.literal_eval(content)

        if isinstance(result, dict):
            return result

    except (ValueError, SyntaxError):
        pass

    raise ValueError(
        f"Unable to parse Gemini response: {content[:500]}"
    )


# ============================================================
# HISTORY MANAGEMENT
# ============================================================

def save_history(record):
    """Save completed interview sessions locally."""

    with _history_lock:
        try:
            if HISTORY_FILE.exists():
                records = json.loads(
                    HISTORY_FILE.read_text(encoding="utf-8")
                )
            else:
                records = []

            if not isinstance(records, list):
                records = []

            records.append(record)

            HISTORY_FILE.write_text(
                json.dumps(
                    records,
                    indent=4,
                    ensure_ascii=False
                ),
                encoding="utf-8"
            )

        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(
                f"Unable to save interview history: {exc}"
            ) from exc


def get_history():
    """Return previously saved interview sessions."""

    with _history_lock:
        if not HISTORY_FILE.exists():
            return []

        try:
            records = json.loads(
                HISTORY_FILE.read_text(encoding="utf-8")
            )

            return records if isinstance(records, list) else []

        except (OSError, json.JSONDecodeError):
            return []


# ============================================================
# START INTERVIEW
# ============================================================

def start_session(
    interview_type="HR",
    subject="Python",
    difficulty="Beginner",
    question_count=10
):
    """Start a new interview session."""

    valid_types = [
        "HR",
        "Technical",
        "Self Introduction",
        "Mock"
    ]

    if interview_type not in valid_types:
        raise ValueError("Invalid interview type.")

    if difficulty not in DIFFICULTIES:
        raise ValueError("Invalid interview difficulty.")

    try:
        question_count = int(question_count)
    except (TypeError, ValueError):
        raise ValueError("Question count must be a number.")

    question_count = max(1, min(question_count, 30))

    if interview_type == "Technical":
        if subject not in TECHNICAL_SUBJECTS:
            raise ValueError("Please select a valid technical subject.")

    session = {
        "session_id": datetime.now().strftime(
            "%Y%m%d%H%M%S%f"
        ),
        "interview_type": interview_type,
        "subject": subject,
        "difficulty": difficulty,
        "question_count": question_count,
        "questions": [],
        "answers": [],
        "evaluations": [],
        "current_question": None,
        "question_number": 0,
        "status": "active",
        "started_at": datetime.now().isoformat()
    }

    greeting = (
        "Welcome to PlacementAI! I will be your interviewer today. "
        "Please take your time, answer naturally, and treat this as "
        "a real placement interview. Let's begin."
    )

    question = generate_question(session)

    session["current_question"] = question
    session["questions"].append(question)
    session["question_number"] = 1

    return session, greeting, question


# ============================================================
# QUESTION GENERATION
# ============================================================

def generate_question(
    session,
    previous_answer=None,
    evaluation=None
):
    """Generate one interview question at a time."""

    interview_type = session["interview_type"]

    # HR interview question sequence
    if interview_type == "HR":
        index = len(session["questions"])

        if index < len(HR_QUESTIONS) and not previous_answer:
            return HR_QUESTIONS[index]

    # Self introduction
    if interview_type == "Self Introduction":
        return (
            "Please introduce yourself. Include your education, "
            "skills, projects, achievements and career interests."
        )

    context = {
        "interview_type": interview_type,
        "subject": session["subject"],
        "difficulty": session["difficulty"],
        "question_number": len(session["questions"]) + 1,
        "previous_answer": previous_answer or "",
        "previous_evaluation": evaluation or {}
    }

    prompt = f"""
You are an experienced professional placement interviewer.

Generate exactly ONE next interview question.

Interview details:
{json.dumps(context, ensure_ascii=False)}

Rules:
- Ask only one clear question.
- Match the selected difficulty.
- Use the previous answer for a natural follow-up when useful.
- Increase difficulty gradually when the candidate performs well.
- Ask a simpler related question if the candidate struggles.
- Do not repeat previous questions.
- Keep the conversation professional.

Return JSON only:
{{
    "question": "Your next question"
}}
"""

    result = extract_json(call_gemini(prompt))
    question = result.get("question")

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Gemini did not generate a valid question.")

    return question.strip()


# ============================================================
# ANSWER EVALUATION
# ============================================================

def evaluate_answer(session, question, answer):
    """Evaluate one candidate answer using Gemini."""

    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("Please enter an answer before submitting.")

    interview_type = session["interview_type"]

    if interview_type == "Technical":
        criteria = [
            "technical_knowledge",
            "conceptual_understanding",
            "logical_thinking",
            "problem_solving",
            "explanation_skills",
            "accuracy"
        ]

        evaluation_type = (
            "Evaluate technical correctness, missing concepts, "
            "incorrect statements and reasoning."
        )

    else:
        criteria = [
            "communication",
            "grammar_vocabulary",
            "answer_relevance",
            "clarity",
            "professionalism",
            "answer_structure"
        ]

        evaluation_type = (
            "Evaluate communication, grammar, relevance, clarity, "
            "professionalism and answer structure."
        )

    score_template = {
        key: 0 for key in criteria
    }

    prompt = f"""
You are an experienced placement interview evaluator.

Interview type: {interview_type}
Subject: {session['subject']}
Difficulty: {session['difficulty']}

Question:
{question}

Candidate answer:
{answer}

{evaluation_type}

Evaluate fairly. Do not invent candidate information.

Give each score from 0 to 10.
Give specific improvement suggestions.
For technical interviews, explain the correct concept.
For HR interviews, suggest how to improve the response.

Do not claim to measure actual confidence, personality, eye contact,
or physical appearance from text.

Return ONLY a valid JSON object. Use double quotes for all keys
and string values. Do not use Markdown code fences.

Required structure:
{{
    "scores": {json.dumps(score_template)},
    "overall_score": 0,
    "feedback": "Detailed feedback",
    "strengths": ["Strength 1"],
    "improvements": ["Improvement 1"],
    "missing_concepts": ["Missing concept"],
    "correct_explanation": "Correct explanation",
    "suggested_followup": "A relevant follow-up question or empty string"
}}
"""

    result = extract_json(call_gemini(prompt))

    scores = result.get("scores", {})

    if not isinstance(scores, dict):
        scores = {}

    for key in criteria:
        try:
            scores[key] = max(
                0,
                min(10, float(scores.get(key, 0)))
            )
        except (ValueError, TypeError):
            scores[key] = 0

    try:
        result["overall_score"] = max(
            0,
            min(10, float(result.get("overall_score", 0)))
        )
    except (ValueError, TypeError):
        result["overall_score"] = 0

    result["scores"] = scores

    for field in [
        "feedback",
        "correct_explanation",
        "suggested_followup"
    ]:
        result.setdefault(field, "")

    for field in [
        "strengths",
        "improvements",
        "missing_concepts"
    ]:
        if not isinstance(result.get(field), list):
            result[field] = []

    return result


# ============================================================
# SUBMIT ANSWER
# ============================================================

def submit_answer(session, answer):
    """Evaluate current answer and generate the next question."""

    if not session or session.get("status") != "active":
        raise ValueError("There is no active interview session.")

    question = session.get("current_question")

    if not question:
        raise ValueError("No active interview question was found.")

    evaluation = evaluate_answer(
        session,
        question,
        answer
    )

    session["answers"].append(answer)
    session["evaluations"].append(evaluation)

    current_number = session["question_number"]

    result = {
        "question": question,
        "answer": answer,
        "evaluation": evaluation,
        "next_question": None,
        "completed": False
    }

    if current_number >= session["question_count"]:
        session["status"] = "completed"
        result["completed"] = True
        result["report"] = end_session(session)
        return session, result

    next_question = generate_question(
        session,
        previous_answer=answer,
        evaluation=evaluation
    )

    session["current_question"] = next_question
    session["questions"].append(next_question)
    session["question_number"] += 1

    result["next_question"] = next_question

    return session, result


# ============================================================
# INTERVIEW HINT
# ============================================================

def get_hint(session):
    """Generate a helpful hint without revealing the full answer."""

    if not session or session.get("status") != "active":
        raise ValueError("No active interview session.")

    prompt = f"""
You are a helpful placement interview coach.

Current interview question:
{session['current_question']}

Provide one short helpful hint.
Do not provide the complete answer.
Encourage the candidate to think independently.
"""

    return call_gemini(prompt)


# ============================================================
# FINAL INTERVIEW REPORT
# ============================================================

def end_session(session):
    """Generate and save the final performance report."""

    if not session:
        raise ValueError("No interview session found.")

    evaluations = session.get("evaluations", [])

    if not evaluations:
        report = {
            "overall_score": 0,
            "total_questions": 0,
            "correct_answers": 0,
            "strengths": [],
            "improvements": [
                "Complete some interview questions to receive feedback."
            ],
            "summary": "No answers were submitted."
        }

    else:
        scores = [
            item.get("overall_score", 0)
            for item in evaluations
        ]

        average = round(
            sum(scores) / len(scores),
            2
        )

        all_strengths = []
        all_improvements = []

        for item in evaluations:
            all_strengths.extend(item.get("strengths", []))
            all_improvements.extend(item.get("improvements", []))

        prompt = f"""
You are a professional placement interview coach.

Interview type: {session['interview_type']}
Subject: {session['subject']}
Difficulty: {session['difficulty']}

Evaluation results:
{json.dumps(evaluations, ensure_ascii=False)}

Create a concise and useful final improvement plan.

Return JSON only:
{{
    "summary": "Overall performance summary",
    "strengths": ["Strength"],
    "improvements": ["Area to improve"],
    "practice_plan": ["Actionable practice step"],
    "recommended_questions": ["Question to practise"]
}}
"""

        try:
            coaching = extract_json(call_gemini(prompt))

        except Exception:
            coaching = {
                "summary": "Your interview session is complete.",
                "strengths": list(dict.fromkeys(all_strengths)),
                "improvements": list(dict.fromkeys(all_improvements)),
                "practice_plan": [
                    "Review your feedback and practise again."
                ],
                "recommended_questions": []
            }

        report = {
            "overall_score": average,
            "total_questions": len(evaluations),
            "correct_answers": sum(
                1 for score in scores if score >= 6
            ),
            **coaching
        }

    session["status"] = "completed"
    session["completed_at"] = datetime.now().isoformat()
    session["report"] = report

    save_history(session)

    return report


# ============================================================
# SELF INTRODUCTION ANALYSIS
# ============================================================

def analyse_self_introduction(introduction):
    """Evaluate written or transcribed self-introduction."""

    if not isinstance(introduction, str) or not introduction.strip():
        raise ValueError("Please provide your introduction.")

    prompt = f"""
You are a professional placement interview communication coach.

Analyse this candidate's self-introduction:

{introduction}

Evaluate:
- Introduction structure
- Clarity
- Grammar
- Vocabulary
- Professional tone
- Missing useful details
- Unnecessary details
- Weak sentences

Only use information actually present in the introduction.
Never invent a degree, college, skill, project or achievement.

Generate an improved version using only the candidate's real information.
Do not claim to analyse voice, facial expression or posture from text.

Return valid JSON only:
{{
    "overall_score": 0,
    "strengths": ["Strength"],
    "grammar_mistakes": ["Mistake"],
    "missing_details": ["Potential detail to add if true"],
    "unnecessary_details": ["Detail"],
    "improvements": ["Suggestion"],
    "improved_introduction": "Improved introduction"
}}
"""

    result = extract_json(call_gemini(prompt))

    try:
        result["overall_score"] = max(
            0,
            min(10, float(result.get("overall_score", 0)))
        )
    except (ValueError, TypeError):
        result["overall_score"] = 0

    return result
