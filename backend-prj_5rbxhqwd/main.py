import os
from typing import Dict, List, Optional, Tuple
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from database import create_document, get_documents
from schemas import Student, Assessment, SubjectScore

import requests
import json
import numpy as np

app = FastAPI(title="Student Assessment & AI Analysis API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MODEL_PATH = "model.json"
FEATURE_ORDER = ["aptitude", "reasoning", "english"]
CLASS_NAMES = ["Beginner", "Intermediate", "Advanced", "Expert"]


QUESTION_BANK: Dict[str, List[Dict]] = {
    "aptitude": [
        {"id": "apt-1", "prompt": "What is 15% of 200?", "options": {"A": "15", "B": "20", "C": "30", "D": "35"}, "answer": "C"},
        {"id": "apt-2", "prompt": "If a train travels 120 km in 2 hours, what is its average speed?", "options": {"A": "40 km/h", "B": "50 km/h", "C": "60 km/h", "D": "70 km/h"}, "answer": "C"},
        {"id": "apt-3", "prompt": "Simplify: 8/16 + 1/4", "options": {"A": "1/2", "B": "1", "C": "3/4", "D": "5/8"}, "answer": "B"},
        {"id": "apt-4", "prompt": "Find the next number in the series: 2, 6, 12, 20, ?", "options": {"A": "28", "B": "30", "C": "32", "D": "34"}, "answer": "A"},
        {"id": "apt-5", "prompt": "A shop gives 10% discount on a $200 item. What is the final price?", "options": {"A": "$160", "B": "$170", "C": "$180", "D": "$190"}, "answer": "C"},
    ],
    "reasoning": [
        {"id": "rea-1", "prompt": "All roses are flowers. Some flowers fade quickly. Which is true?", "options": {"A": "All roses fade quickly", "B": "Some roses may fade quickly", "C": "No roses fade quickly", "D": "All flowers are roses"}, "answer": "B"},
        {"id": "rea-2", "prompt": "Find the odd one out: Square, Triangle, Circle, Rectangle", "options": {"A": "Square", "B": "Triangle", "C": "Circle", "D": "Rectangle"}, "answer": "C"},
        {"id": "rea-3", "prompt": "If TOMORROW is coded as UPNPSPXX, how is TODAY coded?", "options": {"A": "UPCBZ", "B": "UPCBX", "C": "UPCBY", "D": "UPCBW"}, "answer": "B"},
        {"id": "rea-4", "prompt": "Which figure completes the pattern? (Assume option C)", "options": {"A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D"}, "answer": "C"},
        {"id": "rea-5", "prompt": "Choose the best analogy: HAND : GLOVE :: FOOT : ?", "options": {"A": "Sock", "B": "Shoe", "C": "Toe", "D": "Boot"}, "answer": "A"},
    ],
    "english": [
        {"id": "eng-1", "prompt": "Choose the correct spelling:", "options": {"A": "Accommodate", "B": "Acomodate", "C": "Accomodate", "D": "Acommadate"}, "answer": "A"},
        {"id": "eng-2", "prompt": "Fill in the blank: She ____ to the store yesterday.", "options": {"A": "goes", "B": "gone", "C": "went", "D": "going"}, "answer": "C"},
        {"id": "eng-3", "prompt": "Identify the synonym of 'rapid'.", "options": {"A": "slow", "B": "swift", "C": "late", "D": "dull"}, "answer": "B"},
        {"id": "eng-4", "prompt": "Choose the correct sentence.", "options": {"A": "He don't like coffee.", "B": "He doesn't likes coffee.", "C": "He doesn't like coffee.", "D": "He not like coffee."}, "answer": "C"},
        {"id": "eng-5", "prompt": "Antonym of 'scarce' is:", "options": {"A": "abundant", "B": "rare", "C": "meager", "D": "limited"}, "answer": "A"},
    ],
}


class SubmitPayload(BaseModel):
    name: str
    email: str
    grade_level: Optional[str] = None
    answers: Dict[str, Dict[str, str]]


@app.get("/")
def read_root():
    return {"message": "Student Assessment API running"}


@app.get("/api/subjects")
def get_subjects():
    return {"subjects": list(QUESTION_BANK.keys())}


@app.get("/api/questions")
def get_questions(subject: Optional[str] = None):
    if subject:
        if subject not in QUESTION_BANK:
            raise HTTPException(status_code=404, detail="Subject not found")
        qs = QUESTION_BANK[subject]
        sanitized = [{k: v for k, v in q.items() if k != "answer"} for q in qs]
        return {"subject": subject, "questions": sanitized}
    payload = {}
    for s, qs in QUESTION_BANK.items():
        payload[s] = [{k: v for k, v in q.items() if k != "answer"} for q in qs]
    return payload


# ---------- Scoring helpers ----------

def score_subject(subject: str, answers: Dict[str, str]):
    bank = {q["id"]: q for q in QUESTION_BANK.get(subject, [])}
    correct = 0
    details: Dict[str, str] = {}
    for qid, choice in answers.items():
        correct_answer = bank.get(qid, {}).get("answer")
        if not correct_answer:
            details[qid] = "Unknown question"
            continue
        if choice == correct_answer:
            correct += 1
            details[qid] = "Correct"
        else:
            details[qid] = f"Incorrect. Correct is {correct_answer}"
    total = len(QUESTION_BANK.get(subject, [])) or max(1, len(answers))
    score_pct = round((correct / total) * 100, 2)
    return SubjectScore(subject=subject, score=score_pct, correct=correct, total=total, details=details)


def compute_overall_level(average_score: float) -> str:
    if average_score >= 90:
        return "Expert"
    if average_score >= 75:
        return "Advanced"
    if average_score >= 55:
        return "Intermediate"
    return "Beginner"


# ---------- AI summary (rule-based + optional LLM) ----------

def generate_ai_summary(name: str, scores: List[SubjectScore]) -> str:
    strengths = [s.subject for s in scores if s.score >= 75]
    improvements = [s.subject for s in scores if s.score < 55]
    avg = round(sum(s.score for s in scores) / len(scores), 2) if scores else 0.0
    level = compute_overall_level(avg)

    base_summary = (
        f"Overview for {name}: Overall level {level} with average {avg}%. "
        f"Strengths: {', '.join(strengths) if strengths else 'To be identified'}. "
        f"Areas to improve: {', '.join(improvements) if improvements else 'Maintain consistency across subjects'}."
    )

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return base_summary

    try:
        prompt = (
            "You are an academic advisor AI. Given a student's subject scores, "
            "write a concise, encouraging summary (80-120 words) with 2-3 actionable tips.\n"
            f"Scores: {', '.join([f'{s.subject}:{s.score}%' for s in scores])}.\n"
            f"Overall level: {level}.\n"
        )
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        body = {
            "model": "gpt-4o-mini",
            "messages": [
                {"role": "system", "content": "You are a helpful academic coach."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.7,
        }
        resp = requests.post("https://api.openai.com/v1/chat/completions", json=body, headers=headers, timeout=10)
        if resp.ok:
            data = resp.json()
            content = data.get("choices", [{}])[0].get("message", {}).get("content")
            if content:
                return content.strip()
    except Exception:
        pass

    return base_summary


# ---------- Simple ML (no external libs) ----------

def load_model() -> Optional[Dict]:
    if not os.path.exists(MODEL_PATH):
        return None
    try:
        with open(MODEL_PATH, "r") as f:
            return json.load(f)
    except Exception:
        return None


def save_model(model: Dict):
    with open(MODEL_PATH, "w") as f:
        json.dump(model, f)


def normalize(vec: List[float]) -> np.ndarray:
    # scale 0-100 to 0-1
    return np.array(vec, dtype=float) / 100.0


def vector_from_scores(scores: Dict[str, float]) -> np.ndarray:
    return normalize([scores.get(f, 0.0) for f in FEATURE_ORDER])


def train_linear_regression(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    # Fit weights via least squares: minimize ||Xw - y||
    # Add bias term
    ones = np.ones((X.shape[0], 1))
    Xb = np.hstack([X, ones])
    w = np.linalg.pinv(Xb) @ y
    return w  # last element is bias


def predict_with_weights(w: np.ndarray, x: np.ndarray) -> int:
    # x normalized, w includes bias as last element
    xb = np.append(x, 1.0)
    value = float(xb @ w)
    # clamp to class index range
    idx = int(round(value))
    return max(0, min(len(CLASS_NAMES) - 1, idx))


def recommendations_from_scores(scores: List[SubjectScore], weights: Optional[np.ndarray] = None) -> List[str]:
    tips = []
    weakest = sorted(scores, key=lambda s: s.score)[:2] if scores else []
    for s in weakest:
      if s.subject == "english":
        tips.append("Focus on English: practice grammar drills, read short articles daily, and expand vocabulary with spaced repetition.")
      elif s.subject == "aptitude":
        tips.append("Strengthen Aptitude: revise percentages/ratios daily and solve 10 timed quantitative questions.")
      elif s.subject == "reasoning":
        tips.append("Improve Reasoning: practice pattern and analogy problems; explain your reasoning steps out loud.")
      else:
        tips.append(f"Spend extra time on {s.subject}: review fundamentals and solve targeted practice sets.")

    if weights is not None:
        # feature impact approximated by absolute weight magnitude
        impacts = np.abs(weights[:-1])  # exclude bias
        top_idx = int(np.argmax(impacts))
        tips.append(f"High-impact area: {FEATURE_ORDER[top_idx]}. Improving here most strongly raises your overall level.")

    if not tips:
        tips.append("Great balance across subjects. Maintain consistency and gradually introduce advanced problems.")
    return tips


@app.post("/api/train")
def train_model():
    try:
        docs = get_documents("assessment", {}, limit=1000)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DB error: {e}")

    X_list, y_list = [], []
    for d in docs:
        subj_scores = {s.get("subject"): float(s.get("score", 0)) for s in d.get("scores", [])}
        vec = [subj_scores.get(f, 0.0) for f in FEATURE_ORDER]
        # map label to index
        label = d.get("overall_level")
        if label not in CLASS_NAMES:
            avg = sum(vec) / max(1, len(vec))
            label = compute_overall_level(avg)
        y_idx = CLASS_NAMES.index(label)
        X_list.append(vec)
        y_list.append(y_idx)

    if not X_list:
        raise HTTPException(status_code=400, detail="Not enough data to train. Submit some assessments first.")

    X = normalize(np.array(X_list, dtype=float))
    y = np.array(y_list, dtype=float)
    w = train_linear_regression(X, y)

    model = {"weights": w.tolist(), "features": FEATURE_ORDER, "classes": CLASS_NAMES}
    save_model(model)

    return {"trained": True, "classes": CLASS_NAMES, "samples": len(X_list), "weights": model["weights"]}


@app.get("/api/model-info")
def model_info():
    m = load_model()
    if not m:
        return {"available": False}
    return {"available": True, "classes": m.get("classes", CLASS_NAMES), "features": m.get("features", FEATURE_ORDER), "weights": m.get("weights")}


@app.post("/api/submit")
def submit_assessment(payload: SubmitPayload):
    try:
        create_document("student", Student(name=payload.name, email=payload.email, grade_level=payload.grade_level))
    except Exception:
        pass

    scores: List[SubjectScore] = []
    for subject, ans in payload.answers.items():
        scores.append(score_subject(subject, ans))

    avg = round(sum(s.score for s in scores) / len(scores), 2) if scores else 0
    overall_level = compute_overall_level(avg)
    summary = generate_ai_summary(payload.name, scores)

    # ML prediction if model available
    ml_level = None
    m = load_model()
    weights = None
    if m and "weights" in m:
        weights = np.array(m["weights"], dtype=float)
        score_map = {s.subject: s.score for s in scores}
        x = vector_from_scores(score_map)
        idx = predict_with_weights(weights, x)
        ml_level = m.get("classes", CLASS_NAMES)[idx]

    # Recommendations
    recs = recommendations_from_scores(scores, weights)

    assessment_doc = Assessment(
        student_email=payload.email,
        scores=scores,
        overall_level=overall_level,
        ai_summary=summary,
    )

    try:
        create_document("assessment", assessment_doc)
    except Exception as e:
        return {
            "saved": False,
            "error": str(e),
            "scores": [s.model_dump() for s in scores],
            "overall_level": overall_level,
            "ml_level": ml_level,
            "ai_summary": summary,
            "recommendations": recs,
        }

    return {
        "saved": True,
        "scores": [s.model_dump() for s in scores],
        "overall_level": overall_level,
        "ml_level": ml_level,
        "ai_summary": summary,
        "recommendations": recs,
    }


@app.get("/api/report")
def get_report(student_email: str):
    try:
        docs = get_documents("assessment", {"student_email": student_email}, limit=10)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    if not docs:
        return {"assessments": [], "trends": {}, "message": "No assessments found"}

    by_subject: Dict[str, List[float]] = {}
    for d in docs:
        for s in d.get("scores", []):
            if isinstance(s, dict):
                subj = s.get("subject")
                sc = s.get("score", 0)
            else:
                subj = s.subject
                sc = s.score
            by_subject.setdefault(subj, []).append(sc)

    trends = {k: round(sum(v) / len(v), 2) for k, v in by_subject.items()}
    return {"assessments": docs, "trends": trends}


@app.get("/test")
def test_database():
    response = {"backend": "✅ Running", "database": "❌ Not Available", "database_url": None, "database_name": None, "connection_status": "Not Connected", "collections": []}
    try:
        from database import db
        if db is not None:
            response["database"] = "✅ Available"
            response["database_url"] = "✅ Configured"
            response["database_name"] = db.name if hasattr(db, 'name') else "✅ Connected"
            response["connection_status"] = "Connected"
            try:
                collections = db.list_collection_names()
                response["collections"] = collections[:10]
                response["database"] = "✅ Connected & Working"
            except Exception as e:
                response["database"] = f"⚠️  Connected but Error: {str(e)[:50]}"
        else:
            response["database"] = "⚠️  Available but not initialized"
    except ImportError:
        response["database"] = "❌ Database module not found (run enable-database first)"
    except Exception as e:
        response["database"] = f"❌ Error: {str(e)[:50]}"
    response["database_url"] = "✅ Set" if os.getenv("DATABASE_URL") else "❌ Not Set"
    response["database_name"] = "✅ Set" if os.getenv("DATABASE_NAME") else "❌ Not Set"
    return response


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
