import secrets
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.security import APIKeyHeader
from pydantic import TypeAdapter
from sqlalchemy.orm import Session

from api import config, crud, schemas
from api.database import get_db
from api.models import UserSession

router = APIRouter(prefix="/api", tags=["Вход через Discord"])
DISCORD_API = "https://discord.com/api/v10"
SESSION_SECONDS = 7 * 86400
NO_STORE = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"}
OAUTH_DISABLED = {503: {"model": schemas.ErrorResponse, "description": "OAuth не настроен"}}
LOGIN_ERROR = {401: {"model": schemas.ErrorResponse, "description": "Нужен вход через Discord"}}
internal_key = APIKeyHeader(name="X-Internal-Key", scheme_name="InternalKey", auto_error=False)


async def require_internal_api_key(
    x_internal_key: str | None = Depends(internal_key),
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


@router.get("/auth/config", response_model=schemas.AuthConfig)
def auth_config():
    required = login_required()
    return {"required": required, "login_url": "/api/auth/discord/login" if required else None}


def ensure_configured():
    if not config.DISCORD_CLIENT_ID or not config.DISCORD_CLIENT_SECRET:
        raise HTTPException(503, "Discord login is not configured")


@router.get(
    "/auth/discord/login", status_code=307, response_class=RedirectResponse,
    responses={307: {"description": "Перенаправление в Discord"}, **OAUTH_DISABLED},
)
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
    response = RedirectResponse(f"https://discord.com/oauth2/authorize?{query}", headers=NO_STORE)
    response.set_cookie("id_state", state, max_age=300, httponly=True, samesite="lax",
                        secure=config.DISCORD_REDIRECT_URI.startswith("https://"))
    return response


def discord_identity(code: str) -> tuple[schemas.CurrentUser, list[str]]:
    with httpx.Client(timeout=5.0) as client:
        token = client.post("https://discord.com/api/oauth2/token", data={
            "client_id": config.DISCORD_CLIENT_ID,
            "client_secret": config.DISCORD_CLIENT_SECRET,
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": config.DISCORD_REDIRECT_URI,
        })
        token.raise_for_status()
        access_token = token.json()["access_token"]
        if not isinstance(access_token, str) or not access_token:
            raise ValueError("Missing Discord access token")
        headers = {"Authorization": "Bearer " + access_token}
        user = client.get(f"{DISCORD_API}/users/@me", headers=headers)
        user.raise_for_status()
        guilds = client.get(f"{DISCORD_API}/users/@me/guilds", headers=headers, params={"limit": 200})
        guilds.raise_for_status()
        memberships = TypeAdapter(list[schemas.DiscordGuild]).validate_json(guilds.content)
        ids = [g.id for g in memberships if g.permissions & 0x20]
        return schemas.CurrentUser.model_validate_json(user.content), ids


@router.get(
    "/auth/discord/callback", status_code=303, response_class=RedirectResponse,
    responses={
        303: {"description": "Сессия создана, переход в дашборд"},
        400: {"model": schemas.ErrorResponse, "description": "Отмена входа или неверный state"},
        502: {"model": schemas.ErrorResponse, "description": "Ошибка ответа Discord"},
        **OAUTH_DISABLED,
    },
)
def callback(
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    iss: str | None = None,
    id_state: str | None = Cookie(None),
    id_session: str | None = Cookie(None),
    db: Session = Depends(get_db),
):
    ensure_configured()
    if not state or not id_state or not secrets.compare_digest(id_state.encode(), state.encode()):
        raise HTTPException(400, "Invalid OAuth state", headers=NO_STORE)
    if iss is not None and iss != "https://discord.com":
        raise HTTPException(400, "Invalid OAuth issuer", headers=NO_STORE)

    def failure(status: int, detail: str):
        response = JSONResponse({"detail": detail}, status_code=status, headers=NO_STORE)
        response.delete_cookie("id_state")
        return response

    if error:
        return failure(400, "Discord login cancelled" if error == "access_denied" else "Discord login failed")
    if not code:
        return failure(400, "Missing OAuth code")
    try:
        user, ids = discord_identity(code)
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        return failure(502, "Discord login failed")
    crud.delete_expired_sessions(db)
    session = crud.create_session(db, user.id, user.username, user.avatar, ids)
    if id_session:
        crud.delete_session(db, id_session)
    response = RedirectResponse(config.DASHBOARD_URL, status_code=303, headers=NO_STORE)
    response.delete_cookie("id_state")
    response.set_cookie("id_session", session.token, max_age=SESSION_SECONDS, httponly=True,
                        secure=config.DISCORD_REDIRECT_URI.startswith("https://"), samesite="lax")
    return response


@router.get("/me", response_model=schemas.CurrentUser, responses=LOGIN_ERROR)
def me(response: Response, session: UserSession | None = Depends(dashboard_session)):
    if session is None:
        raise HTTPException(401, "Login required")
    response.headers["Cache-Control"] = "no-store"
    return {"id": session.user_id, "username": session.username, "avatar": session.avatar}


@router.post("/auth/logout", response_model=schemas.Ok, responses=LOGIN_ERROR)
def logout(response: Response, session: UserSession | None = Depends(dashboard_session),
           db: Session = Depends(get_db)):
    if session:
        crud.delete_session(db, session.token)
    response.delete_cookie("id_session")
    return {"ok": True}
