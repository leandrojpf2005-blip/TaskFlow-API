from decimal import Decimal

import pytest

from app.macros.schemas import NewFoodEntry, UpdateFoodEntry, check_macros


def test_impossible_macros_are_rejected():
    with pytest.raises(ValueError):
        NewFoodEntry(meal_id=1, food_name="Test", calories=400, protein=300)


def test_valid_entry_is_accepted():
    entry = NewFoodEntry(meal_id=1, food_name="Test", calories=180, protein=20, carbs=10, fat=5)
    assert entry.calories == 180


def test_calories_only_is_accepted():
    entry = NewFoodEntry(meal_id=1, food_name="Quick add", calories=100)
    assert entry.protein is None


def test_zero_calories_is_accepted():
    entry = NewFoodEntry(meal_id=1, food_name="Water", calories=0)
    assert entry.calories == 0


def test_negative_values_are_rejected():
    with pytest.raises(ValueError):
        NewFoodEntry(meal_id=1, food_name="Test", calories=-10)
    with pytest.raises(ValueError):
        UpdateFoodEntry(protein=-5)


def test_check_macros_handles_decimal_and_float_together():
    check_macros(400, 20.0, Decimal("54.0"), Decimal("5.0"))


def test_check_macros_rejects_mixed_types_when_impossible():
    with pytest.raises(ValueError):
        check_macros(400, 300.0, Decimal("54.0"), Decimal("5.0"))

def test_one_protein_bar_is_accepted():
    check_macros(198, 20, 17, 6.6)

def test_five_protein_bar_is_accepted():
    check_macros(990, 100, 85, 33)