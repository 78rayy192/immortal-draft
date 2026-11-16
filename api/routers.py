# Backward-compatible import for code that used the old module name.
from api.routes import internal_router, router

__all__ = ["router", "internal_router"]
