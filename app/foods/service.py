from app.foods import repository as food_repo
from app.foods.schemas import NewFood

def _with_portions(foods):
    portions = food_repo.get_portions([f["id"] for f in foods]) if foods else []
    by_food = {}
    for p in portions:
        by_food.setdefault(p["food_id"], []).append(p)
    return [{**f, "portions": by_food.get(f["id"], [])} for f in foods]

def search_foods(q):
    return _with_portions(food_repo.search_foods(q))

def search_foods_barcode(barcode):
    food = food_repo.search_foods_barcode(barcode)
    if food is None:
        return None
    return _with_portions([food])[0]

def new_food(food: NewFood):
    return food_repo.create_food(
        food.name,
        food.calories,
        food.protein_g,
        food.carbs_g,
        food.fat_g,
        food.sat_fat_g,
        food.mono_fat_g,
        food.poly_fat_g,
        food.trans_fat_g,
        food.fiber_g,
        food.sugar_g,
        food.sodium_mg,
        food.potassium_mg,
        food.calcium_mg,
        food.iron_mg,
        food.cholesterol_mg,
    )
