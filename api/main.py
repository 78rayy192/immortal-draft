from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.db_init import init_db
from api.routers_db import router as db_router


app = FastAPI(title="Immortal Draft API")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


init_db()


@app.get("/api/health")
def health():
    return {"ok": True}


app.include_router(db_router)