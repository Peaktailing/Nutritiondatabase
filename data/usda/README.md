# USDA FoodData Central 原始数据（占位目录）

本目录用于存放 **USDA FoodData Central 2026-04-30 完整 CSV 包**的分片，**当前为空**。

## 为什么是空的

USDA 原始包约 3.1 GB，最大单文件 `food_nutrient.csv` 有 1709 MB，超过 GitHub 单文件 100 MB 硬限制。历史上曾计划 gzip 后按 90 MB 切片存入本目录（约 460 MB / 37 片），但**这些分片从未真正入库**。

> 需要注意：**这不影响成品库**。整合后的 USDA 数据早已进入 `data/nutrition_data.sql.gz`——`norm_food` 表中 `source='USDA'` 的 13,694 条记录，以及 `foundation_food` / `sr_legacy_food` / `food_category` / `nutrient` / `food_nutrient` 等核心表，均可直接查询。本目录只关系到「从零重跑整条重建管线」。

## 如何补齐（需要完整重建时）

到 USDA 官网下载原始包并解压：

```bash
curl -O https://fdc.nal.usda.gov/download-datasets/FoodData_Central_csv_2026-04-30.zip
unzip FoodData_Central_csv_2026-04-30.zip -d usda/
# 期望得到 usda/FoodData_Central_csv_2026-04-30/*.csv
```

然后 `bash tools/rebuild_all.sh` 会检测到 `usda/FoodData_Central_csv_2026-04-30` 已存在并直接导入，无需本目录的分片。

若要将原始包分片入库（可选，约 460 MB）：

```bash
python3 tools/split_usda.py usda/FoodData_Central_csv_2026-04-30 data/usda
# 生成 data/usda/<表名>/<表名>.gz.partNNN，并把官方 MD5SUMS.txt 放到 data/usda/
# 之后可用 python3 tools/split_usda.py restore data/usda usda 还原
```

## 数据来源与授权

USDA FoodData Central — 美国农业部，公共领域数据。
