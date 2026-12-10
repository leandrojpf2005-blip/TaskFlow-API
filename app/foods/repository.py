from app.db.database import get_cursor


def search_foods(q):
    with get_cursor() as cur:
      cur.execute("""
        SELECT food.*, company.name AS brand FROM food
        LEFT JOIN company ON company.id = food.brand_id
        WHERE food.name ILIKE %(contains)s AND NOT food.duplicate
        ORDER BY
          CASE WHEN lower(food.name) = lower(%(q)s) THEN 0
               WHEN food.source = 'usda' AND (food.name ILIKE %(q_comma)s OR food.name ILIKE %(q_paren)s) THEN 0
               WHEN food.name ILIKE %(prefix)s THEN 1
               ELSE 2 END,
          food.suspect,
          food.source = 'usda' DESC,
          food.popularity DESC,
          length(food.name)
        LIMIT 30
      """, {"q": q, "contains": f"%{q}%", "prefix": f"{q}%",
            "q_comma": f"{q},%", "q_paren": f"{q} (%"})
      return cur.fetchall()

def search_foods_barcode(barcode):
    with get_cursor() as cur:
        cur.execute("""
          SELECT food.*, company.name AS brand FROM food
          LEFT JOIN company ON company.id = food.brand_id
          WHERE food.barcode = %s
        """, ( barcode, ))
        return cur.fetchone()

def get_portions(food_ids):
    with get_cursor() as cur:
        cur.execute("""
          SELECT food_id, label, grams, is_default FROM food_portion
          WHERE food_id = ANY(%s)
          ORDER BY food_id, is_default DESC, grams
        """, (food_ids, ))
        return cur.fetchall()

def create_food(name, calories, protein_g, carbs_g, fat_g, sat_fat_g, mono_fat_g, poly_fat_g, trans_fat_g, fiber_g, sugar_g, sodium_mg, potassium_mg, calcium_mg, iron_mg, cholesterol_mg):
    with get_cursor() as cur:
        cur.execute("""
            INSERT INTO food (name, calories, protein_g, carbs_g, fat_g, sat_fat_g, mono_fat_g, poly_fat_g, trans_fat_g, fiber_g, sugar_g, sodium_mg, potassium_mg, calcium_mg, iron_mg, cholesterol_mg, source)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'user')
            RETURNING *
        """, (name, calories, protein_g, carbs_g, fat_g, sat_fat_g, mono_fat_g, poly_fat_g, trans_fat_g, fiber_g, sugar_g, sodium_mg, potassium_mg, calcium_mg, iron_mg, cholesterol_mg))
        return cur.fetchone()