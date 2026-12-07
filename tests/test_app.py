"""Tests that run without a Supabase project, using a fake client."""

import importlib

from fastapi.testclient import TestClient


class FakeQuery:
    def __init__(self, store):
        self.store = store

    def select(self, *_):
        return self

    def order(self, *_, **__):
        return self

    def insert(self, row):
        self.store.rows.append(row)
        return self

    def execute(self):
        return type("R", (), {"data": list(self.store.rows)})()


class FakeBucket:
    def __init__(self, store):
        self.store = store

    def create_signed_upload_url(self, path):
        url = f"https://example.supabase.co/storage/v1/object/upload/sign/photos/{path}?token=t"
        return {"signed_url": url, "signedUrl": url, "token": "t", "path": path}

    def get_public_url(self, path):
        return f"https://example.supabase.co/storage/v1/object/public/photos/{path}?"

    def remove(self, paths):
        self.store.removed.extend(paths)


class FakeStorage:
    def __init__(self, store):
        self.store = store

    def from_(self, _):
        return FakeBucket(self.store)


class FakeSupabase:
    def __init__(self):
        self.rows = []
        self.removed = []
        self.storage = FakeStorage(self)

    def table(self, _):
        return FakeQuery(self)


def load_app(monkeypatch, configured=True):
    if configured:
        monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
        monkeypatch.setenv("SUPABASE_KEY", "test-key")
    else:
        monkeypatch.delenv("SUPABASE_URL", raising=False)
        monkeypatch.delenv("SUPABASE_KEY", raising=False)

    import settings
    import main

    importlib.reload(settings)
    importlib.reload(main)
    return main


def test_starts_without_settings(monkeypatch):
    main = load_app(monkeypatch, configured=False)
    client = TestClient(main.app)

    response = client.get("/")
    assert response.status_code == 200
    assert "not connected yet" in response.text

    response = client.post("/upload/sign", json={"filename": "a.png", "size": 10})
    assert response.status_code == 503


def test_direct_upload_flow(monkeypatch):
    main = load_app(monkeypatch)
    fake = FakeSupabase()
    main._supabase = fake
    client = TestClient(main.app)

    response = client.post("/upload/sign", json={"filename": "clip.MP4", "size": 50 * 1024 * 1024})
    assert response.status_code == 200
    signed = response.json()
    assert signed["media_type"] == "video"
    assert signed["stored_name"].endswith(".mp4")
    assert "token=" in signed["upload_url"]

    response = client.post(
        "/upload/complete",
        json={"title": "My clip", "stored_name": signed["stored_name"]},
    )
    assert response.status_code == 200
    assert fake.rows[0]["media_type"] == "video"
    assert not fake.rows[0]["image_url"].endswith("?")

    response = client.get("/")
    assert "My clip" in response.text


def test_sign_rejects_bad_input(monkeypatch):
    main = load_app(monkeypatch)
    main._supabase = FakeSupabase()
    client = TestClient(main.app)

    assert client.post("/upload/sign", json={"filename": "a.exe", "size": 10}).status_code == 400
    assert client.post("/upload/sign", json={"filename": "a.png", "size": 0}).status_code == 400
    too_big = 11 * 1024 * 1024
    assert client.post("/upload/sign", json={"filename": "a.png", "size": too_big}).status_code == 413
    bad_name = {"title": "x", "stored_name": "../secret.png"}
    assert client.post("/upload/complete", json=bad_name).status_code == 400
