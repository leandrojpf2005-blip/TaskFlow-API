from fastapi import HTTPException
from app.workouts import repository as workout_repo
from app.workouts.schemas import NewWorkout, CardioIn
from app.routines.repository import get_routine_id
from app.exercises.repository import get_exercise_id

def new_workout(user_id, workout: NewWorkout):
    if workout.routine_id is not None:
        routine_check = get_routine_id(workout.routine_id, user_id)
        if routine_check is None:
            raise HTTPException(status_code=404, detail="Routine not found")

    return workout_repo.new_workout(
        user_id,
        workout.routine_id,
        workout.duration,
        workout.date,
        workout.sets
    )

def new_cardio(user_id, cardio: CardioIn):
    exercise_check = get_exercise_id(cardio.exercise_id)
    if exercise_check is None:
        raise HTTPException(status_code=404, detail="Exercise not found")
    if exercise_check["type"] != "cardio":
        raise HTTPException(status_code=422, detail="Invalid exercise type")

    return workout_repo.new_cardio(
        user_id,
        cardio.exercise_id,
        cardio.duration_seconds,
        cardio.distance_meters,
        cardio.date
    )

def get_workouts(user_id):
    return workout_repo.get_workouts(user_id)

def get_workout(id, user_id):
    workout = workout_repo.get_workout(id, user_id)
    if workout is None:
        return None
    sets = workout_repo.get_workout_sets(id, user_id)
    volume = workout_repo.get_workout_volume(id)
    return {**workout, "sets": sets, "volume": volume}

def delete_workout(user_id, id):
    return workout_repo.delete_workout(user_id, id)

def get_last_performance(user_id, exercise_ids):
    rows = workout_repo.get_last_performance(user_id, exercise_ids)
    result = {}
    for i in rows:
        entry = result.setdefault(i["exercise_id"],{
            "exercise_id": i["exercise_id"],
            "date": i["date"],
            "sets": []
        })
        entry["sets"].append({
            "set_number": i["set_number"],
            "reps": i["reps"],
            "weight": i["weight"]
        })
    return result