# USDA 全量库（usda_full.db）构建与说明

仓库的 `data/nutrition_data.sql.gz` 里，USDA 部分只有 13,694 条归一化记录和两个子集表。
如果要做食谱、按份量算实际摄入，需要的是**含品牌食品的完整库**——本文说明怎么建、里面有什么、有哪些坑。

## 为什么单独建库而不并进 `nutrition.db`

跨库并排比对时，品牌食品名不可比（`11.5 FL OZ JUICE DRINK - APPLE CRANBERRY` 这类名字里混着净含量、
包装规格和营销词，同一个「苹果汁」可以有几千条不同配方的 SKU），所以 `build_norm.py` 只取
`foundation_food` / `sr_legacy_food` / `survey_fndds_food`，把 201 万条品牌食品整体排除。

但**算摄入**是另一回事：人吃的是「某品牌 250 ml 装」，不是「牛奶（代表值）」。两种用途的数据基础不同，
所以拆成两个库，通过 `fdc_id` 关联（`norm_food.source_id` 存的就是 `fdc_id`）。

## 构建

```bash
# 1. 下载官方完整包（约 10 分钟）
curl -O https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_csv_2026-10-29.zip
unzip FoodData_Central_csv_2026-10-29.zip -d usda/

# 2. 导入（约 8 分钟，产出 2.4 GB db）
python3 scripts/import/import_usda_full.py usda/FoodData_Central_csv_2026-10-29 usda_full.db

# 3. 物化宽表 + 建视图（约 40 秒，db 涨到 2.6 GB）
python3 scripts/import/build_usda_views.py usda_full.db
```

耗时参考（8 核 / SATA SSD）：`food` 8.6 s、`branded_food` 21 s、`food_nutrient` 2738 万行 67 s、
建索引 67 s、`food_macro` 23 s、视图 10 s，合计约 8 分钟。构建时 `journal_mode=OFF`，
中途断电需整库重建。

## 2026-10-29 版实测规模

| 表/视图 | 行数 |
|---|---:|
| `food` | 2,125,085 |
| `food_nutrient` | 27,387,667 |
| `branded_food` | 2,010,212 |
| `nutrient` | 477 |
| `food_portion` | 47,446 |
| `food_category` / `measure_unit` | 28 / 123 |
| `food_macro`（物化） | 2,125,085 |

按 `data_type` 分布：

| data_type | 条数 | 有无营养数值 |
|---|---:|---|
| `branded_food` | 2,010,212 | 有 |
| `sub_sample_food` | 88,508 | **无** |
| `sr_legacy_food` | 7,793 | 有 |
| `market_acquistion` | 7,607 | **无** |
| `survey_fndds_food` | 5,432 | 有 |
| `sample_food` | 4,109 | **无** |
| `agricultural_acquisition` | 810 | **无** |
| `foundation_food` | 498 | 有 |
| `experimental_food` | 116 | **无** |

有营养数值 2,009,254 条；能算出热量 1,885,940 条。

## 三个坑

**1. 能量不在 `1008` 一个字段里。** Foundation 食物 73% 用 `2047`（Atwater 通用系数），
品牌食品几乎都用 `1008`。`food_macro.kcal_100g` 已按 `1008 → 2047 → 2048` COALESCE；
直接查 `nutrient_id=1008` 会让 Foundation 大面积缺失。

**2. 6,131 条热量是 USDA 收录错误，不是导入错误。** 例：「不粘锅黄油味喷油」记成
`226,000 kcal/100 g`（纯脂肪才 900），是厂商把「每份」当「每 100 g」报上去的。
`v_food_clean` 按 `0 ≤ kcal ≤ 900` 剔除，做统计用它；要原始值用 `v_food`。

**3. 11.6 万条没有营养数值。** 都是采样/采购管理记录（`sub_sample_food`、`sample_food`、
`market_acquistion`、`agricultural_acquisition`、`experimental_food`），不该进营养计算。

## 视图

| 视图 | 用途 |
|---|---|
| `v_food` | `food` + `food_macro`，含 kcal/kJ/蛋白/脂肪/碳水/纤维/钠/钙/铁 |
| `v_food_clean` | 同上，剔除物理不可能的热量 |
| `v_branded_serving` | 包装食品 + 每份热量/三大营养素（`serving_size` 已折算） |
| `v_portion` | 家用份量 + 该份量热量 |

示例：150 g 苹果 + 250 g 全脂奶

```sql
SELECT description, kcal_100g * 1.5 AS kcal FROM v_food
WHERE data_type='foundation_food' AND description='Apples, honeycrisp, with skin, raw';  -- 90.0
```

与并排层关联：

```sql
SELECT n.name_local, m.kcal_100g FROM norm_food n
JOIN food_macro m ON CAST(m.fdc_id AS TEXT) = n.source_id WHERE n.source = 'USDA';
```

## 不纳入 Git 的原因

`usda_full.db` 2.6 GB、原始 zip 462 MiB、解压后 3.2 GB，均超 GitHub 限制，所以只在本地保存，
仓库只留构建脚本与说明。`.gitignore` 已排除 `usda_full.db`、`usda/`、`FoodData_Central_csv_*.zip`。
