# USDA FoodData Central 原始数据（占位目录）

本目录用于存放 **USDA FoodData Central 完整 CSV 包**的分片，**当前为空**。

当前推荐版本：**`FoodData_Central_csv_2026-10-29.zip`**（484,700,676 B，462 MiB；解压 3.2 GB）。

## 为什么是空的

- 完整包解压后 3.2 GB，最大单文件 `food_nutrient.csv` 1.80 GB，均超 GitHub 单文件 100 MB 硬限；
- 历史上曾计划 gzip 后按 90 MB 切片存入本目录（约 460 MB / 37 片），但**这些分片从未真正入库**。

## 成品库里到底有什么（重要，旧文档写错过）

`data/nutrition_data.sql.gz` 中与 USDA 有关的只有：

| 对象 | 行数 | 说明 |
|---|---:|---|
| `foundation_food` | 498 | 子集表 |
| `sr_legacy_food` | 7,793 | 子集表 |
| `norm_food`（`source='USDA'`） | 13,694 | 归一化并排记录，`source_id` 即 `fdc_id` |

**`food`（212 万行）、`food_nutrient`（2738 万行）、`branded_food`（201 万行）不在成品库里。**
需要它们请按下面的方式另建库。

## 两种用法

**A. 只要可比的参考食物（建并排层）** —— 下完整包，跑 `bash tools/rebuild_all.sh`，
管线只取 `foundation_food` / `sr_legacy_food` / `survey_fndds_food`，品牌食品按设计排除。

**B. 要 210 万条完整数据（做食谱、算实际摄入）** —— 用 `scripts/import/import_usda_full.py`
单独建 `usda_full.db`（2.6 GB），含品牌食品、条码、配料表、每份份量，
并物化 `food_macro` 宽表。详见 [`docs/USDA_FULL.md`](../../docs/USDA_FULL.md)。

```bash
curl -O https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_csv_2026-10-29.zip
unzip FoodData_Central_csv_2026-10-29.zip -d usda/
python3 scripts/import/import_usda_full.py usda/FoodData_Central_csv_2026-10-29 usda_full.db
python3 scripts/import/build_usda_views.py usda_full.db
```

**C. 想把原始包切片入库**（可选，约 460 MB）：

```bash
python3 tools/split_usda.py usda/FoodData_Central_csv_2026-10-29 data/usda
# 生成 data/usda/<表名>/<表名>.gz.partNNN，官方 MD5SUMS.txt 一并放入
python3 tools/split_usda.py restore data/usda usda   # 还原
```

## 数据来源与授权

USDA FoodData Central — 美国农业部，公共领域数据。
