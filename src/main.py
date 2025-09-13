from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import os
from dotenv import load_dotenv

from src.api.webhooks import webhook_router
from src.api.dashboard import dashboard_router
from src.core.config import settings
from src.core.database import init_db

load_dotenv()

app = FastAPI(
    title="Autonomous Build-to-Fix Agent",
    description="AI-powered agent that automatically fixes build failures and creates pull requests",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(webhook_router, prefix="/api/webhooks", tags=["webhooks"])
app.include_router(dashboard_router, prefix="/api/dashboard", tags=["dashboard"])

@app.on_event("startup")
async def startup_event():
    await init_db()

@app.get("/")
async def root():
    return {"message": "Autonomous Build-to-Fix Agent API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "build-fix-agent"}

if __name__ == "__main__":
    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=int(os.getenv("WEBHOOK_PORT", 8000)),
        reload=True
    )
