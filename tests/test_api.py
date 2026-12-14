from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from api import auth, config, crud, database, db_init
from api.main import app
from api.models import BotStatus, UserSession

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
    target = urlparse(login.headers["location"])
    params = parse_qs(target.query)
    state = params["state"][0]
    assert login.status_code == 307 and target.netloc == "discord.com"
    assert params["scope"] == ["identify guilds"] and params["response_type"] == ["code"]
    assert params["redirect_uri"] == [config.DISCORD_REDIRECT_URI]
    assert client.cookies["id_state"] == state
    assert "Max-Age=300" in login.headers["set-cookie"]
    assert "client_secret" not in params
    callback = "/api/auth/discord/callback?code=fake&state="
    assert client.get(callback + "wrong").status_code == 400
    assert client.get(callback + state + "&iss=https://other.invalid").status_code == 400

    def discord(request):
        if request.url.path.endswith("/token"):
            form = parse_qs(request.content.decode())
            assert form["grant_type"] == ["authorization_code"]
            assert form["code"] == ["fake"] and form["client_secret"] == ["fake"]
            return httpx.Response(200, json={"access_token": "mock-discord-token"})
        assert request.headers["authorization"] == "Bearer mock-discord-token"
        if request.url.path.endswith("/guilds"):
            return httpx.Response(200, json=[{"id": "1", "permissions": "32"}, {"id": "2", "permissions": "0"}])
        return httpx.Response(200, json={"id": "7", "username": "Tester"})

    factory = httpx.Client
    monkeypatch.setattr(auth.httpx, "Client", lambda **kw: factory(transport=httpx.MockTransport(discord), **kw))
    result = client.get(callback + state + "&iss=https%3A%2F%2Fdiscord.com", follow_redirects=False)
    assert result.status_code == 303 and result.headers["location"] == config.DASHBOARD_URL
    cookie = next(v for v in result.headers.get_list("set-cookie") if v.startswith("id_session="))
    assert "HttpOnly" in cookie and "SameSite=lax" in cookie and "Max-Age=604800" in cookie
    assert "id_state" not in client.cookies
    token = client.cookies["id_session"]
    assert token != "mock-discord-token"
    assert client.get("/api/me").json() == {"id": "7", "username": "Tester", "avatar": None}
    assert client.get(callback + state, follow_redirects=False).status_code == 400
    assert [g["id"] for g in client.get("/api/guilds").json()] == ["1"]
    assert client.get("/api/guilds/1/settings").is_success
    for path in ["settings", "members", "tickets", "audit", "warnings"]:
        assert client.get("/api/guilds/2/" + path).status_code == 404
    assert client.get(WEB + "/settings").status_code == 404
    assert client.put("/api/guilds/2/settings", json={
        "moderation_enabled": True, "welcome_enabled": False, "welcome_message": "test"
    }).status_code == 404
    ticket = client.post(BOT + "/tickets", headers=KEY, json={
        **USER, "guild_id": "1", "subject": "Test", "channel_id": "12345678901234567"
    }).json()
    path = f"/tickets/{ticket['id']}/close"
    assert client.post("/api/guilds/2" + path).status_code == 404
    assert client.post("/api/guilds/1" + path).json()["closed_by"] == "7"
    client.post(BOT + "/guilds/sync", json={"guilds": []}, headers=KEY)
    assert client.get("/api/guilds").json() == []
    assert client.get("/api/guilds/1/tickets").status_code == 404
    login = client.get("/api/auth/discord/login", follow_redirects=False)
    new_state = parse_qs(urlparse(login.headers["location"]).query)["state"][0]
    assert new_state != state
    assert client.get(callback + new_state, follow_redirects=False).status_code == 303
    with database.SessionLocal() as db:
        assert crud.get_session(db, token) is None
    assert token != client.cookies["id_session"]
    token = client.cookies["id_session"]
    assert client.post("/api/auth/logout").is_success
    assert "id_session" not in client.cookies
    with database.SessionLocal() as db:
        assert crud.get_session(db, token) is None
    assert client.get("/api/guilds").status_code == 401


def test_swagger_contract(client):
    assert client.get("/docs").status_code == 200
    spec = client.get("/openapi.json").json()
    assert spec["components"]["securitySchemes"]["InternalKey"] == {
        "type": "apiKey", "in": "header", "name": "X-Internal-Key",
    }
    methods = [(path, op) for path, group in spec["paths"].items() for op in group.values()]
    assert len(methods) == 28 and "/api/heartbeat" not in spec["paths"]
    assert sum(path.startswith(BOT + "/") for path, _ in methods) == 13
    for path, operation in methods:
        responses = operation["responses"]
        if path.startswith(BOT + "/"):
            assert operation["security"] == [{"InternalKey": []}]
            assert "401" in responses
        else:
            assert not operation.get("security")
        if path == "/api/auth/discord/login":
            assert "307" in responses
        elif path == "/api/auth/discord/callback":
            assert "303" in responses
        else:
            assert responses["200"]["content"]["application/json"]["schema"], path


def test_key_and_session_modes(client, monkeypatch):
    monkeypatch.setattr(config, "INTERNAL_API_KEY", "")
    result = client.post(BOT + "/heartbeat", json={}, headers=KEY)
    assert result.status_code == 401
    assert result.json() == {"detail": "Invalid or missing X-Internal-Key"}
    monkeypatch.setattr(config, "APP_ENV", "prod")
    assert client.get("/api/auth/config").json()["required"]
    assert client.get("/api/guilds").status_code == 401
    assert client.get("/api/auth/discord/login").status_code == 503
    assert client.get("/api/health").status_code == 200


def test_expired_session(client, monkeypatch):
    monkeypatch.setattr(config, "DISCORD_CLIENT_SECRET", "test")
    with database.SessionLocal() as db:
        row = crud.create_session(db, "7", "Tester", None, ["1"])
        token = row.token
        row.expires_at = crud.utcnow() - timedelta(seconds=1)
        db.commit()
    client.cookies.set("id_session", token)
    for url in ("/api/me", "/api/guilds", WEB + "/settings"):
        result = client.get(url)
        assert result.status_code == 401
        assert result.json() == {"detail": "Login required"}


@pytest.mark.parametrize("origin", ["http://localhost:5173", "http://127.0.0.1:5173"])
def test_dashboard_cors(client, origin):
    response = client.options(WEB + "/settings", headers={
        "Origin": origin,
        "Access-Control-Request-Method": "PUT",
        "Access-Control-Request-Headers": "content-type",
    })
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin
    assert response.headers["access-control-allow-credentials"] == "true"


def test_cancelled_and_failed_login(client, monkeypatch, caplog):
    monkeypatch.setattr(config, "DISCORD_CLIENT_ID", "123")
    monkeypatch.setattr(config, "DISCORD_CLIENT_SECRET", "test-secret-value")
    monkeypatch.setattr(config, "DISCORD_REDIRECT_URI", "http://testserver/api/auth/discord/callback")
    callback = "/api/auth/discord/callback"

    def unavailable(code):
        raise httpx.ReadTimeout("test-secret-value")

    monkeypatch.setattr(auth, "discord_identity", unavailable)
    for query, status in [({"error": "access_denied"}, 400), ({}, 400), ({"code": "test"}, 502)]:
        client.get("/api/auth/discord/login", follow_redirects=False)
        state = client.cookies["id_state"]
        response = client.get(callback, params={"state": state, **query})
        assert response.status_code == status
        assert response.headers["cache-control"] == "no-store"
        assert not {"id_session", "id_state"}.intersection(client.cookies)
        assert "test-secret-value" not in response.text
    assert "test-secret-value" not in caplog.text
    with database.SessionLocal() as db:
        assert db.query(UserSession).count() == 0


@pytest.mark.parametrize("section", ["members", "tickets", "audit", "warnings"])
def test_list_contract(client, section):
    url = f"{WEB}/{section}"
    page = client.get(url).json()
    assert set(page) == {"items", "limit", "offset", "total"}
    assert page["limit"] == 20 and page["offset"] == 0
    assert page["total"] == len(page["items"]) > 0
    assert client.get(url, params={"offset": page["total"]}).json()["items"] == []
    for query in ["limit=0", "limit=101", "offset=-1"]:
        assert client.get(url + "?" + query).status_code == 422
