# Backward-compatible import for code that used the old module name.
from api.routes import router
from api.routers_db import router as internal_router

__all__ = ["router", "internal_router"]
