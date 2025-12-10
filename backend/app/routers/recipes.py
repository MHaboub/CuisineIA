from fastapi import APIRouter
from typing import List
from ..models import RecipeRequest, Recipe
from ..services.recipes import generate_recipes

router = APIRouter(prefix="/recipes", tags=["recipes"])

@router.post("/generate", response_model=List[Recipe])
def generate(req: RecipeRequest):
    return generate_recipes(req.ingredients, req.preferences)
