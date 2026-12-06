
from fastapi import FastAPI

from backend.app.api.papers import router as papers_router

app = FastAPI(
    title="ReproLab AI",
    description="AI-powered research reproduction and verification platform",
    version="0.2.0"
)


@app.get("/")
def root():
    return {
        "message": "Welcome to ReproLab AI",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "ReproLab AI",
        "version": "0.2.0"
    }


app.include_router(papers_router)
