from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.config import CORS_ORIGINS
from api.db import init_db as init_settings_db
from api.db_init import init_db as init_guilds_db
from api.routes import internal_router, router
from api.routers_db import router as db_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_guilds_db()
    init_settings_db()
    yield


app = FastAPI(title="Immortal Draft API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(db_router)
app.include_router(internal_router)
