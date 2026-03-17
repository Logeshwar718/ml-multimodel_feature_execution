"""
FastAPI Application Entry Point
Dynamic Multi-Model Feature Execution Engine
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router

app = FastAPI(
    title="Dynamic Feature Execution Engine",
    description=(
        "A production-style ML platform that executes features across multiple models "
        "using DAG-based dependency resolution, parallel execution, and intelligent caching."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Allow requests from the React dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1")


@app.get("/")
async def root():
    return {
        "message": "Dynamic Feature Execution Engine API",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": {
            "execute": "POST /api/v1/execute",
            "graph": "POST /api/v1/graph",
            "metrics": "GET /api/v1/metrics",
            "models": "GET /api/v1/models",
            "features": "GET /api/v1/features",
            "health": "GET /api/v1/health",
        },
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
