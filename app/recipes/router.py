from fastapi import APIRouter, Depends, HTTPException
from app.recipes import service as recipe_service
from app.recipes.schemas import NewRecipe
from app.users.dependencies import get_current_user

router = APIRouter(prefix="/recipes", tags=["recipes"])

@router.get("")
def list_recipes(user=Depends(get_current_user)):
    return recipe_service.get_recipes(user["id"])

@router.get("/{id}")
def get_recipe(id: int, user=Depends(get_current_user)):
    check_recipe = recipe_service.get_recipe(user["id"], id)
    if not check_recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return check_recipe

@router.post("")
def new_recipe(recipe: NewRecipe, user=Depends(get_current_user)):
    return recipe_service.new_recipe(recipe, user["id"])

@router.delete("/{id}")
def delete_recipe(id: int, user=Depends(get_current_user)):
    check_recipe = recipe_service.delete_recipe(user["id"], id)
    if not check_recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return {"deleted": check_recipe}
