import os

import requests

API_URL = os.getenv("API_URL", "http://localhost:8000")


class EscapeAPI:
    def __init__(self):
        self.token = None
        self.username = None

    def login(self, username, password):
        try:
            res = requests.post(
                f"{API_URL}/token/",
                json={"username": username, "password": password},
                timeout=10,
            )
        except requests.RequestException:
            return False
        if res.status_code == 200:
            self.token = res.json()["access"]
            self.username = username
            return True
        return False

    def submit_session(self, difficulty, time_taken, questions, correct, completed):
        if not self.token:
            return False
        headers = {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"}
        data = {
            "user": self.username,
            "difficulty": difficulty,
            "time_taken": time_taken,
            "questions_answered": questions,
            "correct_answers": correct,
            "completed": completed,
        }
        try:
            res = requests.post(f"{API_URL}/sessions/", headers=headers, json=data, timeout=10)
        except requests.RequestException:
            return False
        return res.status_code == 201

    def get_room(self, room_id):
        if not self.token:
            return None
        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            res = requests.get(f"{API_URL}/rooms/{room_id}/", headers=headers, timeout=10)
        except requests.RequestException:
            return None
        if res.status_code == 200:
            return res.json()
        return None

    def get_room_questions(self, room_id):
        if not self.token:
            return None
        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            res = requests.get(f"{API_URL}/rooms/{room_id}/questions/", headers=headers, timeout=10)
        except requests.RequestException:
            return None
        if res.status_code == 200:
            return res.json()
        return None

    def submit_room_session(self, room_id, time_taken, questions_answered, correct_answers, completed):
        if not self.token:
            return False
        headers = {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"}
        data = {
            "room": room_id,
            "time_taken": time_taken,
            "questions_answered": questions_answered,
            "correct_answers": correct_answers,
            "completed": completed,
        }
        try:
            res = requests.post(f"{API_URL}/room-sessions/", headers=headers, json=data, timeout=10)
        except requests.RequestException:
            return False
        return res.status_code == 201
