from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from api import auth, config, crud, database, db_init
from api.main import app
from api.models import BotStatus

KEY = {"X-Internal-Key": "test-key"}
G = "demo-guild-1"
WEB = f"/api/guilds/{G}"
BOT = "/api/internal"
USER = {"guild_id": G, "user_id": "42", "user_name": "Алексей"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}", connect_args={"check_same_thread": False})
    event.listen(engine, "connect", database.configure_sqlite)
    factory = sessionmaker(bind=engine, autoflush=False)
    monkeypatch.setattr(database, "SessionLocal", factory)
    monkeypatch.setattr(db_init, "SessionLocal", factory)
    monkeypatch.setattr(db_init, "engine", engine)
    monkeypatch.setattr(db_init, "APP_ENV", "dev")
    monkeypatch.setattr(config, "APP_ENV", "dev")
    monkeypatch.setattr(config, "DISCORD_CLIENT_SECRET", "")
    monkeypatch.setattr(config, "INTERNAL_API_KEY", KEY["X-Internal-Key"])
    with TestClient(app) as c:
        yield c
    engine.dispose()


def test_settings_and_audit(client):
    assert client.get("/api/health").json() == {"ok": True}
    assert client.get("/api/auth/config").json() == {"required": False, "login_url": None}
    assert client.get("/api/guilds").json()[0]["id"] == G
    assert client.get("/api/guilds/missing/settings").status_code == 404
    assert not client.get(WEB + "/settings").json()["tickets_enabled"]
    body = dict(moderation_enabled=True, welcome_enabled=True, welcome_message="Привет, {user}!",
                tickets_enabled=True, ticket_category_id="12345678901234567", log_channel_id="")
    result = client.put(WEB + "/settings", json=body)
    assert result.status_code == 200 and result.json()["log_channel_id"] is None
    assert result.json() == client.get(WEB + "/settings").json()
    entries = client.get(WEB + "/audit?action=settings.updated").json()
    assert any(e["details"] == "welcome_enabled: false → true" for e in entries["items"])
    client.put(WEB + "/settings", json=body)
    assert client.get(WEB + "/audit?action=settings.updated").json()["total"] == entries["total"]
    for field in ({"welcome_message": "a" * 501}, {"welcome_channel_id": "abc"}, {"ticket_category_id": "1"}):
        assert client.put(WEB + "/settings", json={**body, **field}).status_code == 422


def test_all_internal_methods_need_key(client):
    for path, methods in app.openapi()["paths"].items():
        if not path.startswith(BOT + "/"):
            continue
        url = path.replace("{guild_id}", G).replace("{ticket_id}", "1")
        for method in methods:
            for headers in ({}, {"X-Internal-Key": "wrong"}):
                result = client.request(method, url, headers=headers)
                assert result.status_code == 401, (url, result.text)
    assert client.post("/api/heartbeat", json={}).status_code == 404


def test_heartbeat_and_guilds(client, monkeypatch):
    assert client.post(BOT + "/heartbeat", json={"guild_count": 1}, headers=KEY).status_code == 200
    assert client.get("/api/status").json()["online"]
    monkeypatch.setattr(crud, "BOT_OFFLINE_AFTER_SEC", 1)
    with database.SessionLocal.begin() as db:
        db.get(BotStatus, 1).last_heartbeat = crud.utc_iso(crud.utcnow() - timedelta(seconds=2))
    assert not client.get("/api/status").json()["online"]
    for guilds in ([{"id": "1", "name": "Server"}], []):
        assert client.post(BOT + "/guilds/sync", json={"guilds": guilds}, headers=KEY).is_success
        assert {g["id"] for g in client.get("/api/guilds").json()} == {G, *(g["id"] for g in guilds)}
    assert client.get("/api/guilds/1/settings").status_code == 404


def test_members_warnings_and_events(client):
    assert client.get(BOT + f"/guilds/{G}/settings", headers=KEY).json() == client.get(WEB + "/settings").json()
    assert client.post(BOT + "/members/sync", headers=KEY, json={"guild_id": G, "members": []}).is_success
    assert client.post(BOT + "/members/join", headers=KEY, json=USER).is_success
    warn = {**USER, "moderator_id": "3", "reason": "спам"}
    assert client.post(BOT + "/warnings", headers=KEY, json={**warn, "reason": "x"*301}).status_code == 422
    for n in range(1, 3):
        assert client.post(BOT + "/warnings", headers=KEY, json=warn).json()["total"] == n
    assert client.get(WEB + "/warnings?limit=1&offset=1").json()["total"] == 3
    assert client.get(WEB + "/warnings?user_id=42").json()["total"] == 2
    assert client.get(WEB + "/audit?action=warning.created").json()["total"] == 3
    assert len(client.get(BOT + f"/guilds/{G}/warnings?user_id=42", headers=KEY).json()) == 2
    assert client.get(WEB + "/members?q=АЛЕКС").json()["items"][0]["warning_count"] == 2
    payload = {**USER, "action": "kick", "moderator_id": "3", "details": "спам"}
    assert client.post(BOT + "/events", headers=KEY, json=payload).is_success
    assert client.get(WEB + "/audit?action=member.kicked").json()["total"] == 1
    assert client.post(BOT + "/members/leave", headers=KEY, json=USER).is_success
    assert client.get(WEB + "/members").json()["total"] == 0


def test_tickets_across_clients(client):
    data = {**USER, "subject": "вопрос", "channel_id": "123456789012345678"}
    ticket = client.post(BOT + "/tickets", headers=KEY, json=data).json()
    assert client.get(WEB + "/tickets?status=open").json()["items"][0] == ticket
    path = f"/tickets/{ticket['id']}"
    closed = client.post(WEB + path + "/close").json()
    assert closed["closed_by"] == "dashboard"
    assert client.post(BOT + path + "/close", json={"guild_id": G, "closed_by": "42"}, headers=KEY).json() == closed
    assert client.get(WEB + "/audit?action=ticket.closed").json()["total"] == 1
    assert client.get(BOT + "/tickets/pending", headers=KEY).json() == [closed]
    assert client.post(BOT + path + "/acked", json={"guild_id": G}, headers=KEY).is_success
    assert client.get(BOT + "/tickets/pending", headers=KEY).json() == []
    assert client.post(WEB + "/tickets/999/close").status_code == 404


def test_discord_session_and_access(client, monkeypatch):
    monkeypatch.setattr(config, "DISCORD_CLIENT_SECRET", "fake")
    monkeypatch.setattr(config, "DISCORD_CLIENT_ID", "123")
    monkeypatch.setattr(config, "DISCORD_REDIRECT_URI", "http://testserver/api/auth/discord/callback")
    assert client.get("/api/guilds").status_code == 401
    assert client.get("/api/health").status_code == 200
    assert client.get(WEB + "/settings").status_code == 401
    assert client.get("/api/auth/config").json()["required"]
    guilds = [{"id": "1", "name": "Mine"}, {"id": "2", "name": "Other"}]
    assert client.post(BOT + "/guilds/sync", json={"guilds": guilds}, headers=KEY).is_success
    login = client.get("/api/auth/discord/login", follow_redirects=False)
    state = parse_qs(urlparse(login.headers["location"]).query)["state"][0]
    callback = "/api/auth/discord/callback?code=fake&state="
    assert client.get(callback + "wrong").status_code == 400

    def discord(request):
        if request.url.path.endswith("/token"):
            return httpx.Response(200, json={"access_token": "fake"})
        if request.url.path.endswith("/guilds"):
            return httpx.Response(200, json=[{"id": "1", "permissions": "32"}, {"id": "2", "permissions": "0"}])
        return httpx.Response(200, json={"id": "7", "username": "Tester"})

    factory = httpx.Client
    monkeypatch.setattr(auth.httpx, "Client", lambda **kw: factory(transport=httpx.MockTransport(discord), **kw))
    assert client.get(callback + state, follow_redirects=False).status_code == 303
    assert client.get("/api/me").json()["id"] == "7"
    assert [g["id"] for g in client.get("/api/guilds").json()] == ["1"]
    assert client.get("/api/guilds/1/settings").is_success
    for path in ["settings", "members", "tickets", "audit", "warnings"]:
        assert client.get("/api/guilds/2/" + path).status_code == 404
    assert client.post("/api/auth/logout").is_success
    assert client.get("/api/guilds").status_code == 401
