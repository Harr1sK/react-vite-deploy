from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app import models
from app.routers import documents, chat, archive, auth

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="KNOWFLOW API",
    description="AI-powered company knowledge management system",
    version="1.0.0"
)

# Allow the React frontend to communicate with FastAPI
import os

FRONTEND_URL = os.getenv(
    "FRONTEND_URL",
    "http://localhost:5173"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        FRONTEND_URL,
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(archive.router)
app.include_router(auth.router)

@app.get("/")
def home():
    return {
        "message": "Welcome to KNOWFLOW API"
    }
