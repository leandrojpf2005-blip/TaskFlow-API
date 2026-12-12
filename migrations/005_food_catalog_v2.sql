BEGIN;

CREATE UNIQUE INDEX IF NOT EXISTS company_name_lower_unique ON company (lower(name));

ALTER TABLE food
    ADD COLUMN IF NOT EXISTS source      text    NOT NULL DEFAULT 'off',
    ADD COLUMN IF NOT EXISTS source_id   text,
    ADD COLUMN IF NOT EXISTS unit        text    NOT NULL DEFAULT 'g',
    ADD COLUMN IF NOT EXISTS popularity  integer NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS suspect     boolean NOT NULL DEFAULT false,
    ADD COLUMN IF NOT EXISTS duplicate   boolean NOT NULL DEFAULT false;

ALTER TABLE food DROP CONSTRAINT IF EXISTS food_source_check;
ALTER TABLE food ADD CONSTRAINT food_source_check CHECK (source IN ('off', 'usda', 'user', 'legacy'));
ALTER TABLE food DROP CONSTRAINT IF EXISTS food_unit_check;
ALTER TABLE food ADD CONSTRAINT food_unit_check CHECK (unit IN ('g', 'ml'));

CREATE UNIQUE INDEX IF NOT EXISTS food_source_unique ON food (source, source_id);
CREATE INDEX IF NOT EXISTS food_popularity_idx ON food (popularity DESC);
CREATE INDEX IF NOT EXISTS food_brand_id_idx ON food (brand_id);

CREATE TABLE IF NOT EXISTS food_portion (
    id          serial  PRIMARY KEY,
    food_id     integer NOT NULL REFERENCES food(id) ON DELETE CASCADE,
    label       text    NOT NULL,
    grams       numeric NOT NULL CHECK (grams > 0 AND grams <= 10000),
    is_default  boolean NOT NULL DEFAULT false,
    UNIQUE (food_id, label)
);

CREATE UNIQUE INDEX IF NOT EXISTS food_portion_one_default ON food_portion (food_id) WHERE is_default;

COMMIT;
