"""
Recipe Generation Service for CuisinierIA
Generates detailed recipes using Groq AI (Llama 3.3 70B)
"""

import os
import logging
import json
from typing import List, Optional, Dict, Any
import requests

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Groq API configuration
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"


def _generate_with_groq(prompt: str, max_tokens: int = 4000) -> Optional[str]:
    """
    Generate text using Groq AI API

    Args:
        prompt: The prompt to send to the AI
        max_tokens: Maximum tokens to generate

    Returns:
        Generated text or None if failed
    """
    if not GROQ_API_KEY:
        logger.error("GROQ_API_KEY not set")
        return None

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You are a professional chef and cooking instructor. Generate extremely detailed, professional-level recipes with precise measurements, detailed techniques, and educational content. Each step should be 400-700 characters long and teach proper cooking methods."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "max_tokens": max_tokens,
        "temperature": 0.7,
        "top_p": 0.9
    }

    try:
        logger.info(f"Sending request to Groq API with model {GROQ_MODEL}")
        response = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=60)

        if response.status_code == 200:
            result = response.json()
            content = result["choices"][0]["message"]["content"]
            logger.info("Successfully generated content with Groq AI")
            return content
        else:
            logger.error(f"Groq API error: {response.status_code} - {response.text}")
            return None

    except Exception as e:
        logger.error(f"Error calling Groq API: {str(e)}")
        return None


def _create_fallback_recipes(ingredients: List[str], preferences: Optional[str] = None, num_recipes: int = 3) -> List[Dict[str, Any]]:
    """
    Create basic fallback recipes when AI generation fails

    Args:
        ingredients: List of available ingredients
        preferences: Optional dietary preferences
        num_recipes: Number of recipes to generate

    Returns:
        List of basic recipe dictionaries
    """
    logger.warning("Using fallback recipe generation")

    fallback_recipes = []

    # Simple recipe templates
    templates = [
        {
            "title": f"Simple {ingredients[0].title()} Dish",
            "description": f"A basic recipe using {', '.join(ingredients[:3])}",
            "ingredients": [f"Some {ing}" for ing in ingredients[:4]],
            "steps": [
                f"Prepare your {ingredients[0]} by washing and cutting if needed.",
                "Heat a pan over medium heat.",
                f"Add the {ingredients[0]} and cook until done.",
                "Season to taste and serve hot."
            ],
            "estimated_time": "20-30 minutes"
        }
    ]

    # Generate requested number of recipes (with variations)
    for i in range(min(num_recipes, len(templates))):
        recipe = templates[i].copy()
        if len(ingredients) > i:
            recipe["title"] = f"Simple {ingredients[i].title()} Dish"
        fallback_recipes.append(recipe)

    return fallback_recipes


def generate_recipes(ingredients: List[str], preferences: Optional[str] = None, num_recipes: int = 3) -> Dict[str, Any]:
    """
    Generate detailed recipes using Groq AI

    Args:
        ingredients: List of available ingredients
        preferences: Optional dietary preferences or restrictions
        num_recipes: Number of recipes to generate (default: 3)

    Returns:
        Dictionary with recipes list and source model info
    """
    logger.info(f"Generating {num_recipes} recipes from ingredients: {ingredients}")

    if not ingredients or len(ingredients) == 0:
        return {
            "recipes": [],
            "source_model": "error",
            "error": "No ingredients provided"
        }

    # Build the AI prompt
    ingredients_str = ", ".join(ingredients)
    preferences_str = f" with preferences: {preferences}" if preferences else ""

    prompt = f"""
Generate {num_recipes} detailed recipes using these ingredients: {ingredients_str}{preferences_str}

For each recipe, provide:
1. A creative, appetizing title
2. A 2-3 sentence description
3. Detailed ingredients list with exact measurements and preparation notes (e.g., "500g chicken breast, cut into uniform 1-inch cubes for even cooking")
4. 8-10 extremely detailed cooking steps (each step 400-700 characters long)
5. Estimated total time with breakdown

Each step should include:
- Exact temperatures in °F and °C
- Precise timing (e.g., "cook for exactly 3 minutes and 30 seconds")
- Detailed techniques (e.g., "Using a sharp 8-inch chef's knife with a rocking motion...")
- Sensory cues (what to see/hear/smell)
- Professional tips and why it matters
- Educational content about cooking techniques

Format the response as valid JSON with this structure:
{{
  "recipes": [
    {{
      "title": "Recipe Title",
      "description": "Recipe description...",
      "ingredients": [
        "500g chicken breast, cut into 1-inch cubes for even cooking",
        "2 tbsp extra virgin olive oil (preferably cold-pressed)",
        "..."
      ],
      "steps": [
        "STEP 1: Extremely detailed instruction (400-700 characters)...",
        "STEP 2: Another detailed instruction...",
        "..."
      ],
      "estimated_time": "35-40 minutes (15 min prep, 20-25 min cooking)"
    }}
  ]
}}

Ensure each step is numbered as "STEP 1:", "STEP 2:", etc.
Make the recipes professional, detailed, and educational.
"""

    # Try Groq AI generation first
    if GROQ_API_KEY:
        ai_response = _generate_with_groq(prompt)

        if ai_response:
            try:
                # Parse the JSON response
                parsed = json.loads(ai_response)
                recipes = parsed.get("recipes", [])

                if recipes and len(recipes) > 0:
                    logger.info(f"Successfully generated {len(recipes)} recipes with Groq AI")
                    return {
                        "recipes": recipes,
                        "source_model": "groq_llama_3.3_70b"
                    }
                else:
                    logger.warning("Groq AI returned empty or invalid recipes")
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse Groq AI response as JSON: {e}")
                logger.debug(f"Raw response: {ai_response}")

    # Fallback to basic recipes if AI fails
    logger.warning("AI generation failed, using fallback recipes")
    fallback_recipes = _create_fallback_recipes(ingredients, preferences, num_recipes)

    return {
        "recipes": fallback_recipes,
        "source_model": "fallback_generator",
        "note": "AI generation unavailable, using basic templates"
    }


# Test function for development
if __name__ == "__main__":
    # Test with sample ingredients
    test_ingredients = ["chicken", "garlic", "olive oil", "tomatoes"]
    test_preferences = "quick and easy"

    result = generate_recipes(test_ingredients, test_preferences, 2)

    print(f"Generated {len(result['recipes'])} recipes using {result['source_model']}")

    if result['recipes']:
        recipe = result['recipes'][0]
        print(f"\nFirst recipe: {recipe['title']}")
        print(f"Ingredients: {len(recipe['ingredients'])}")
        print(f"Steps: {len(recipe['steps'])}")
        print(f"Time: {recipe['estimated_time']}")
