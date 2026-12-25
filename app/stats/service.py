from app.stats.repository import get_year_workouts, get_year_sets

def get_year_stats(user_id, year):
    workouts = get_year_workouts(user_id, year)
    sets = get_year_sets(user_id, year)

    total_cardio_km = round(sets["cardio_meters"] / 1000, 2)

    return {
        "year": year,
        "workouts": workouts["workouts"],
        "training_seconds": workouts["total_seconds"],
        "volume_kg": sets["volume_kg"],
        "cardio_seconds": sets["cardio_seconds"],
        "cardio_km": total_cardio_km
    }