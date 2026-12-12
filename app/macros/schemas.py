from pydantic import BaseModel, Field, model_validator
import datetime

def check_macros(calories, protein, carbs, fat):
    protein = float(protein or 0)
    carbs = float(carbs or 0)
    fat = float(fat or 0)
    if calories is None:
        return True
    macro_kcal = (protein * 4) + (carbs * 4) + (fat * 9)
    allowed_difference = max(40, macro_kcal * 0.3) 
    if calories < (macro_kcal - allowed_difference):
        raise ValueError(f"Calories ({calories}) cannot be less than calculated macros ({macro_kcal})")
    return True

class NewMeal(BaseModel):
    name: str
    position: int
    target_calories: int

class UpdateMeal(BaseModel):
    name: str | None = None
    position: int | None = None
    target_calories: int | None = None

class MealOut(BaseModel):
    id: int
    name: str
    position: int
    target_calories: int | None



class NewFoodEntry(BaseModel):
    meal_id: int
    food_name: str
    calories: int | None = Field(default=None, ge=0)
    protein: float | None = Field(default=None, ge=0)
    carbs: float | None = Field(default=None, ge=0)
    fat: float | None = Field(default=None, ge=0)
    date: datetime.date | None = None
    food_id: int | None = None
    amount_g: float | None = None

    @model_validator(mode="after")
    def validate_macros(self):
        check_macros(self.calories, self.protein, self.carbs, self.fat)
        return self

class UpdateFoodEntry(BaseModel):
    meal_id: int | None = None
    food_name: str | None = None
    calories: int | None = Field(default=None, ge=0)
    protein: float | None = Field(default=None, ge=0)
    carbs: float | None = Field(default=None, ge=0)
    fat: float | None = Field(default=None, ge=0)
    amount_g: float | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def validate_macros(self):
        check_macros(self.calories, self.protein, self.carbs, self.fat)
        return self


class FoodEntryOut(BaseModel):
    id: int
    date: datetime.date
    meal_id: int
    food_name: str
    calories: int | None
    protein: float | None
    carbs: float | None
    fat: float | None
    food_id: int | None
    amount_g: float | None