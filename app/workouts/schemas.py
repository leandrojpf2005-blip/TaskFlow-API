from pydantic import BaseModel, Field
from datetime import datetime

class WorkoutSetIn(BaseModel):
    exercise_id: int
    reps: int
    weight: float
    set_number: int

class WorkoutSetOut(BaseModel):
    id: int
    exercise_id: int
    name: str | None = None      
    reps: int
    weight: float
    set_number: int


class NewWorkout(BaseModel):
    routine_id: int | None = None  
    date: datetime | None = None   
    duration: int | None = None     
    sets: list[WorkoutSetIn]

class WorkoutOut(BaseModel):
    id: int
    routine_id: int | None = None
    name: str | None = None
    date: datetime
    duration: int | None = None
    volume: float
    set_count: int
    exercise_count: int

class LastSetOut(BaseModel):
    set_number: int
    reps: int
    weight: float

class LastPerformanceOut(BaseModel):
    exercise_id: int
    date: datetime
    sets: list[LastSetOut]

class CardioIn ( BaseModel ):
    exercise_id: int
    duration_seconds: int = Field(gt=0)
    distance_meters: int | None = Field(default=None, ge=0)
    date: datetime | None = None