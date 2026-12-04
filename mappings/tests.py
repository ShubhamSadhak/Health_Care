from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

User = get_user_model()
PASSWORD = "StrongPass#2026"


class FullFlowTests(APITestCase):
    def register_and_login(self, email, name="Test User"):
        r = self.client.post("/api/auth/register/", {"name": name, "email": email, "password": PASSWORD})
        self.assertEqual(r.status_code, 201, r.data)
        r = self.client.post("/api/auth/login/", {"email": email, "password": PASSWORD})
        self.assertEqual(r.status_code, 200, r.data)
        return r.data["access"]

    def auth(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_auth_validation(self):
        self.register_and_login("a@example.com")
        r = self.client.post("/api/auth/register/", {"name": "X", "email": "A@example.com", "password": PASSWORD})
        self.assertEqual(r.status_code, 400)  # duplicate email (case-insensitive)
        r = self.client.post("/api/auth/register/", {"name": "X", "email": "b@example.com", "password": "123"})
        self.assertEqual(r.status_code, 400)  # weak password
        r = self.client.post("/api/auth/login/", {"email": "a@example.com", "password": "wrong"})
        self.assertEqual(r.status_code, 401)

    def test_requires_authentication(self):
        for url in ("/api/patients/", "/api/doctors/", "/api/mappings/"):
            self.assertEqual(self.client.get(url).status_code, 401)

    def test_patient_ownership(self):
        t1 = self.register_and_login("u1@example.com")
        t2 = self.register_and_login("u2@example.com")
        self.auth(t1)
        r = self.client.post("/api/patients/", {"name": "Pat", "age": 30, "gender": "M"})
        self.assertEqual(r.status_code, 201, r.data)
        pid = r.data["id"]
        self.assertEqual(len(self.client.get("/api/patients/").data), 1)
        r = self.client.put(f"/api/patients/{pid}/", {"name": "Pat B", "age": 31, "gender": "M"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.post("/api/patients/", {"name": "Bad", "age": 500, "gender": "M"}).status_code, 400)
        self.auth(t2)
        self.assertEqual(self.client.get("/api/patients/").data, [])
        self.assertEqual(self.client.get(f"/api/patients/{pid}/").status_code, 404)
        self.assertEqual(self.client.delete(f"/api/patients/{pid}/").status_code, 404)

    def test_doctor_permissions(self):
        t1 = self.register_and_login("u1@example.com")
        t2 = self.register_and_login("u2@example.com")
        self.auth(t1)
        data = {"name": "Who", "email": "dr@example.com", "specialization": "Cardiology", "experience_years": 10}
        r = self.client.post("/api/doctors/", data)
        self.assertEqual(r.status_code, 201, r.data)
        did = r.data["id"]
        self.assertEqual(self.client.post("/api/doctors/", data).status_code, 400)  # duplicate email
        self.auth(t2)
        self.assertEqual(len(self.client.get("/api/doctors/").data), 1)  # everyone can read
        self.assertEqual(self.client.get(f"/api/doctors/{did}/").status_code, 200)
        self.assertEqual(self.client.put(f"/api/doctors/{did}/", data).status_code, 403)
        self.assertEqual(self.client.delete(f"/api/doctors/{did}/").status_code, 403)
        self.auth(t1)
        self.assertEqual(self.client.delete(f"/api/doctors/{did}/").status_code, 204)

    def test_mappings(self):
        t1 = self.register_and_login("u1@example.com")
        t2 = self.register_and_login("u2@example.com")
        self.auth(t1)
        pid = self.client.post("/api/patients/", {"name": "Pat", "age": 40, "gender": "F"}).data["id"]
        did = self.client.post("/api/doctors/", {"name": "Doc", "email": "d@example.com", "specialization": "ENT"}).data["id"]

        r = self.client.post("/api/mappings/", {"patient": pid, "doctor": did})
        self.assertEqual(r.status_code, 201, r.data)
        mid = r.data["id"]
        self.assertEqual(self.client.post("/api/mappings/", {"patient": pid, "doctor": did}).status_code, 400)
        self.assertEqual(self.client.post("/api/mappings/", {"patient": pid, "doctor": 9999}).status_code, 400)

        self.assertEqual(len(self.client.get("/api/mappings/").data), 1)
        r = self.client.get(f"/api/mappings/{pid}/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data[0]["doctor_details"]["name"], "Doc")

        self.auth(t2)  # other user can't assign to / view / delete someone else's patient data
        self.assertEqual(self.client.post("/api/mappings/", {"patient": pid, "doctor": did}).status_code, 400)
        self.assertEqual(self.client.get(f"/api/mappings/{pid}/").status_code, 404)
        self.assertEqual(self.client.delete(f"/api/mappings/{mid}/").status_code, 404)

        self.auth(t1)
        self.assertEqual(self.client.delete(f"/api/mappings/{mid}/").status_code, 204)
        self.assertEqual(self.client.get(f"/api/mappings/{pid}/").data, [])
