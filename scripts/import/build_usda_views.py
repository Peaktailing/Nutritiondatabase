#!/usr/bin/env python3
"""在 usda_full.db 上物化常用营养素宽表 food_macro，并把视图改为读宽表。

用法: python3 scripts/import/build_usda_views.py [usda_full.db]

视图里 9 个相关子查询对 210 万行做全表扫描太慢（>5 分钟），
改成一次性物化：food_nutrient 扫一遍，按 fdc_id 聚合出常用营养素。
"""
import sqlite3, sys, time

DB = sys.argv[1] if len(sys.argv) > 1 else "usda_full.db"
con = sqlite3.connect(DB)
cur = con.cursor()
for p in ("journal_mode=OFF", "synchronous=OFF", "cache_size=-400000"):
    cur.execute("PRAGMA " + p)

t0 = time.time()
cur.executescript("""
DROP VIEW IF EXISTS v_branded_serving;
DROP VIEW IF EXISTS v_portion;
DROP VIEW IF EXISTS v_food;
DROP VIEW IF EXISTS v_food_clean;
DROP TABLE IF EXISTS food_macro;
PRAGMA temp_store=MEMORY;

CREATE TABLE food_macro AS
SELECT f.fdc_id,
  COALESCE(MAX(CASE WHEN n.nutrient_id=1008 THEN n.amount END),
           MAX(CASE WHEN n.nutrient_id=2047 THEN n.amount END),
           MAX(CASE WHEN n.nutrient_id=2048 THEN n.amount END)) AS kcal_100g,
  MAX(CASE WHEN n.nutrient_id=1062 THEN n.amount END) AS kj_100g,
  MAX(CASE WHEN n.nutrient_id=1003 THEN n.amount END) AS protein_g,
  MAX(CASE WHEN n.nutrient_id=1004 THEN n.amount END) AS fat_g,
  MAX(CASE WHEN n.nutrient_id=1005 THEN n.amount END) AS carb_g,
  MAX(CASE WHEN n.nutrient_id=1079 THEN n.amount END) AS fiber_g,
  MAX(CASE WHEN n.nutrient_id=1093 THEN n.amount END) AS sodium_mg,
  MAX(CASE WHEN n.nutrient_id=1087 THEN n.amount END) AS calcium_mg,
  MAX(CASE WHEN n.nutrient_id=1089 THEN n.amount END) AS iron_mg
FROM food f LEFT JOIN food_nutrient n
  ON n.fdc_id=f.fdc_id AND n.nutrient_id IN (1008,2047,2048,1062,1003,1004,1005,1079,1093,1087,1089)
GROUP BY f.fdc_id;
""")
print(f"food_macro 建成 {time.time()-t0:.0f}s", flush=True)
con.commit()

cur.executescript("""
CREATE UNIQUE INDEX ix_macro ON food_macro(fdc_id);

CREATE VIEW v_food AS
SELECT f.fdc_id, f.data_type, f.description, f.food_category, f.publication_date,
       m.kcal_100g, m.kj_100g, m.protein_g, m.fat_g, m.carb_g,
       m.fiber_g, m.sodium_mg, m.calcium_mg, m.iron_mg
FROM food f LEFT JOIN food_macro m ON m.fdc_id=f.fdc_id;

-- 剔除热量物理上不可能的行（USDA 收录时把「每份」当「每 100 g」录入的错误）
CREATE VIEW v_food_clean AS
SELECT * FROM v_food
WHERE kcal_100g IS NULL OR (kcal_100g >= 0 AND kcal_100g <= 900);

CREATE VIEW v_branded_serving AS
SELECT f.fdc_id, f.description, b.brand_owner, b.brand_name, b.gtin_upc,
       b.serving_size, b.serving_size_unit, b.household_serving_fulltext, b.branded_food_category,
       m.kcal_100g, m.protein_g, m.fat_g, m.carb_g,
       CASE WHEN b.serving_size>0 THEN m.kcal_100g*b.serving_size/100.0 END AS kcal_per_serving,
       CASE WHEN b.serving_size>0 THEN m.protein_g*b.serving_size/100.0 END AS protein_per_serving,
       CASE WHEN b.serving_size>0 THEN m.fat_g*b.serving_size/100.0 END AS fat_per_serving,
       CASE WHEN b.serving_size>0 THEN m.carb_g*b.serving_size/100.0 END AS carb_per_serving
FROM food f JOIN branded_food b ON b.fdc_id=f.fdc_id LEFT JOIN food_macro m ON m.fdc_id=f.fdc_id;

CREATE VIEW v_portion AS
SELECT p.fdc_id, f.description, p.portion_description, p.modifier, p.gram_weight,
       m.kcal_100g*p.gram_weight/100.0 AS kcal_per_portion
FROM food_portion p JOIN food f ON f.fdc_id=p.fdc_id LEFT JOIN food_macro m ON m.fdc_id=p.fdc_id;
""")
con.commit()

t1 = time.time()
print("校验:", flush=True)
print("  food:", cur.execute("SELECT COUNT(*) FROM food").fetchone()[0])
print("  food_macro 有热量:", cur.execute("SELECT COUNT(*) FROM food_macro WHERE kcal_100g IS NOT NULL").fetchone()[0])
print("  v_food 有热量:", cur.execute("SELECT COUNT(*) FROM v_food WHERE kcal_100g IS NOT NULL").fetchone()[0], flush=True)
print("  品牌可算每份热量:", cur.execute("SELECT COUNT(*) FROM v_branded_serving WHERE kcal_per_serving IS NOT NULL").fetchone()[0], flush=True)
print(f"视图重建 {time.time()-t1:.0f}s", flush=True)
con.close()
