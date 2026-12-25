from pydantic import BaseModel, Field

class YearStatsOut ( BaseModel):
    year: int = Field(description="The year these stats cover")
    workouts: int  = Field(ge=0, description="Total number of workouts in the year")
    training_seconds: int = Field(ge=0, description="Total seconds spent working out")
    volume_kg: float = Field(ge=0, description="Total volume lifted in kilograms")
    cardio_seconds: int = Field(ge=0, description="Total seconds spent on cardio activities")
    cardio_km: float = Field(ge=0, description="Total kilometers covered in cardio activities")
