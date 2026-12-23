from fastapi import APIRouter, Depends, HTTPException, Query
from app.workouts import service as workout_service
from app.users.dependencies import get_current_user
from app.workouts.schemas import CardioIn, NewWorkout, WorkoutOut, WorkoutSetOut, LastPerformanceOut

router = APIRouter(prefix="/workouts", tags=["workout"])

@router.get("", response_model=list[WorkoutOut])
def get_workouts(user=Depends(get_current_user)):
    return workout_service.get_workouts(user["id"])


# must stay above /{id} — FastAPI matches routes top to bottom
@router.get("/last-performance", response_model=dict[int, LastPerformanceOut])
def get_last_performance(exercise_ids: list[int] = Query(...), user=Depends(get_current_user)):
    return workout_service.get_last_performance(user["id"], exercise_ids)


@router.get("/{id}")
def get_workout(id: int, user=Depends(get_current_user)):
    workout = workout_service.get_workout(id, user["id"])
    if workout is None:
        raise HTTPException(status_code=404, detail="Workout not found")
    return workout

@router.post("")
def new_workout(workout: NewWorkout, user=Depends(get_current_user)):
    workout_id = workout_service.new_workout(user["id"], workout)
    return {"id": workout_id}

@router.post("/cardio")
def new_cardio(cardio: CardioIn, user=Depends(get_current_user)):
    cardio_id = workout_service.new_cardio(user["id"], cardio)
    return {"id": cardio_id}

@router.delete("/{id}")
def delete_workout(id: int, user=Depends(get_current_user)):
    workout = workout_service.delete_workout(user["id"], id)
    if not workout:
        raise HTTPException(status_code=404, detail="Workout not found")
    return {"deleted": workout}
