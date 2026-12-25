from app.db.database import get_cursor

def get_year_workouts(user_id, year):
    with get_cursor() as cur:
        cur.execute("""
            SELECT
                COUNT(*) AS workouts, 
                COALESCE(SUM(duration), 0) AS total_seconds
            FROM workout
            WHERE user_id = %s AND EXTRACT(YEAR FROM date) = %s
        """, (user_id, year))
        workouts = cur.fetchone()
        return workouts

def get_year_sets(user_id, year):
    with get_cursor() as cur:
        cur.execute("""
            SELECT
                COALESCE(SUM(ws.reps * ws.weight), 0) AS volume_kg,
                COALESCE(SUM(ws.duration_seconds),0) AS cardio_seconds,
                COALESCE(SUM(ws.distance_meters), 0) AS cardio_meters
            FROM workout
            LEFT JOIN workout_set ws ON ws.workout_id = workout.id
            WHERE workout.user_id = %s AND EXTRACT(YEAR FROM workout.date) = %s
        """, (user_id, year))
        sets = cur.fetchone()
        return sets

