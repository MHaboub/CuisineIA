from fastapi import APIRouter
import os
from .. import config
from ..models import VideoRequest, VideoResponse
from ..services.video import render_video, render_storyboard_video

router = APIRouter(prefix="/videos", tags=["videos"])

@router.post("/generate", response_model=VideoResponse)
def generate(req: VideoRequest):
    if (req.mode or "single").lower() == "storyboard":
        path = render_storyboard_video(req.recipe)
    else:
        path = render_video(req.recipe)
    try:
        base = os.path.basename(path)
        # File resides under data/videos/<file>; expose via /static/videos/<file>
        url = f"http://127.0.0.1:8000/static/videos/{base}"
        return VideoResponse(video_path=url)
    except Exception:
        return VideoResponse(video_path=path)
