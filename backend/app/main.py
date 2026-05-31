"""FastAPI application entry point."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.storage.database import init_db
from app.tools.registry import init_all_tools
from app.api.chat import router as chat_router
from app.api.chats import router as chats_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    # Startup
    print("[*] Initializing SARA...")
    await init_db()
    print("[+] Database initialized")
    init_all_tools()
    print("[+] Tools registered")
    print(f"[+] Using model: {settings.openai_model}")
    print(f"[+] Default location: {settings.default_location_city}, {settings.default_location_country}")
    print("[+] SARA ready!")
    yield
    # Shutdown
    print("[-] SARA shutting down...")


app = FastAPI(
    title="SARA",
    description="SARA — Situational Assessment & Response Agent for Beirut, Lebanon",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers
app.include_router(chat_router)
app.include_router(chats_router)


@app.get("/")
async def root():
    return {
        "name": "SARA",
        "version": "1.0.0",
        "status": "running",
        "description": "Disaster support conversational assistant",
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}
