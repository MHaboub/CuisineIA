from typing import List, Optional, Dict
from pydantic import BaseModel

class Preferences(BaseModel):
    vegetarian: Optional[bool] = None
    low_carb: Optional[bool] = None
    vegan: Optional[bool] = None

class Step(BaseModel):
    text: str
    duration_sec: Optional[int] = None
    temperature_c: Optional[int] = None
    tools: Optional[List[str]] = None
    notes: Optional[str] = None
    action: Optional[str] = None
    target_texture: Optional[str] = None
    safety: Optional[str] = None
    tip: Optional[str] = None
    wait_time_sec: Optional[int] = None

class Recipe(BaseModel):
    title: str
    ingredients: List[str]
    steps: List[Step]
    total_time_min: Optional[int] = None
    servings: Optional[int] = None
    difficulty: Optional[str] = None
    prep_time_min: Optional[int] = None
    cook_time_min: Optional[int] = None
    equipment: Optional[List[str]] = None
    nutrition: Optional[Dict[str, float]] = None
    summary: Optional[str] = None
    chef_tips: Optional[List[str]] = None
    substitutions: Optional[List[str]] = None
    allergens: Optional[List[str]] = None
    plating: Optional[str] = None
    wine_pairing: Optional[str] = None
    cuisine: Optional[str] = None

class RecipeRequest(BaseModel):
    ingredients: List[str]
    preferences: Optional[Preferences] = None

class ImageRequest(BaseModel):
    prompt: str

class VideoRequest(BaseModel):
    recipe: Recipe
    voice: Optional[str] = "en"
    mode: Optional[str] = "single"

class ImageResponse(BaseModel):
    image_base64: str

class VideoResponse(BaseModel):
    video_path: str
