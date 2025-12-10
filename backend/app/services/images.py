import base64
import urllib.parse
import requests
from ..models import ImageResponse

def pollinations_image(prompt: str) -> ImageResponse | None:
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt, safe="")
    r = requests.get(url, timeout=120)
    if r.status_code != 200:
        return None
    b64 = base64.b64encode(r.content).decode("utf-8")
    return ImageResponse(image_base64=b64)

def fallback_image(prompt: str) -> ImageResponse:
    url = "https://picsum.photos/seed/" + urllib.parse.quote(prompt, safe="") + "/1280/720"
    r = requests.get(url, timeout=60)
    b64 = base64.b64encode(r.content).decode("utf-8")
    return ImageResponse(image_base64=b64)

def generate_image(prompt: str) -> ImageResponse:
    img = pollinations_image(prompt)
    if img:
        return img
    return fallback_image(prompt)
