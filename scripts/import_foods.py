"""
Food catalog importer: Open Food Facts (packaged products sold in Europe)
+ USDA FoodData Central (generic foods and fast food, with real portions).

Nutrition is stored per 100 g (per 100 ml for drinks). Portions are stored
separately in `food_portion` ("1 burger = 219 g"), so the app can log
"2 burgers" and do the math from the per-100 g values.

Run after migrations/005_food_catalog_v2.sql:

    python scripts/import_foods.py
    python scripts/import_foods.py --limit 50000

Data files (download once, keep outside the repo):
    ~/data/openfoodfacts/products.csv.gz
        https://static.openfoodfacts.org/data/en.openfoodfacts.org.products.csv.gz
    ~/data/usda/{sr_legacy,foundation,survey}/<FoodData_Central_...>/*.csv
        https://fdc.nal.usda.gov/download-datasets/  (CSV versions, unzipped)

Open Food Facts data is under the ODbL: the app must credit Open Food Facts.
USDA FoodData Central is public domain.

The pipeline runs in 6 stages (labeled below):
    1. PREPARE      keep foods used by recipes/diary, delete the rest
    2. READ OFF     stream the export a chunk at a time, Europe only
    3. CLEAN        coerce types, validate nutrition, detect ml vs g
    4. BRANDS       brand names -> company table
    5. INSERT       upsert foods + their portions
    6. USDA         generic foods with portions, then rebuild indexes
"""

import argparse
import os
import re
from pathlib import Path

import pandas as pd
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv


DATA_DIR = Path.home() / "data"
OFF_FILE = DATA_DIR / "openfoodfacts" / "products.csv.gz"
USDA_DIR = DATA_DIR / "usda"
CHUNK_SIZE = 100_000

USDA_POPULARITY = 100
GENERIC_WORDS = re.compile(r"\b(raw|nfs|whole|plain|cooked|boiled)\b", re.IGNORECASE)


# ============================================================================
# STAGE 1 — PREPARE : keep foods that recipes/diary point to, delete the rest
# ============================================================================
def prepare(cur):
    cur.execute("""
        UPDATE food SET source = 'off', source_id = barcode, popularity = -1
        WHERE id IN (SELECT food_id FROM recipe_item
                     UNION SELECT food_id FROM food_log_entry WHERE food_id IS NOT NULL)
    """)
    kept = cur.rowcount
    cur.execute("DELETE FROM food_portion")
    cur.execute("DELETE FROM food WHERE popularity <> -1")
    print(f"Kept {kept} foods in use, deleted {cur.rowcount} old rows")

    cur.execute("DROP INDEX IF EXISTS food_name_trgm_idx")


# ============================================================================
# STAGE 2 — READ OFF : which columns we keep, and which countries count
# ============================================================================
USECOLS = [
    "code", "product_name", "brands", "countries_tags", "quantity",
    "serving_size", "serving_quantity", "product_quantity", "unique_scans_n",
    "energy-kcal_100g", "energy-kj_100g", "proteins_100g", "carbohydrates_100g",
    "fat_100g", "saturated-fat_100g", "monounsaturated-fat_100g",
    "polyunsaturated-fat_100g", "trans-fat_100g", "fiber_100g", "sugars_100g",
    "sodium_100g", "potassium_100g", "calcium_100g", "iron_100g", "cholesterol_100g",
]

EUROPE = {
    "albania", "andorra", "austria", "belgium", "bosnia-and-herzegovina",
    "bulgaria", "croatia", "cyprus", "czech-republic", "denmark", "estonia",
    "finland", "france", "germany", "greece", "hungary", "iceland", "ireland",
    "italy", "kosovo", "latvia", "liechtenstein", "lithuania", "luxembourg",
    "malta", "moldova", "monaco", "montenegro", "netherlands", "north-macedonia",
    "norway", "poland", "portugal", "romania", "san-marino", "serbia",
    "slovakia", "slovenia", "spain", "sweden", "switzerland", "ukraine",
    "united-kingdom", "european-union",
}


def sold_in_europe(tags):
    if not isinstance(tags, str):
        return False
    return any(t.removeprefix("en:") in EUROPE for t in tags.split(","))


# ============================================================================
# STAGE 3 — CLEAN : raw chunk (all strings) -> validated rows
# ============================================================================
NUTRIENTS = {
    "proteins_100g": "protein_g",
    "carbohydrates_100g": "carbs_g",
    "fat_100g": "fat_g",
    "saturated-fat_100g": "sat_fat_g",
    "monounsaturated-fat_100g": "mono_fat_g",
    "polyunsaturated-fat_100g": "poly_fat_g",
    "trans-fat_100g": "trans_fat_g",
    "fiber_100g": "fiber_g",
    "sugars_100g": "sugar_g",
    "sodium_100g": "sodium_mg",
    "potassium_100g": "potassium_mg",
    "calcium_100g": "calcium_mg",
    "iron_100g": "iron_mg",
    "cholesterol_100g": "cholesterol_mg",
}
GRAM_TO_MG = ["sodium_mg", "potassium_mg", "calcium_mg", "iron_mg", "cholesterol_mg"]

ML_PATTERN = re.compile(r"\d\s*(ml|cl|dl|l)\b", re.IGNORECASE)
G_PATTERN = re.compile(r"\d\s*(g|kg|gr)\b", re.IGNORECASE)


def detect_unit(quantity, serving_size):
    text = f"{quantity or ''} {serving_size or ''}"
    if ML_PATTERN.search(text) and not G_PATTERN.search(text):
        return "ml"
    return "g"


def clean_name(name):
    if not isinstance(name, str):
        return None
    name = " ".join(name.split())
    return name[:200] if len(re.findall(r"[^\W\d_]", name)) >= 2 else None


def is_suspect(kcal, protein, carbs, fat):
    if kcal is None or None in (protein, carbs, fat):
        return False
    estimate = 4 * protein + 4 * carbs + 9 * fat
    return abs(kcal - estimate) > max(40, 0.3 * max(kcal, estimate))


def validate(row):
    protein, carbs, fat = row["protein_g"], row["carbs_g"], row["fat_g"]
    macros = [v for v in (protein, carbs, fat) if v is not None]
    if any(v < 0 or v > 100 for v in macros):
        return None
    if sum(macros) + (row["fiber_g"] or 0) > 105:
        return None

    kcal = row["calories"]
    if kcal is None and row["kj"] is not None:
        kcal = row["kj"] / 4.184
    if kcal is None and len(macros) == 3:
        kcal = 4 * protein + 4 * carbs + 9 * fat
    if kcal is None or kcal < 0 or kcal > 900:
        return None
    return round(kcal, 1), is_suspect(kcal, protein, carbs, fat)


def clean_chunk(df):
    df = df[df["countries_tags"].map(sold_in_europe)]
    df = df[df["code"].str.fullmatch(r"\d{8,14}", na=False)].copy()

    numeric = list(NUTRIENTS) + ["energy-kcal_100g", "energy-kj_100g",
                                 "serving_quantity", "product_quantity", "unique_scans_n"]
    for col in numeric:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df.columns = [c.replace("-", "_") for c in df.columns]

    rows = []
    for r in df.itertuples(index=False):
        r = r._asdict()
        name = clean_name(r["product_name"])
        if name is None:
            continue
        food = {new: _num(r[old.replace("-", "_")]) for old, new in NUTRIENTS.items()}
        for col in GRAM_TO_MG:
            if food[col] is not None:
                food[col] = food[col] * 1000
        food["calories"] = _num(r["energy_kcal_100g"])
        food["kj"] = _num(r["energy_kj_100g"])
        if any(food[m] is None for m in ("protein_g", "carbs_g", "fat_g")):
            continue

        checked = validate(food)
        if checked is None or checked[1]:
            continue
        food["calories"], food["suspect"] = checked
        unit = detect_unit(r["quantity"], r["serving_size"])
        if unit == "g" and food["calories"] == 0 and not any(
                food[c] for c in ("protein_g", "carbs_g", "fat_g", "sodium_mg")):
            continue
        del food["kj"]

        food.update(
            name=name,
            barcode=r["code"],
            source_id=r["code"],
            brand=_first_brand(r["brands"]),
            unit=unit,
            popularity=int(r["unique_scans_n"]) if pd.notna(r["unique_scans_n"]) else 0,
            portions=_off_portions(r["serving_size"], _num(r["serving_quantity"]),
                                   _num(r["product_quantity"]), unit),
        )
        rows.append(food)
    return rows


def _num(value):
    return None if value is None or pd.isna(value) else float(value)


def _first_brand(brands):
    if not isinstance(brands, str):
        return None
    brand = " ".join(brands.split(",")[0].split())
    return brand if 1 < len(brand) <= 100 else None


def _off_portions(serving_size, serving_g, package_g, unit):
    portions = []
    if serving_g and 0 < serving_g <= 2000:
        label = " ".join(str(serving_size).split()) if isinstance(serving_size, str) else ""
        if (not re.search(r"\d", label) or re.fullmatch(r"[\d.,]+\s*[a-zA-Z]{0,2}", label)
                or "|" in label or any(ord(ch) > 0x24F for ch in label)):
            label = f"1 serving ({serving_g:g} {unit})"
        portions.append((label[:120], serving_g, True))
    if package_g and 0 < package_g <= 10000 and package_g != serving_g:
        portions.append((f"1 package ({package_g:g} {unit})", package_g, not portions))
    return portions


# ============================================================================
# STAGE 4 — BRANDS : brand names -> company table
# ============================================================================
def brand_ids(cur, rows, cache):
    new = {r["brand"] for r in rows if r["brand"] and r["brand"].lower() not in cache}
    if new:
        psycopg2.extras.execute_values(
            cur, "INSERT INTO company (name) VALUES %s ON CONFLICT ((lower(name))) DO NOTHING",
            [(b,) for b in new])
        cur.execute("SELECT id, name FROM company WHERE lower(name) = ANY(%s)",
                    ([b.lower() for b in new],))
        cache.update({name.lower(): cid for cid, name in cur.fetchall()})
    for r in rows:
        r["brand_id"] = cache.get(r["brand"].lower()) if r["brand"] else None


# ============================================================================
# STAGE 5 — INSERT : upsert foods, then their portions
# ============================================================================
FOOD_COLS = ["name", "brand_id", "barcode", "calories", "protein_g", "carbs_g", "fat_g",
             "sat_fat_g", "mono_fat_g", "poly_fat_g", "trans_fat_g", "fiber_g", "sugar_g",
             "sodium_mg", "potassium_mg", "calcium_mg", "iron_mg", "cholesterol_mg",
             "source", "source_id", "unit", "popularity", "suspect"]


def insert_foods(cur, rows, source):
    if not rows:
        return
    for r in rows:
        r["source"] = source
    updates = ", ".join(f"{c} = EXCLUDED.{c}" for c in FOOD_COLS if c not in ("source", "source_id"))
    ids = psycopg2.extras.execute_values(
        cur, f"""INSERT INTO food ({", ".join(FOOD_COLS)}) VALUES %s
                 ON CONFLICT (source, source_id) DO UPDATE SET {updates}
                 RETURNING id, source_id""",
        [tuple(r.get(c) for c in FOOD_COLS) for r in rows], page_size=1000, fetch=True)
    id_by_source = dict((sid, fid) for fid, sid in ids)

    portions = [(id_by_source[r["source_id"]], label, grams, default)
                for r in rows for label, grams, default in r["portions"]]
    if portions:
        psycopg2.extras.execute_values(
            cur, """INSERT INTO food_portion (food_id, label, grams, is_default) VALUES %s
                    ON CONFLICT (food_id, label) DO NOTHING""",
            portions, page_size=1000)


def import_off(cur, conn, limit):
    reader = pd.read_csv(OFF_FILE, sep="\t", usecols=USECOLS, chunksize=CHUNK_SIZE,
                         dtype=str, on_bad_lines="skip", nrows=limit)
    seen, brands, total = set(), {}, 0
    for i, chunk in enumerate(reader):
        rows = []
        for r in clean_chunk(chunk):
            if r["source_id"] not in seen:
                seen.add(r["source_id"])
                rows.append(r)
        brand_ids(cur, rows, brands)
        insert_foods(cur, rows, "off")
        conn.commit()
        total += len(rows)
        print(f"  OFF chunk {i}: kept {len(rows):>6}  (total {total})")
    return total


# ============================================================================
# STAGE 6 — USDA : generic foods with real portions, then rebuild indexes
# ============================================================================
USDA_DATASETS = {
    "foundation": {"foundation_food"},
    "survey": {"survey_fndds_food"},
    "sr_legacy": {"sr_legacy_food"},
}
USDA_NUTRIENTS = {
    1003: "protein_g", 1005: "carbs_g", 1004: "fat_g", 1258: "sat_fat_g",
    1292: "mono_fat_g", 1293: "poly_fat_g", 1257: "trans_fat_g", 1079: "fiber_g",
    2000: "sugar_g", 1093: "sodium_mg", 1092: "potassium_mg", 1087: "calcium_mg",
    1089: "iron_mg", 1253: "cholesterol_mg",
}
KCAL_IDS = [1008, 2047, 2048]
KJ_ID = 1062


def import_usda(cur, conn):
    seen_names, total = set(), 0
    for folder, data_types in USDA_DATASETS.items():
        base = next((USDA_DIR / folder).glob("FoodData_Central_*"))
        foods = pd.read_csv(base / "food.csv", dtype={"fdc_id": int})
        foods = foods[foods["data_type"].isin(data_types)]
        ids = set(foods["fdc_id"])

        nutrients = pd.read_csv(base / "food_nutrient.csv",
                                usecols=["fdc_id", "nutrient_id", "amount"])
        nutrients = nutrients[nutrients["fdc_id"].isin(ids)]
        if nutrients["nutrient_id"].max() < 1000:
            nbr_to_id = (pd.read_csv(base / "nutrient.csv", usecols=["id", "nutrient_nbr"])
                         .dropna().astype(int).set_index("nutrient_nbr")["id"].to_dict())
            nutrients["nutrient_id"] = nutrients["nutrient_id"].map(nbr_to_id)
        values =nutrients.pivot_table(index="fdc_id", columns="nutrient_id",
                                       values="amount", aggfunc="first")

        units = pd.read_csv(base / "measure_unit.csv").set_index("id")["name"].to_dict()
        portions = pd.read_csv(base / "food_portion.csv")
        portions = portions[portions["fdc_id"].isin(ids) & (portions["gram_weight"] > 0)]
        portions_by_food = {fid: grp.sort_values("seq_num") for fid, grp in portions.groupby("fdc_id")}

        rows = []
        for f in foods.itertuples(index=False):
            name = clean_name(f.description)
            if name is None or name.lower() in seen_names or f.fdc_id not in values.index:
                continue
            v = values.loc[f.fdc_id]
            food = {col: _num(v.get(nid)) for nid, col in USDA_NUTRIENTS.items()}
            food["calories"] = next((_num(v.get(k)) for k in KCAL_IDS if _num(v.get(k)) is not None), None)
            food["kj"] = _num(v.get(KJ_ID))
            checked = validate(food)
            if checked is None:
                continue
            food["calories"], food["suspect"] = checked
            del food["kj"]
            seen_names.add(name.lower())
            food.update(name=name, barcode=None, source_id=str(f.fdc_id), brand_id=None,
                        unit="g",
                        popularity=USDA_POPULARITY + 10 * len(GENERIC_WORDS.findall(name)),
                        portions=_usda_portions(portions_by_food.get(f.fdc_id), units, name))
            rows.append(food)

        insert_foods(cur, rows, "usda")
        conn.commit()
        total += len(rows)
        print(f"  USDA {folder}: kept {len(rows)}")
    return total


def _usda_portions(group, units, name):
    if group is None:
        return []
    words = {w for w in re.findall(r"[a-z]{3,}", re.split(r"[,(]", name)[0].lower())}
    out, labels = [], set()
    for p in group.itertuples(index=False):
        if isinstance(p.portion_description, str) and p.portion_description.strip() \
                and p.portion_description != "Quantity not specified":
            label = p.portion_description.strip()
        else:
            unit = units.get(p.measure_unit_id, "")
            unit = "" if unit == "undetermined" else unit
            amount = f"{p.amount:g} " if pd.notna(p.amount) else "1 "
            modifier = p.modifier if isinstance(p.modifier, str) and not p.modifier.isdigit() else ""
            label = " ".join(f"{amount}{unit} {modifier}".split())
            if re.fullmatch(r"[\d.]+", label):
                label = f"{label} serving"
        label = f"{label} ({p.gram_weight:g} g)"[:120]
        if label.lower() not in labels:
            labels.add(label.lower())
            out.append((label, float(p.gram_weight)))
    if not out:
        return []
    matches = [len(words & set(re.findall(r"[a-z]+", label.lower()))) for label, _ in out]
    default = matches.index(max(matches))
    return [(label, grams, i == default) for i, (label, grams) in enumerate(out)]


def finish(cur):
    cur.execute("UPDATE food SET source = 'legacy', source_id = id::text, popularity = 0 "
                "WHERE popularity = -1")
    print(f"Foods in use with no new data (kept as legacy): {cur.rowcount}")

    cur.execute("UPDATE food SET duplicate = false WHERE duplicate")
    cur.execute("""
        UPDATE food SET duplicate = true WHERE id IN (
            SELECT id FROM (
                SELECT id, row_number() OVER (
                    PARTITION BY lower(name), brand_id, calories, protein_g, carbs_g, fat_g
                    ORDER BY popularity DESC, id) AS n
                FROM food WHERE source = 'off') ranked
            WHERE n > 1)
    """)
    print(f"Duplicate products hidden from search: {cur.rowcount}")
    cur.execute("DELETE FROM company c WHERE NOT EXISTS (SELECT 1 FROM food f WHERE f.brand_id = c.id)")
    print(f"Brands with no products removed: {cur.rowcount}")
    cur.execute("CREATE INDEX food_name_trgm_idx ON food USING gin (name gin_trgm_ops)")
    cur.execute("ANALYZE food")
    cur.execute("ANALYZE food_portion")


# ============================================================================
# PIPELINE : runs the stages in order
# ============================================================================
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help="only read the first N OFF rows")
    args = parser.parse_args()

    load_dotenv()
    conn = psycopg2.connect(
        dbname=os.environ["DB_NAME"], user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"], host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
    )
    cur = conn.cursor()

    prepare(cur)
    conn.commit()
    off = import_off(cur, conn, args.limit)
    usda = import_usda(cur, conn)
    finish(cur)
    conn.commit()

    cur.execute("SELECT count(*), count(*) FILTER (WHERE suspect) FROM food")
    foods, suspect = cur.fetchone()
    cur.execute("SELECT count(*), count(DISTINCT food_id) FROM food_portion")
    portions, with_portions = cur.fetchone()
    print(f"\nDone: {off} OFF + {usda} USDA foods -> {foods} in table "
          f"({suspect} flagged suspect), {portions} portions on {with_portions} foods")
    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
