# 原始数据说明

本目录存放各国**原始数据文件**，按国家/地区分子目录，用于追溯与重算。整合后的成品库见 `data/nutrition_data.sql.gz`。

## 目录结构

```
data/
├── nutrition_data.sql.gz      ★ 整合成品库（58 MB 解压后可查询，见 README 快速开始）
├── usda/                      USDA FoodData Central 2026-04-30
│   └── README.md              占位说明（原始分片未入库，数据已在成品库中）
├── china/                     中国食物成分表 + DRIs 2023 + GI 附录
├── china-ocr/                 中国第6版 OCR 抽取成果（含 USDA 兼容版）
├── international/             国际原始数据，按国家/地区分目录：
│   ├── france/                法国 CIQUAL 2025
│   ├── uk/                    英国 CoFID 2021
│   ├── japan/                 日本 MEXT 2020（成分表 + 氨基酸）
│   ├── wafct/                 FAO/INFOODS 西非食物成分表 2019
│   ├── indonesia/             印尼 TKPI 2017 + 名称补全表
│   └── asean/                 东盟 FCD 2014（原始解析 + 清洗版 + PDF 坐标产物）
└── cross_db_match.csv         跨库比对结果
```

每个脚本读取的数据文件路径都对应上面的分国目录；重建入口为 `bash tools/rebuild_all.sh`。

## USDA 原始数据

**当前状态**：`data/usda/` 只有说明文件，没有原始分片。USDA 数据**已整合进成品库**（`norm_food` 中 `source='USDA'` 的 13,694 条，及 `foundation_food` / `sr_legacy_food` / `food_nutrient` 等核心表），可正常查询，详见 `data/usda/README.md`。

**为什么没有分片**：GitHub 单文件硬限制 100 MB，而 USDA 最大的 `food_nutrient.csv` 有 1709 MB（gzip 后约 220 MB，仍超限）。因此设计了按 90 MB 切片存入 `<表名>/<表名>.gz.partNNN` 的方案，但分片从未真正上传。

**如何从零重建 USDA 部分**：

```bash
# 方式一：直接从 USDA 官网下载（推荐）
curl -O https://fdc.nal.usda.gov/download-datasets/FoodData_Central_csv_2026-04-30.zip
unzip FoodData_Central_csv_2026-04-30.zip -d usda/
# 得到 usda/FoodData_Central_csv_2026-04-30/*.csv 后，rebuild_all.sh 会自动识别

# 方式二：若日后分片入库，可用 tools/split_usda.py 还原
python3 tools/split_usda.py restore data/usda ./usda
# 切片按文件名 *.part000 / *.part001 ... 字典序拼接即为正确顺序
```

## 国际数据（按国家分目录）

| 文件 | 所在目录 | 来源 | 格式 |
|------|---------|------|------|
| `fr_ciqual_2025.xlsx` | `international/france/` | 法国 CIQUAL 2025（ANSES 官方英文版） | xlsx |
| `uk_cofid_2021.xlsx` | `international/uk/` | 英国 CoFID 2021（McCance & Widdowson's 第7版） | xlsx |
| `jp_mext_2020_ch2.xlsx` | `international/japan/` | 日本食品標準成分表 2020 八訂 第2章 | xlsx |
| `jp_mext_2020_amino1.xlsx` | `international/japan/` | 同上·氨基酸成分 | xlsx |
| `fao_wafct_2019.xlsx` | `international/wafct/` | FAO/INFOODS 西非食物成分表 2019 | xlsx |
| `id_tkpi_2017.csv` | `international/indonesia/` | 印尼 TKPI 2017（Kemenkes） | csv |
| `id_tkpi_2017_names.csv` | `international/indonesia/` | 印尼名称补全表 | csv |
| `asean_fcd_2014.csv` | `international/asean/` | 东盟食物成分数据库 2014（原始解析） | csv |
| `asean_fcd_2014_clean.csv` | `international/asean/` | 同上·清洗版（导入脚本使用） | csv |
| `asean_p35.xml` | `international/asean/` | 东盟 PDF 坐标法解析产物 | xml |

## 中国数据

| 文件 | 所在目录 | 说明 |
|------|---------|------|
| `food_composition_full.csv` | `china/` | 中国食物成分表（标准版 第6版），1677 条食物 |
| `dri_2023.csv` | `china/` | 中国居民膳食营养素参考摄入量（2023版），277 行 |
| `glycemic_index_of_foods.json` | `china/` | 中国食物血糖生成指数（第6版附录），259 条 |
| `README.md` | `china/` | 中国数据字段说明 |
| `中国食物成分表.db` | `china-ocr/` | 两册扫描版 OCR 抽取成果（主库） |
| `中国食物成分表_USDA兼容版.db` | `china-ocr/` | USDA 命名 + 单位换算版本 |

## 数据来源与授权

- **USDA** — 美国农业部公共领域数据
- **CIQUAL** — 法国 ANSES
- **CoFID** — 英国 McCance & Widdowson's
- **MEXT** — 日本文部科学省
- **WAFCT** — FAO/WHO 西非食物成分表
- **TKPI** — 印尼卫生部（Kemenkes）
- **ASEAN FCD** — 东盟食物成分数据库
- **中国食物成分表 / DRIs / GI** — 公开出版物内容

各数据集版权归原发布机构所有。本仓库仅做结构化整理，**数值未作修改**。
