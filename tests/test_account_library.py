import unittest
from uuid import uuid4

from fastapi.testclient import TestClient

from src.web.auth import AuthUser, current_user
from src.web.server import app


class AccountLibraryTests(unittest.TestCase):
    def test_library_requires_authentication(self):
        response = TestClient(app).get("/api/account/library")
        self.assertEqual(response.status_code, 401)

    def test_invalid_event_range_and_bookmark_are_rejected(self):
        uid = str(uuid4())
        app.dependency_overrides[current_user] = lambda: AuthUser(uid, {"sub": uid})
        self.addCleanup(app.dependency_overrides.pop, current_user)
        client = TestClient(app)
        response = client.post(
            "/api/account/events",
            json={"id": str(uuid4()), "title": "Exam", "date": "2026-12-02", "end_date": "2026-12-01", "type": "cert"},
        )
        self.assertEqual(response.status_code, 422)
        response = client.put("/api/account/bookmarks/invalid", json={"title": "Bookmark"})
        self.assertEqual(response.status_code, 422)
