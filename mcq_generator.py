"""Gemini-powered MCQ generation and deterministic scoring."""
import os, json, re, uuid, time
from datetime import datetime
from dotenv import load_dotenv
from database import save_quiz_attempt

SUBJECTS = ["Python","Java","C Programming","Data Structures","DBMS","SQL","Operating Systems","Computer Networks","HTML","CSS","JavaScript","General Aptitude","Logical Reasoning","Verbal Ability"]

def _model():
    load_dotenv()
    key=os.getenv("GOOGLE_API_KEY")
    if not key: raise RuntimeError("GOOGLE_API_KEY is missing from .env.")
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite",google_api_key=key,temperature=0.4)

def _json(text):
    text=str(text).strip()
    text=re.sub(r"^```(?:json)?|```$","",text,flags=re.I|re.M).strip()
    match=re.search(r"\{.*\}",text,re.S)
    if match: text=match.group(0)
    return json.loads(text)

def generate_mcqs(subject,difficulty,count,source="General knowledge",topic="",document_context=""):
    if source=="Uploaded PDF documents":
        if not document_context.strip(): raise ValueError("Upload and index a PDF first, or choose another question source.")
        basis=f"Use ONLY this document content. Do not invent facts:\n{document_context[:18000]}"
    else:
        basis=f"Use reliable general knowledge about {subject}."
    if source=="Specific topic entered by the user":
        if not topic.strip(): raise ValueError("Enter a topic before generating questions.")
        basis=f"Generate questions only about this topic: {topic.strip()}."
    prompt=f"""Create exactly {int(count)} multiple-choice questions for subject {subject}, difficulty {difficulty}.
{basis}
Return only valid JSON in this schema:
{{"questions":[{{"question":"...","options":["A. ...","B. ...","C. ...","D. ..."],"correct_answer":"A. ...","explanation":"...","topic":"...","difficulty":"{difficulty}"}}]}}
Exactly four options, one correct answer. correct_answer must exactly match one option. No markdown."""
    raw=_model().invoke(prompt).content
    if isinstance(raw,list): raw="".join(str(x) for x in raw)
    data=_json(raw)
    qs=data.get("questions",[])
    if len(qs)!=int(count): raise ValueError(f"Gemini returned {len(qs)} questions instead of {count}. Please generate again.")
    for q in qs:
        q["options"]=q.get("options",[])
        if len(q["options"])!=4 or q.get("correct_answer") not in q["options"]:
            raise ValueError("Gemini returned an invalid MCQ format. Please generate again.")
    return qs

def finish_quiz(subject,topic,difficulty,questions,selections,start_time):
    correct=sum(1 for i,q in enumerate(questions) if selections.get(str(i))==q["correct_answer"])
    total=len(questions); pct=round(correct*100/total,2) if total else 0
    duration=max(0,int(time.time()-start_time))
    attempt={"id":str(uuid.uuid4()),"subject":subject,"topic":topic or "",
      "difficulty":difficulty,"total":total,"correct":correct,"percentage":pct,
      "duration_seconds":duration,"created_at":datetime.now().isoformat(timespec="seconds")}
    answers=[]
    for i,q in enumerate(questions):
        selected=selections.get(str(i))
        answers.append({"question":q["question"],"selected":selected,"correct":q["correct_answer"],
          "topic":q.get("topic",topic or subject),"is_correct":selected==q["correct_answer"]})
    save_quiz_attempt(attempt,answers)
    return {"attempt":attempt,"answers":answers,"unanswered":sum(1 for a in answers if not a["selected"])}
