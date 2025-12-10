from fastapi import APIRouter
from ..models import ImageRequest, ImageResponse
from ..services.images import generate_image

router = APIRouter(prefix="/images", tags=["images"])

@router.post("/generate", response_model=ImageResponse)
def generate(req: ImageRequest):
    return generate_image(req.prompt)
