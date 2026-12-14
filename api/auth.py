import secrets
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from api import config, crud
from api.database import get_db
from api.models import UserSession

router = APIRouter(prefix="/api")
DISCORD_API = "https://discord.com/api/v10"


async def require_internal_api_key(
    x_internal_key: str | None = Header(default=None, alias="X-Internal-Key"),
) -> None:
    if not config.INTERNAL_API_KEY or not x_internal_key or not secrets.compare_digest(
        x_internal_key.encode(), config.INTERNAL_API_KEY.encode()
    ):
        raise HTTPException(401, "Invalid or missing X-Internal-Key")


internal_auth = [Depends(require_internal_api_key)]


def login_required() -> bool:
    return config.APP_ENV != "dev" or bool(config.DISCORD_CLIENT_SECRET)


def dashboard_session(
    id_session: str | None = Cookie(None), db: Session = Depends(get_db)
) -> UserSession | None:
    if not login_required():
        return None
    session = crud.get_session(db, id_session) if id_session else None
    if session is None:
        raise HTTPException(401, "Login required")
    return session


def require_guild(db: Session, guild_id: str) -> None:
    guild = crud.get_guild(db, guild_id)
    if not guild or not guild.bot_present:
        raise HTTPException(404, "Guild not found")


def check_access(
    guild_id: str,
    session: UserSession | None = Depends(dashboard_session),
    db: Session = Depends(get_db),
) -> None:
    if session and (guild_id == crud.DEMO_GUILD_ID or guild_id not in session.guilds_json):
        raise HTTPException(404, "Guild not found")
    require_guild(db, guild_id)


@router.get("/auth/config")
def auth_config():
    required = login_required()
    return {"required": required, "login_url": "/api/auth/discord/login" if required else None}


def ensure_configured():
    if not config.DISCORD_CLIENT_ID or not config.DISCORD_CLIENT_SECRET:
        raise HTTPException(503, "Discord login is not configured")


@router.get("/auth/discord/login")
def login():
    ensure_configured()
    state = secrets.token_urlsafe(32)
    query = urlencode({
        "client_id": config.DISCORD_CLIENT_ID,
        "redirect_uri": config.DISCORD_REDIRECT_URI,
        "response_type": "code",
        "scope": "identify guilds",
        "state": state,
    })
    response = RedirectResponse(f"https://discord.com/oauth2/authorize?{query}")
    response.set_cookie("id_state", state, max_age=300, httponly=True, samesite="lax",
                        secure=config.DISCORD_REDIRECT_URI.startswith("https://"))
    return response


def discord_identity(code: str) -> tuple[dict, list[str]]:
    with httpx.Client(timeout=5.0) as client:
        token = client.post("https://discord.com/api/oauth2/token", data={
            "client_id": config.DISCORD_CLIENT_ID,
            "client_secret": config.DISCORD_CLIENT_SECRET,
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": config.DISCORD_REDIRECT_URI,
        })
        token.raise_for_status()
        headers = {"Authorization": "Bearer " + token.json()["access_token"]}
        user = client.get(f"{DISCORD_API}/users/@me", headers=headers)
        user.raise_for_status()
        guilds = client.get(f"{DISCORD_API}/users/@me/guilds", headers=headers, params={"limit": 200})
        guilds.raise_for_status()
        ids = [g["id"] for g in guilds.json() if int(g["permissions"]) & 0x20]
        return user.json(), ids


@router.get("/auth/discord/callback")
def callback(
    code: str, state: str, id_state: str | None = Cookie(None),
    db: Session = Depends(get_db),
):
    ensure_configured()
    if not id_state or not secrets.compare_digest(id_state.encode(), state.encode()):
        raise HTTPException(400, "Invalid OAuth state")
    try:
        user, ids = discord_identity(code)
        user_id, username = user["id"], user["username"]
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        raise HTTPException(502, "Discord login failed") from None
    crud.delete_expired_sessions(db)
    session = crud.create_session(db, user_id, username, user.get("avatar"), ids)
    response = RedirectResponse(config.DASHBOARD_URL, status_code=303)
    response.delete_cookie("id_state")
    response.set_cookie("id_session", session.token, max_age=7 * 86400, httponly=True,
                        secure=config.DISCORD_REDIRECT_URI.startswith("https://"), samesite="lax")
    return response


@router.get("/me")
def me(session: UserSession | None = Depends(dashboard_session)):
    if session is None:
        raise HTTPException(401, "Login required")
    return {"id": session.user_id, "username": session.username, "avatar": session.avatar}


@router.post("/auth/logout")
def logout(response: Response, session: UserSession | None = Depends(dashboard_session),
           db: Session = Depends(get_db)):
    if session:
        crud.delete_session(db, session.token)
    response.delete_cookie("id_session")
    return {"ok": True}
