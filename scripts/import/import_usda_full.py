#!/usr/bin/env python3
"""把 USDA FoodData Central 完整 CSV 包导入 SQLite（含 branded_food）。

用法: python3 scripts/import/import_usda_full.py <解压目录> [输出db]
默认输出 usda_full.db
"""
import csv, os, sqlite3, sys, time

SRC = sys.argv[1]
DB = sys.argv[2] if len(sys.argv) > 2 else "usda_full.db"

if os.path.exists(DB):
    os.remove(DB)
con = sqlite3.connect(DB)
cur = con.cursor()
for p in ("journal_mode=OFF", "synchronous=OFF", "cache_size=-400000", "temp_store=MEMORY"):
    cur.execute("PRAGMA " + p)

SCHEMA = """
CREATE TABLE food (
  fdc_id      INTEGER PRIMARY KEY,
  data_type   TEXT NOT NULL,
  description TEXT,
  food_category TEXT,
  publication_date TEXT
);
CREATE TABLE food_nutrient (
  fdc_id      INTEGER NOT NULL,
  nutrient_id INTEGER NOT NULL,
  amount      REAL
);
CREATE TABLE nutrient (
  id INTEGER PRIMARY KEY, name TEXT, unit_name TEXT, nutrient_nbr TEXT, rank TEXT
);
CREATE TABLE branded_food (
  fdc_id INTEGER PRIMARY KEY, brand_owner TEXT, brand_name TEXT,
  subbrand_name TEXT, gtin_upc TEXT, ingredients TEXT,
  serving_size REAL, serving_size_unit TEXT, household_serving_fulltext TEXT,
  branded_food_category TEXT, package_weight TEXT, market_country TEXT,
  data_source TEXT, modified_date TEXT
);
CREATE TABLE food_portion (
  id INTEGER PRIMARY KEY, fdc_id INTEGER, seq_num TEXT, amount REAL,
  measure_unit_id TEXT, portion_description TEXT, modifier TEXT,
  gram_weight REAL, data_points TEXT, footnote TEXT, min_year_acquired TEXT
);
CREATE TABLE food_category (id INTEGER PRIMARY KEY, code TEXT, description TEXT);
CREATE TABLE measure_unit (id INTEGER PRIMARY KEY, name TEXT, abbreviation TEXT);
"""


def load(table, fn, cols, insert_sql, batch=200000):
    """按列名取 CSV 字段（列序不固定），流式批量插入。"""
    path = os.path.join(SRC, fn)
    n = 0
    t0 = time.time()
    with open(path, newline="", encoding="utf-8") as f:
        rd = csv.reader(f)
        header = next(rd)
        idx = []
        for c in cols:
            if c not in header:
                raise SystemExit(f"{fn}: 缺少列 {c}，实际表头 {header}")
            idx.append(header.index(c))
        buf = []
        for row in rd:
            buf.append(tuple(row[i] if i < len(row) and row[i] != "" else None for i in idx))
            if len(buf) >= batch:
                cur.executemany(insert_sql, buf)
                n += len(buf)
                buf.clear()
        if buf:
            cur.executemany(insert_sql, buf)
            n += len(buf)
    print(f"  {table:<14} {n:>10,} 行  {time.time()-t0:.1f}s", flush=True)
    return n


t_all = time.time()
cur.executescript(SCHEMA)

load("food", "food.csv",
     ["fdc_id", "data_type", "description", "food_category_id", "publication_date"],
     "INSERT OR REPLACE INTO food VALUES (?,?,?,?,?)")

load("nutrient", "nutrient.csv",
     ["id", "name", "unit_name", "nutrient_nbr", "rank"],
     "INSERT OR REPLACE INTO nutrient VALUES (?,?,?,?,?)")

load("food_category", "food_category.csv",
     ["id", "code", "description"],
     "INSERT OR REPLACE INTO food_category VALUES (?,?,?)")

load("measure_unit", "measure_unit.csv",
     ["id", "name"],
     "INSERT OR REPLACE INTO measure_unit(id,name) VALUES (?,?)")

load("branded_food", "branded_food.csv",
     ["fdc_id", "brand_owner", "brand_name", "subbrand_name", "gtin_upc", "ingredients",
      "serving_size", "serving_size_unit", "household_serving_fulltext",
      "branded_food_category", "package_weight", "market_country",
      "data_source", "modified_date"],
     "INSERT OR REPLACE INTO branded_food VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)")

load("food_portion", "food_portion.csv",
     ["id", "fdc_id", "seq_num", "amount", "measure_unit_id", "portion_description",
      "modifier", "gram_weight", "data_points", "footnote", "min_year_acquired"],
     "INSERT OR REPLACE INTO food_portion VALUES (?,?,?,?,?,?,?,?,?,?,?)")

# 大表最后导，导完再建索引
load("food_nutrient", "food_nutrient.csv",
     ["fdc_id", "nutrient_id", "amount"],
     "INSERT INTO food_nutrient VALUES (?,?,?)", batch=300000)

print("建索引…", flush=True)
t1 = time.time()
cur.executescript("""
CREATE INDEX ix_fn_food ON food_nutrient(fdc_id);
CREATE INDEX ix_fn_nut  ON food_nutrient(nutrient_id);
CREATE INDEX ix_food_type ON food(data_type);
CREATE INDEX ix_branded_cat ON branded_food(branded_food_category);
""")
print(f"索引 {time.time()-t1:.1f}s", flush=True)
print(f"总耗时 {time.time()-t_all:.1f}s  文件 {os.path.getsize(DB)/1e6:.0f} MB")
con.commit()
con.close()
