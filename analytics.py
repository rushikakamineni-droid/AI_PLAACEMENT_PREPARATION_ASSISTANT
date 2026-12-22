"""Real application analytics and chart data."""
from database import analytics_data

def get_analytics():
    data=analytics_data()
    data["insights"]=[]
    subjects=data["subjects"]
    if subjects:
        data["insights"].append(f"Strongest subject so far: {subjects[0]['subject']} ({subjects[0]['average']:.1f}%).")
        data["insights"].append(f"Subject needing most practice: {subjects[-1]['subject']} ({subjects[-1]['average']:.1f}%).")
    else:
        data["insights"].append("Complete an MCQ quiz to unlock subject-wise performance insights.")
    if data["quiz_attempts"] and data["average_score"] < 60:
        data["insights"].append("Review explanations after each quiz and practise the lowest-scoring topics.")
    elif data["quiz_attempts"]:
        data["insights"].append("Keep practising consistently to maintain and improve your scores.")
    if not data["interviews"]:
        data["insights"].append("Complete an interview practice session to track interview performance.")
    return data
