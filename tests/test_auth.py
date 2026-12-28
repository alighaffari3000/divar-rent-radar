import unittest
from contextlib import ExitStack
from unittest.mock import patch

from fastapi.testclient import TestClient

from divar_rent_radar import config
from web import auth
from web.app import app


class AdminLoginTests(unittest.TestCase):
    credentials = {"username": "مدیر", "password": "test-only + رمز"}

    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.multiple(
            config, ADMIN_USERNAME=self.credentials["username"],
            ADMIN_PASSWORD=self.credentials["password"],
        ))
        stack.enter_context(patch.object(auth, "_sessions", {}))
        stack.enter_context(patch("web.app.Store", side_effect=AssertionError("Unexpected DB access")))
        self.client = stack.enter_context(TestClient(app, follow_redirects=False))

    def test_panel_requires_login(self):
        for path in ("/", "/static/index.html", "/docs", "/openapi.json"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 303)
                self.assertEqual(response.headers["location"], "/login")

    def test_api_requires_login_before_processing_any_request(self):
        for path, methods in app.openapi()["paths"].items():
            if not path.startswith("/api/"):
                continue
            url = path.format(kind="bookmark", token="abcd", search_id=1)
            for method in methods:
                with self.subTest(method=method, path=path):
                    response = self.client.request(method, url)
                    self.assertEqual(response.status_code, 401)
                    self.assertEqual(response.headers["www-authenticate"], "Session")

    def test_missing_password_locks_panel_but_preserves_bot_links(self):
        config.ADMIN_PASSWORD = "  "
        self.assertEqual(self.client.get("/").status_code, 503)
        self.assertEqual(self.client.post("/login", data=self.credentials).status_code, 503)
        response = self.client.get("/go/abcd")
        self.assertEqual(response.headers["location"], "https://divar.ir/v/abcd")

    def test_invalid_credentials(self):
        self.assertEqual(self.client.get("/login").status_code, 200)
        for field in self.credentials:
            response = self.client.post("/login", data={**self.credentials, field: "wrong"})
            self.assertEqual(response.status_code, 401)
            self.assertNotIn("wrong", response.text)
            self.assertNotIn(auth.COOKIE, self.client.cookies)

    def test_login_and_logout_revoke_the_session(self):
        response = self.client.post("/login", data=self.credentials)
        self.assertEqual(response.status_code, 303)
        self.assertEqual(response.headers["location"], "/")
        self.assertIn("HttpOnly", response.headers["set-cookie"])
        self.assertIn("SameSite=strict", response.headers["set-cookie"])
        token = self.client.cookies[auth.COOKIE]
        panel = self.client.get("/")
        self.assertEqual(panel.status_code, 200)
        self.assertEqual(panel.headers["cache-control"], "no-store")
        self.assertEqual(self.client.get("/api/districts").status_code, 200)

        self.assertEqual(self.client.post("/logout").headers["location"], "/login")
        self.assertNotIn(auth.COOKIE, self.client.cookies)
        self.client.cookies.set(auth.COOKIE, token)
        self.assertEqual(self.client.get("/api/districts").status_code, 401)

    def test_expired_session(self):
        with patch.object(auth, "time") as clock:
            clock.monotonic.return_value = 100
            self.client.post("/login", data=self.credentials)
            clock.monotonic.return_value += auth.SESSION_TTL
            self.assertEqual(self.client.get("/api/districts").status_code, 401)

    def test_divar_auth_error_does_not_request_an_admin_login(self):
        self.client.post("/login", data=self.credentials)
        with patch.object(config, "DIVAR_AUTH_TOKEN", "expired"), patch(
            "divar_rent_radar.collector.fetch_phone", side_effect=PermissionError("expired")
        ):
            response = self.client.get("/api/post/abcd/phone")
        self.assertEqual(response.status_code, 401)
        self.assertNotIn("www-authenticate", response.headers)
        self.assertEqual(self.client.get("/api/districts").status_code, 200)

    def test_https_cookie_and_cross_origin_post(self):
        self.client.base_url = "https://panel.example"
        response = self.client.post("/login", data=self.credentials,
                                    headers={"Origin": "https://panel.example"})
        self.assertIn("Secure", response.headers["set-cookie"])
        response = self.client.post("/logout", headers={"Origin": "https://other.example"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.get("/api/districts").status_code, 200)
