# Human–AI Conflicts in Context
**A Bilingual Dataset of Cases and Public Discourse**  
HACD-SMIR · [Research data and code](research/) · [Download all three layers](https://github.com/ZZZAry/HACD-SMIR-Layer3/archive/refs/heads/main.zip) · Layer 3 map [v1.0.0](https://github.com/ZZZAry/HACD-SMIR-Layer3/releases/tag/v1.0.0)

[**Open the interactive map ↗**](https://zzzary.github.io/HACD-SMIR-Layer3/) · [SQLite database](https://github.com/ZZZAry/HACD-SMIR-Layer3/releases/download/v1.0.0/layer3.sqlite.gz) · [Offline Layer 3 map and data](https://github.com/ZZZAry/HACD-SMIR-Layer3/releases/download/v1.0.0/HACD-SMIR-Layer3-v1.0.0.zip) · [中文说明](#中文说明)

Explore **259,226 de-identified records** from six social media platforms. Select one of eight event topics, compare **135 discussion points**, and see which comments received positive, negative or neutral stance labels.

[![Public map showing eight event topics, stance markers, platform filters and a de-identified record browser](./hacd-layer3-map-v1.jpg)](https://zzzary.github.io/HACD-SMIR-Layer3/)

*Open the map by clicking the preview. Pale regions guide navigation. The color of a pin indicates the stance assigned to a passage.*

## About the paper

*Human–AI Conflicts in Context: A Bilingual Dataset of Cases and Public Discourse* studies the relationship between the issues raised in legal disputes and the concerns people express online. A dispute over training data, for example, can prompt questions about permission to copy a work, credit for its creator and the source material behind a particular image.

The study connects three layers. **Case records** describe a conflict and its participants. **Case-specific discussions** capture responses to a particular event. **Broader discussions** show which concerns recur across events. Eight expert-coded legal categories describe the nature of the disputes. Structural Topic Modeling (STM) identifies eight event topics in the case descriptions. The paper uses these perspectives to compare the cases with public discussions across platforms, language groups and time.

## Three layers of research data

| Collection | Coverage | Files |
|---|---|---|
| 1 · Conflict cases | 1,297 de-identified case records, including 102 additional Chinese-language entries | [Cases](research/cases.csv) · [Legal and STM codes](research/classification.csv) · [Topic weights](research/stm_weights.csv) |
| 2 · Case-specific discussions | 1,809 links between 101 case records and 1,719 distinct comments | [Links and review status](research/case_comment_links.csv) · [Discussion points](research/case_discussion_points.csv) |
| 3 · Broader discussions | 259,226 records and 345,373 topic links across six platforms | [Interactive map](https://zzzary.github.io/HACD-SMIR-Layer3/) · [SQLite](layer3.sqlite.gz) |
| Institutional context | 21 policy documents and 553 AI governance records | [Policy index](research/policy_index.csv) · [Governance index](research/governance_index.csv) |

Join layers 1 and 2 on `case_key`. Layer 2 includes 297 manually reviewed links, 1,332 thread candidates and 180 broader candidates. Compare with Layer 3 by topic or platform. Comment keys are scoped to their own layer. The public package excludes all original social text, the 2,094,788-row source corpus and private identifier mappings.

Run `python3 research/analyze.py` from the repository root to check the joins and calculate tables. The [reproduction guide](research/GUIDE.md) explains the [analysis code](research/), [summary tables and charts](research/summary_tables.zip), and which steps require restricted inputs. The original Section 5 modeling panel and balanced embedding sample are unavailable here. The v1.0.0 download contains Layer 3 only.

### One finding you can explore

Training data and copyright (T7) accounted for similar shares of all topic links on Weibo and Bilibili. The leading discussion point differed. On Weibo, two-thirds of T7 links concerned copying and attribution. On Bilibili, the largest share concerned original works and source material.

| Measure | Weibo | Bilibili |
|:--|--:|--:|
| T7 / all platform topic links | 521 / 2,022 (25.8%) | 32,461 / 121,087 (26.8%) |
| [Copying and attribution](https://zzzary.github.io/HACD-SMIR-Layer3/#topic=7&point=copyright-copying-and-attribution) / T7 | **347 / 521 (66.6%)** | 3,552 / 32,461 (10.9%) |
| [Original works and source material](https://zzzary.github.io/HACD-SMIR-Layer3/#topic=7&point=original-works-and-source-material) / T7 | 51 / 521 (9.8%) | **8,201 / 32,461 (25.3%)** |

Select a discussion point in the table to open the six-platform comparison. The **Scored** column shows the denominator for the three stance percentages.

## Explore the map

1. **Choose a platform or group.** Chinese-world pools Zhihu, Weibo and Bilibili. English-world pools Reddit, YouTube and Hacker News. These groups refer to platforms, not the nationality of individual users.
2. **Select a topic and discussion point.** Try [retraining and adapting at work](https://zzzary.github.io/HACD-SMIR-Layer3/#topic=1&point=retraining-and-adapting-at-work). Compare discussion volume and stance across platforms.
3. **Follow a record.** Select a pin or a record to see connected sources, parent comments and replies where available. Choose **Browse → All records** to include records without stance scores.

The initial list contains ten ranked samples per platform. Each platform uses its own archived metric. Absolute engagement counts are withheld. The map displays a spaced subset of scored pins for legibility. Split pins indicate different stance labels. Zoom in to reveal more nearby pins.

## Layer 3 data coverage

| Platform | Records | Topic links | Links with stance |
|:--|--:|--:|--:|
| Reddit | 107,481 | 132,667 | 100,030 |
| YouTube | 50,486 | 55,915 | 35,092 |
| Hacker News | 1,694 | 1,938 | 1,500 |
| Zhihu | 12,091 | 31,744 | 3,068 |
| Weibo | 1,540 | 2,022 | 1,684 |
| Bilibili | 85,934 | 121,087 | 15,149 |
| **Total** | **259,226** | **345,373** | **156,523** |

## Use the database

Decompress `layer3.sqlite.gz` with a gzip utility, then open `layer3.sqlite` with SQLite. With Python 3.9+ you can also rebuild it from the public browser data files. No packages, credentials, remote APIs or private content are required.

```sh
# Optional rebuild from the four public data files
python3 build_database.py
# Extract the database without overwriting an existing copy
python3 -c "import gzip, shutil; shutil.copyfileobj(gzip.open('layer3.sqlite.gz','rb'),open('layer3.sqlite','xb'))"
```

The query below reproduces the T7 comparison. It counts all T7 links before selecting individual discussion points. Negative stance uses only the scored links for the selected point.

```sql
WITH t7 AS (
    SELECT platform, point, stance, is_named,
           COUNT(*) OVER (PARTITION BY platform) AS topic_links
    FROM annotations
    WHERE topic_id = 'T7'
)
SELECT platform, point, COUNT(*) AS point_links,
       ROUND(100.0 * COUNT(*) / topic_links, 1) AS share_of_t7_pct,
       COUNT(stance) AS scored,
       ROUND(100.0 * SUM(stance = 'Negative') / NULLIF(COUNT(stance), 0), 1) AS negative_pct
FROM t7
WHERE is_named = 1 AND platform IN ('Weibo', 'Bilibili')
  AND point IN ('Copyright, copying and attribution', 'Original works and source material')
GROUP BY platform, point, topic_links
ORDER BY platform, point_links DESC;
```

| Table or view | Contents |
|:--|:--|
| `records` | Release ID, platform, record type, normalized map coordinates, reference flag, optional source and parent ID, external-parent flag. |
| `links` | One row per record–topic link, point ID, stance and evidence type. A missing stance is SQL NULL. |
| `topics`, `points` | Eight event topics, 135 substantive points and three residual labels per topic. Use `is_named=1` for the 135 points. |
| `sources` | 9,003 de-identified source groups covering 151,745 records. The source type is retained. |
| `sample_ranks`, `sample_reviews` | Within-platform ranks, metric names and additional record-level stance readings for reviewed examples. |
| `annotations` | Joined view of platforms, records, topics, points, stance and evidence for querying. |

**Counting rules.** A record can link to more than one topic. A point's share uses all topic links in the selected scope, including residual labels. Stance percentages use the links with a stance for that point. Group percentages use pooled counts. The overview also uses comment-level reviews for 15 examples. These do not change topic-level percentages. The rebuild checks all 954 platform/label combinations against the source map totals and validates database integrity.

**Map coordinates.** The original map places 3,345 reference texts with t-SNE. Positions for 255,881 further records interpolate the coordinates of eight neighboring reference texts using multilingual E5-small similarities. Background regions are visual guides. The stored links determine topic membership. Stance labels describe scored passages in this collection. They do not establish the views of a platform's population.

## Privacy and offline reading

The social media release omits comment bodies, quotes, post titles, accounts, native identifiers, source links and exact engagement metrics. New R and S identifiers connect records within this release. Of the reply relationships, 9,051 point to a record in the database. Another 11,489 only flag an external parent. Please respect participants' privacy and avoid attempts to identify individuals.

Unzip the offline package and open **index.html** directly in a modern desktop browser. Keep all files together. The map works without private text. Authorized holders of the matching original archive can use **Connect local text** in the offline copy to select the **Full corpus map files** directory. The reader validates each selected batch against a SHA-256 digest before parsing its JSON, only as needed. It never executes the selected files. Disconnect or reload to clear the local view. The hosted edition has no active text importer. No private archive is included.

## 中文说明

[打开交互地图](https://zzzary.github.io/HACD-SMIR-Layer3/) · [下载数据库](https://github.com/ZZZAry/HACD-SMIR-Layer3/releases/download/v1.0.0/layer3.sqlite.gz) · [下载第三层离线地图](https://github.com/ZZZAry/HACD-SMIR-Layer3/releases/download/v1.0.0/HACD-SMIR-Layer3-v1.0.0.zip)

**论文介绍**　《Human–AI Conflicts in Context: A Bilingual Dataset of Cases and Public Discourse》研究法律记录中的人机冲突与公众讨论之间的关系。研究将案件、针对案件的评论和同类话题的广泛讨论分为三层。法律专家标注的八类争议说明案件涉及哪些法律问题，结构主题模型（STM）从案情文本中识别出八个事件主题。论文进一步比较不同平台、语言组和时间段中的讨论重点与公众态度。

**三层研究数据**　[下载当前仓库](https://github.com/ZZZAry/HACD-SMIR-Layer3/archive/refs/heads/main.zip)后可查看第一层 1,297 条脱敏案件记录和第二层 1,809 条案件与评论关联。第二层涉及 101 个案件编号和 1,719 条不同评论，保留核验状态，使用 `case_key` 连接案件。另附法律八类与 STM 八主题对照、逐案主题权重、21 份政策文件和 553 条治理资料索引。[数据字典和复现说明](research/GUIDE.md)区分了可以直接重算的分析与需要本地资料的步骤。公开文件不含 2,094,788 条原始社交媒体记录、评论原文和身份对应表。

**第三层交互地图**　v1.0.0 包含第三层全部 **259,226 条去标识化记录**。一条记录可以关联多个主题，共有 **345,373 条主题关联**，其中 **156,523 条**有态度评分。地图支持按六个平台、中英文平台组、八个主题和 135 个讨论点筛选。初始列表每个平台展示十条样本，选择 **Browse → All records** 可浏览全部匹配记录。

**一个例子**　训练数据与版权占微博全部主题关联的 25.8%，在 B 站占 26.8%。只看这一主题，微博的讨论最集中于[复制与署名](https://zzzary.github.io/HACD-SMIR-Layer3/#topic=7&point=copyright-copying-and-attribution)，占 66.6%。B 站讨论最多的是[原作与素材来源](https://zzzary.github.io/HACD-SMIR-Layer3/#topic=7&point=original-works-and-source-material)，占 25.3%。两个平台对同一主题的关注度接近，具体讨论的问题却不同。

**第三层离线使用**　数据库解压后可用 SQLite 查询。离线包解压后直接打开 `index.html`。公开版不含原文、账号、平台原始编号、帖子标题或来源链接。持有配套原始资料的研究者可在离线版选择 **Connect local text**，载入 `Full corpus map files` 目录。原文只在本机读取，刷新或断开连接后清除。

## License and attribution

- Software and documentation — [MIT](LICENSE).
- Project-owned analytical data and annotations — [CC BY 4.0](DATA-LICENSE.md).

**Suggested dataset citation**

HACD-SMIR contributors (2026). *Human–AI Conflicts in Context: A Bilingual Dataset of Cases and Public Discourse*. [Three-layer research data and code](https://github.com/ZZZAry/HACD-SMIR-Layer3). Include the commit hash used for the analysis.

**Original Layer 3 release**

HACD-SMIR contributors (2026). *Human–AI Conflicts in Context: A Bilingual Dataset of Cases and Public Discourse*. Layer 3 public discussion map and de-identified database, [version 1.0.0](https://github.com/ZZZAry/HACD-SMIR-Layer3/releases/tag/v1.0.0).
