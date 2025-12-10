from cgi import print_exception
import json
import os
from typing import List, Any
from fastapi.openapi.models import APIKey
import requests
from openai import OpenAI
from .. import config
from ..models import Preferences, Recipe, Step

def _as_str_list(v: Any) -> List[str] | None:
    if v is None:
        return None
    if isinstance(v, list):
        return [str(x) for x in v]
    return [str(v)]

def _as_opt_int(v: Any) -> int | None:
    if v is None:
        return None
    try:
        return int(v)
    except Exception:
        return None

def _apply_concept_constraints(recipes: List[Recipe], ingredients: List[str]) -> List[Recipe]:
    ing_lower = [i.strip().lower() for i in ingredients if i and i.strip()]
    out: List[Recipe] = []
    for r in recipes:
        # Ensure all principal ingredients appear in the ingredients list
        base_ings = [str(x) for x in (r.ingredients or [])]
        low_set = ",".join(base_ings).lower()
        for ing in ing_lower:
            if ing and ing not in low_set:
                base_ings.insert(0, f"{ing} (primary)")
        r.ingredients = base_ings
        # Ensure title mentions at least one principal ingredient
        title = r.title or "Recipe"
        if ing_lower and not any(ing in title.lower() for ing in ing_lower):
            r.title = f"{ing_lower[0].capitalize()} {title}"
        steps = r.steps or []
        clean: List[Step] = []
        for s in steps:
            txt = s.text or ""
            clean.append(Step(
                text=txt,
                duration_sec=s.duration_sec,
                temperature_c=s.temperature_c,
                tools=s.tools,
                notes=s.notes,
                action=s.action,
                target_texture=s.target_texture,
                safety=s.safety,
                tip=s.tip,
                wait_time_sec=s.wait_time_sec,
            ))
        r.steps = clean
        out.append(r)
    return out

def _extract_json_str(raw: str) -> str | None:
    try:
        json.loads(raw)
        return raw
    except Exception:
        pass
    try:
        import re
        m = re.search(r"```json\s*([\s\S]*?)```", raw, re.IGNORECASE)
        if m:
            cand = m.group(1).strip()
            try:
                json.loads(cand)
                return cand
            except Exception:
                pass
        m2 = re.search(r"```\s*([\s\S]*?)```", raw)
        if m2:
            cand2 = m2.group(1).strip()
            try:
                json.loads(cand2)
                return cand2
            except Exception:
                pass
    except Exception:
        pass
    i = raw.find("{")
    if i != -1:
        s = raw[i:]
        depth = 0
        in_str = False
        esc = False
        end_idx = None
        for idx, ch in enumerate(s):
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == '{':
                    depth += 1
                elif ch == '}':
                    depth -= 1
                    if depth == 0:
                        end_idx = idx
                        break
        if end_idx is not None:
            cand3 = s[: end_idx + 1]
            try:
                json.loads(cand3)
                return cand3
            except Exception:
                pass
        j = raw.rfind('}')
        if j != -1 and j > i:
            sub = raw[i:j+1]
            try:
                json.loads(sub)
                return sub
            except Exception:
                pass
    return None

def _emergency_recipes(ingredients: List[str], preferences: Preferences | None) -> List[Recipe]:
    veg_prefix = "Vegan " if preferences and preferences.vegan else ("Vegetarian " if preferences and preferences.vegetarian else "")
    main = ", ".join(ingredients)
    primary = ingredients[0] if ingredients else "Ingredient"
    second = ingredients[1] if len(ingredients) > 1 else "herbs"
    equip = ["knife", "cutting board", "skillet", "spatula", "pot"]

    title1 = veg_prefix + f"{primary.capitalize()} Focus Medley"
    title2 = veg_prefix + f"{primary.capitalize()} & {second.capitalize()} Quick Sauté"

    ing1 = [*(ingredients or []), "2 tbsp olive oil", "salt", "pepper"]
    ing2 = [primary, second, "2 tbsp olive oil", "salt", "pepper"]

    steps1 = [
        Step(text=f"Gather and wash {main}.", duration_sec=180, tools=["sink"], action="wash"),
        Step(text=f"Set up workstation: knife, board, skillet, pot.", duration_sec=60, tools=["knife", "board", "skillet", "pot"], action="setup"),
        Step(text=f"Core and dice {primary} uniformly.", duration_sec=240, tools=["knife", "board"], action="dice", target_texture="even cubes"),
        Step(text=f"Chop remaining {main} as needed.", duration_sec=180, tools=["knife", "board"], action="chop"),
        Step(text="Bring water to a simmer (optional pasta/grains).", duration_sec=300, temperature_c=95, tools=["pot"], action="simmer"),
        Step(text=f"Warm oil in skillet until 180°C.", duration_sec=120, temperature_c=180, tools=["skillet"], action="preheat"),
        Step(text=f"Sauté {primary} until fragrant.", duration_sec=300, temperature_c=95, tools=["skillet"], action="sauté", target_texture="softened"),
        Step(text=f"Add remaining {main}; toss to coat.", duration_sec=180, tools=["spatula"], action="toss"),
        Step(text="Adjust with splash of water.", duration_sec=60, tools=["spatula"], action="deglaze"),
        Step(text="Season with salt and pepper.", duration_sec=30, tools=["spatula"], action="season"),
        Step(text="Taste and balance acidity/fat.", duration_sec=60, tools=["spoon"], action="taste", tip="Add lemon or oil as needed"),
        Step(text="Rest briefly off heat.", duration_sec=60, tools=["skillet"], action="rest", wait_time_sec=60),
        Step(text=f"Plate {title1} with height and garnish; finish with a drizzle of oil over {title1}.", duration_sec=150, tools=["tongs"], action="plate"),
    ]
    steps2 = [
        Step(text=f"Set up knife and board.", duration_sec=60, tools=["knife", "board"], action="setup"),
        Step(text=f"Slice {primary} thinly.", duration_sec=240, tools=["knife", "board"], action="slice", target_texture="even slices"),
        Step(text=f"Chop {second}.", duration_sec=180, tools=["knife", "board"], action="chop"),
        Step(text="Warm oil in skillet until 180°C.", duration_sec=120, temperature_c=180, tools=["skillet"], action="preheat"),
        Step(text=f"Add {primary}; sauté gently.", duration_sec=240, temperature_c=90, tools=["skillet"], action="sauté", tip="Avoid browning"),
        Step(text=f"Fold in {second}.", duration_sec=120, tools=["spatula"], action="fold"),
        Step(text="Season lightly.", duration_sec=30, tools=["spatula"], action="season"),
        Step(text="Taste and adjust.", duration_sec=30, tools=["spoon"], action="taste"),
        Step(text=f"Finish with a drizzle of oil over {title2}.", duration_sec=45, tools=["spatula"], action="finish"),
        Step(text=f"Plate {title2} immediately.", duration_sec=90, tools=["tongs"], action="plate"),
    ]

    third = ingredients[2] if len(ingredients) > 2 else second
    title3 = veg_prefix + f"{primary.capitalize()} {third.capitalize()} Warm Salad"
    ing3 = [primary, third, "1 tbsp olive oil", "salt", "pepper", "1 tsp lemon juice"]
    steps3 = [
        Step(text=f"Rinse {primary} and {third}.", duration_sec=120, tools=["sink"], action="wash"),
        Step(text=f"Slice {primary} into wedges.", duration_sec=180, tools=["knife", "board"], action="slice"),
        Step(text=f"Chop {third}.", duration_sec=180, tools=["knife", "board"], action="chop"),
        Step(text="Warm oil in skillet until 160°C.", duration_sec=90, temperature_c=160, tools=["skillet"], action="preheat"),
        Step(text=f"Sauté {primary} lightly.", duration_sec=240, temperature_c=85, tools=["skillet"], action="sauté", target_texture="tender"),
        Step(text=f"Add {third}; toss.", duration_sec=120, tools=["spatula"], action="toss"),
        Step(text="Season with salt and pepper.", duration_sec=30, tools=["spatula"], action="season"),
        Step(text="Add lemon juice; balance acidity.", duration_sec=30, tools=["spoon"], action="finish", tip="Taste for brightness"),
        Step(text="Rest briefly.", duration_sec=60, tools=["skillet"], action="rest", wait_time_sec=60),
        Step(text=f"Plate {title3} warm with garnish; finish with a drizzle of oil over {title3}.", duration_sec=120, tools=["tongs"], action="plate"),
    ]
    r1 = Recipe(
        title=title1,
        ingredients=ing1,
        steps=steps1,
        servings=2,
        difficulty="easy",
        prep_time_min=8,
        cook_time_min=10,
        total_time_min=18,
        equipment=equip,
        nutrition={"calories": 320.0, "protein": 8.0, "carbs": 30.0, "fat": 18.0},
        summary=f"A quick sauté showcasing {primary} with supportive flavors.",
        chef_tips=["Season gradually and taste often.", "Keep heat moderate to avoid tough texture."],
        substitutions=["Use avocado oil instead of olive oil.", "Add chili flakes for heat."],
        allergens=["None typical unless cross-contamination."],
        plating="Serve warm over toasted bread or alongside grains.",
        wine_pairing="Light Pinot Grigio or a crisp rosé.",
        cuisine="Modern European",
    )
    r2 = Recipe(
        title=title2,
        ingredients=ing2,
        steps=steps2,
        servings=2,
        difficulty="easy",
        prep_time_min=6,
        cook_time_min=9,
        total_time_min=15,
        equipment=equip,
        nutrition={"calories": 280.0, "protein": 7.0, "carbs": 20.0, "fat": 16.0},
        summary=f"Fast skillet bringing {primary} and {second} together.",
        chef_tips=["Slice evenly for consistent cooking.", "Finish off heat with herbs."],
        substitutions=["Lemon zest instead of juice.", "Add capers for briny notes."],
        allergens=["None typical unless cross-contamination."],
        plating="Pile into a shallow bowl, drizzle with oil.",
        wine_pairing="Sauvignon Blanc or Vermentino.",
        cuisine="Mediterranean",
    )
    r3 = Recipe(
        title=title3,
        ingredients=ing3,
        steps=steps3,
        servings=2,
        difficulty="easy",
        prep_time_min=6,
        cook_time_min=8,
        total_time_min=14,
        equipment=equip,
        nutrition={"calories": 300.0, "protein": 7.5, "carbs": 22.0, "fat": 17.0},
        summary=f"Warm salad that lets {primary} and {third} shine.",
        chef_tips=["Dress while warm for better absorption.", "Balance acidity with fat."],
        substitutions=["Swap lemon for sherry vinegar.", "Add toasted nuts for crunch."],
        allergens=["Tree nuts if added."],
        plating="Arrange with height, finish with micro herbs.",
        wine_pairing="Albariño or Grüner Veltliner.",
        cuisine="Modern",
    )
    return [r1, r2, r3]
def _groq_recipes(ingredients: List[str], preferences: Preferences | None) -> List[Recipe] | None:
    if not config.GROQ_API_KEY:
        print("GROQ_API_KEY not found")
        return None
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {config.GROQ_API_KEY}", "Content-Type": "application/json"}
    pref_text = []
    if preferences:
        if preferences.vegan:
            pref_text.append("vegan")
        if preferences.vegetarian:
            pref_text.append("vegetarian")
        if preferences.low_carb:
            pref_text.append("low-carb")
    prompt = (
        "You are a professional chef and cooking instructor. PRINCIPAL INGREDIENTS: "
        + ", ".join(ingredients)
        + ". Preferences: "
        + (", ".join(pref_text) if pref_text else "none")
        + ". Generate EXACTLY 3 recipes and RETURN ONLY JSON with key 'recipes'. Constraints: "
        + "(1) Each recipe must prominently use ALL provided ingredients; list them first in the ingredients and mark as (primary), "
        + "(2) Add at most 3 pantry items and at most 2 optional extras, "
        + "(3) Include quantities in ingredients strings, "
        + "(4) Steps (10–12 per recipe) numbered as 'STEP N:' and use {text, duration_sec, temperature_c?, tools?, notes?, action?, target_texture?, safety?, tip?, wait_time_sec?}. Each step 120-250 characters with precise timing, technique, sensory cues, tips, and why it matters. Provide temperatures in both °C and °F in step text where heating applies, and numeric temperature_c field, and be precise and a lot detailed in the text"
        + "(5) Include servings, difficulty (easy|medium|hard), prep_time_min, cook_time_min, total_time_min, equipment[], nutrition{calories, protein, carbs, fat}, "
        + "(6) Also include summary (1-2 sentences), chef_tips[], substitutions[], allergens[], plating, wine_pairing, cuisine. "
        + "Use the recipe TITLE explicitly in plating/finishing steps (e.g., 'Plate <title> ...', 'Finish with a drizzle of oil over <title>'). Provide explicit numeric temperatures in °C for heating/frying steps."
    )
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [
            {"role": "system", "content": "You are a professional chef and cooking instructor. Return ONLY JSON following the requested schema; no prose outside JSON."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.7,
        "top_p": 0.9,
        "max_tokens": 4000,
    }
    r = requests.post(url, headers=headers, json=payload)
    print("response 1 ", r)
    print(r.status_code)
    print(r.json)
    if r.status_code != 200:
        return None
    try:
        content = r.json().get("choices", [{}])[0].get("message", {}).get("content", "")
   
        js = _extract_json_str(content) or "{}"
       
        data = json.loads(js)
        print("data = ",data)
        recipes = []
        i=0
        for it in data.get("recipes", []):
            print("ite= ",i ,it)
            i+=1
            raw_steps = it.get("steps", [])
            steps = [
                Step(
                    text=str(s.get("text", "")),
                    duration_sec=_as_opt_int(s.get("duration_sec")),
                    temperature_c=_as_opt_int(s.get("temperature_c")),
                    tools=_as_str_list(s.get("tools")),
                    notes=(None if s.get("notes") is None else str(s.get("notes"))),
                    action=(None if s.get("action") is None else str(s.get("action"))),
                    target_texture=(None if s.get("target_texture") is None else str(s.get("target_texture"))),
                    safety=(None if s.get("safety") is None else str(s.get("safety"))),
                    tip=(None if s.get("tip") is None else str(s.get("tip"))),
                    wait_time_sec=_as_opt_int(s.get("wait_time_sec")),
                )
                for s in raw_steps
            ]
            print("s = ",steps)
            recipes.append(
                Recipe(
                    title=it.get("title", "Recipe"),
                    ingredients=it.get("ingredients", []),
                    steps=steps,
                    total_time_min=it.get("total_time_min"),
                    servings=it.get("servings"),
                    difficulty=it.get("difficulty"),
                    prep_time_min=it.get("prep_time_min"),
                    cook_time_min=it.get("cook_time_min"),
                    equipment=_as_str_list(it.get("equipment")),
                    nutrition=it.get("nutrition"),
                    summary=(None if it.get("summary") is None else str(it.get("summary"))),
                    chef_tips=_as_str_list(it.get("chef_tips")),
                    substitutions=_as_str_list(it.get("substitutions")),
                    allergens=_as_str_list(it.get("allergens")),
                    plating=(None if it.get("plating") is None else str(it.get("plating"))),
                    wine_pairing=(None if it.get("wine_pairing") is None else str(it.get("wine_pairing"))),
                    cuisine=(None if it.get("cuisine") is None else str(it.get("cuisine"))),
                )
            )
            print("recipes = ",recipes)
        if recipes:
            return _apply_concept_constraints(recipes, ingredients)
    except Exception:
        print("error in groq_recipes")
        print_exception
        return None
    return None

def _hf_recipes(ingredients: List[str], preferences: Preferences | None) -> List[Recipe] | None:
    if not config.HF_TOKEN:
        return None
    client = OpenAI(base_url="https://router.huggingface.co/v1", api_key=config.HF_TOKEN)
    pref_text = []
    if preferences:
        if preferences.vegan:
            pref_text.append("vegan")
        if preferences.vegetarian:
            pref_text.append("vegetarian")
        if preferences.low_carb:
            pref_text.append("low-carb")
    prompt = (
        "Return ONLY JSON with 'recipes' containing EXACTLY 3 items. PRINCIPAL INGREDIENTS: "
        + ", ".join(ingredients)
        + "; preferences: "
        + (", ".join(pref_text) if pref_text else "none")
        + ". Structure: {\"recipes\":[{\"title\":str,\"ingredients\":[str],\"steps\":[{\"text\":str,\"duration_sec\":int,\"temperature_c\"?:int,\"tools\"?:[str],\"notes\"?:str,\"action\"?:str,\"target_texture\"?:str,\"safety\"?:str,\"tip\"?:str,\"wait_time_sec\"?:int}],\"servings\":int,\"difficulty\":str,\"prep_time_min\":int,\"cook_time_min\":int,\"total_time_min\":int,\"equipment\":[str],\"nutrition\":{\"calories\":float,\"protein\":float,\"carbs\":float,\"fat\":float},\"summary\":str,\"chef_tips\":[str],\"substitutions\":[str],\"allergens\":[str],\"plating\":str,\"wine_pairing\":str,\"cuisine\":str}]}"
        + " Each recipe MUST prominently use all provided ingredients; list them first and mark as (primary). Add at most 3 pantry items and 2 optional extras."
        + " Provide 10–12 granular steps per recipe, each step 120–220 characters, numbered 'STEP N:' with precise technique, timing, sensory cues, tips, and why it matters. Use the recipe TITLE explicitly in plating/finishing steps; provide explicit numeric temperatures in °C for heating/frying steps and include °F equivalents in the step text."
    )
    try:
        completion = client.chat.completions.create(
            model="deepseek-ai/DeepSeek-V3.2:novita",
            messages=[
                {"role": "system", "content": "You are a professional chef and cooking instructor. Return ONLY JSON following the requested schema; no prose outside JSON."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
            top_p=0.9,
            max_tokens=4000,
        )
        content = completion.choices[0].message.content or ""
        js = _extract_json_str(content) or "{}"
        data = json.loads(js)
        recipes: List[Recipe] = []
        for it in data.get("recipes", []):
            steps = [
                Step(
                    text=str(s.get("text", "")),
                    duration_sec=_as_opt_int(s.get("duration_sec")),
                    temperature_c=_as_opt_int(s.get("temperature_c")),
                    tools=_as_str_list(s.get("tools")),
                    notes=(None if s.get("notes") is None else str(s.get("notes"))),
                    action=(None if s.get("action") is None else str(s.get("action"))),
                    target_texture=(None if s.get("target_texture") is None else str(s.get("target_texture"))),
                    safety=(None if s.get("safety") is None else str(s.get("safety"))),
                    tip=(None if s.get("tip") is None else str(s.get("tip"))),
                    wait_time_sec=_as_opt_int(s.get("wait_time_sec")),
                )
                for s in it.get("steps", [])
            ]
            recipes.append(
                Recipe(
                    title=it.get("title", "Recipe"),
                    ingredients=it.get("ingredients", []),
                    steps=steps,
                    total_time_min=it.get("total_time_min"),
                    servings=it.get("servings"),
                    difficulty=it.get("difficulty"),
                    prep_time_min=it.get("prep_time_min"),
                    cook_time_min=it.get("cook_time_min"),
                    equipment=_as_str_list(it.get("equipment")),
                    nutrition=it.get("nutrition"),
                    summary=(None if it.get("summary") is None else str(it.get("summary"))),
                    chef_tips=_as_str_list(it.get("chef_tips")),
                    substitutions=_as_str_list(it.get("substitutions")),
                    allergens=_as_str_list(it.get("allergens")),
                    plating=(None if it.get("plating") is None else str(it.get("plating"))),
                    wine_pairing=(None if it.get("wine_pairing") is None else str(it.get("wine_pairing"))),
                    cuisine=(None if it.get("cuisine") is None else str(it.get("cuisine"))),
                )
            )
        if recipes:
            return _apply_concept_constraints(recipes, ingredients)
    except Exception:
        return None
    return None

def generate_recipes(ingredients: List[str], preferences: Preferences | None) -> List[Recipe]:
    out = _groq_recipes(ingredients, preferences)
    print("out = ", out)
    if out:
        if len(out) > 3:
            out = out[:3]
        if len(out) < 3:
            extra = _emergency_recipes(ingredients, preferences)
            for r in extra:
                if len(out) == 3:
                    break
                out.append(r)
        return out
    out = _hf_recipes(ingredients, preferences)
    if out:
        if len(out) > 3:
            out = out[:3]
        if len(out) < 3:
            print("emergency recipes is here ..../n")
            extra = _emergency_recipes(ingredients, preferences)
            for r in extra:
                if len(out) == 3:
                    break
                out.append(r)
        return out
    print("emergency recipes is here 1 ..../n")
    return _emergency_recipes(ingredients, preferences)
