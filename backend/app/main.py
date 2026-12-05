
from fastapi import FastAPI

app = FastAPI(
    title="ReproLab AI",
    description="AI-powered research reproduction and verification platform",
    version="0.1.0"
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
        "version": "0.1.0"
    }
