import secrets

from fastapi import Depends, Header, HTTPException, status

from api.config import INTERNAL_API_KEY


async def require_internal_api_key(
    x_internal_key: str | None = Header(default=None, alias="X-Internal-Key"),
) -> None:
    if not INTERNAL_API_KEY or not x_internal_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Internal-Key",
        )
    if not secrets.compare_digest(x_internal_key, INTERNAL_API_KEY):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Internal-Key",
        )


# Reuse this dependency on every endpoint added under /api/internal/.
internal_auth = [Depends(require_internal_api_key)]
