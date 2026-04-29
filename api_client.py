import requests
import os

API_URL = os.getenv("API_URL", "http://localhost:8000")

class EscapeAPI:
    def __init__(self):
        self.token = None
        self.username = None

    def login(self, username, password):
        res = requests.post(f"{API_URL}/token/", json={"username": username, "password": password})
        if res.status_code == 200:
            self.token = res.json()["access"]
            self.username = username
            return True
        return False

    def submit_session(self, difficulty, time_taken, questions, correct, completed):
        if not self.token: return False
        headers = {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"}
        data = {
            "user": self.username,
            "difficulty": difficulty,
            "time_taken": time_taken,
            "questions_answered": questions,
            "correct_answers": correct,
            "completed": completed
        }
        res = requests.post(f"{API_URL}/sessions/", headers=headers, json=data)
        return res.status_code == 201