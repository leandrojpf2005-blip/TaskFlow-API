ALTER TABLE profile
    ADD COLUMN IF NOT EXISTS bio TEXT,
    ADD COLUMN IF NOT EXISTS phase TEXT CHECK (phase IN ('bulk', 'maintain', 'cut')),
    ADD COLUMN IF NOT EXISTS phase_start_date DATE,
    ADD COLUMN IF NOT EXISTS phase_end_date DATE;

ALTER TABLE workout_set
    ADD COLUMN IF NOT EXISTS duration_seconds INT,
    ADD COLUMN IF NOT EXISTS distance_meters INT;

CREATE TABLE IF NOT EXISTS training_schedule (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id) ON DELETE CASCADE NOT NULL,
    days INTEGER[] NOT NULL,
    valid_from DATE NOT NULL,
    UNIQUE (user_id, valid_from)
);

CREATE TABLE IF NOT EXISTS workout_skip (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id) ON DELETE CASCADE NOT NULL,
    date DATE NOT NULL,
    reason TEXT,
    UNIQUE (user_id, date)
);