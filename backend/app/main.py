from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from .routers import recipes, images, videos
from . import config

app = FastAPI(title="CuisinierIA")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(recipes.router, prefix="/api")
app.include_router(images.router, prefix="/api")
app.include_router(videos.router, prefix="/api")

# Serve generated assets under /static (e.g., data/videos, data/images)
app.mount("/static", StaticFiles(directory=config.DATA_DIR), name="static")

@app.get("/health")
def health():
    return {"status": "ok"}
