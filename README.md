# Human–AI Conflicts in Context
### HACD-SMIR · Layer 3 public discussion map and database

[Explore the map](https://zzzary.github.io/HACD-SMIR-Layer3/) · [Download the SQLite database](https://github.com/ZZZAry/HACD-SMIR-Layer3/raw/refs/heads/main/layer3.sqlite.gz) · [Download the offline map and data](https://github.com/ZZZAry/HACD-SMIR-Layer3/archive/refs/heads/main.zip)

Explore the broader public discussion surrounding human–AI conflicts across six social platforms. This release covers **259,226 de-identified records**, **345,373 record–topic links**, **eight STM event topics** and **135 named discussion points**. It covers the outer layer of the project. The case corpus and the case-specific comment collection are separate layers.

## Explore

1. Choose a platform or a group. Chinese-world pools Zhihu, Weibo and Bilibili. English-world pools Reddit, YouTube and Hacker News. Groups reflect platform membership.
2. Choose a topic and a discussion point. Compare the share and stance breakdown in the table. For example, select T1 and “Retraining and adapting at work” to compare all six platforms.
3. Select a colored pin or a record. Follow the de-identified source group, parent and replies where available. Switch **Browse** to **All records** for the entire filtered set, including records without stance scores.

The initial 60 examples are ten ranked samples per platform. Each platform uses its own archived metric. Absolute engagement counts are withheld. The reader and database retain all records. The map shows a spaced subset of scored pins for legibility. Split pins indicate different stance labels. Zoom in to reveal more nearby pins.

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

Example query showing the leading named discussion points in T7 for each platform, including the denominator used for negative stance.

```sql
SELECT platform, point, COUNT(*) AS links, COUNT(stance) AS scored,
       ROUND(100.0 * SUM(stance = 'Negative') / NULLIF(COUNT(stance), 0), 1) AS negative_pct
FROM annotations
WHERE topic_id = 'T7' AND is_named = 1
GROUP BY platform, point
ORDER BY platform, links DESC;
```

| Table or view | Contents |
|:--|:--|
| `records` | Release ID, platform, record type, normalized map coordinates, reference flag, optional source and parent ID, external-parent flag. |
| `links` | One row per record–topic link, point ID, stance and evidence type. A missing stance is SQL NULL. |
| `topics`, `points` | Eight event topics, 135 substantive points and three residual labels per topic. Use `is_named=1` for the 135 points. |
| `sources` | 9,003 de-identified source groups covering 151,745 records. The source type is retained. |
| `sample_ranks`, `sample_reviews` | Within-platform ranks, metric names and additional record-level stance readings for reviewed examples. |
| `annotations` | Joined view of platforms, records, topics, points, stance and evidence for querying. |

A record can link to more than one topic. A point's share uses all topic links in the selected scope, including residual labels. Stance percentages use the links with a stance for that point. Group percentages use pooled counts. The overview also uses comment-level reviews for 15 examples. These do not change topic-level percentages. The rebuild checks all 954 platform/label combinations against the source map totals and validates database integrity.

The original map places 3,345 reference texts with t-SNE. Positions for 255,881 further records interpolate the coordinates of eight neighboring reference texts using multilingual E5-small similarities. Background regions are visual guides. The stored links determine topic membership. Stance labels describe scored passages in this collection. They do not establish the views of a platform's population.

## Privacy and offline reading

The release omits comment bodies, quotes, post titles, accounts, native identifiers, source links and exact engagement metrics. New R and S identifiers connect records within this release. Of the reply relationships, 9,051 point to a record in the database. Another 11,489 only flag an external parent. Please respect participants' privacy and avoid attempts to identify individuals.

Unzip the offline package and open **index.html** directly in a modern desktop browser. Keep all files together. The map works without private text. Authorized holders of the matching original archive can use **Connect local text** in the offline copy to select the **Full corpus map files** directory. The reader validates each selected batch against a SHA-256 digest before parsing its JSON, only as needed. It never executes the selected files. Disconnect or reload to clear the local view. The hosted edition has no active text importer. No private archive is included.

## 中文说明

[在线地图](https://zzzary.github.io/HACD-SMIR-Layer3/) · [下载数据库](https://github.com/ZZZAry/HACD-SMIR-Layer3/raw/refs/heads/main/layer3.sqlite.gz) · [下载完整离线版](https://github.com/ZZZAry/HACD-SMIR-Layer3/archive/refs/heads/main.zip)

本仓库公开 HACD-SMIR 第三层的全部 **259,226 条去标识化分析记录**。同一条记录可以属于多个主题，共有 **345,373 条主题关联**，其中 **156,523 条**有态度评分。可按六个平台、中英文平台组、八个 STM 事件主题及 135 个具体讨论点筛选，查看态度分布及帖子与回复的关联。默认每个平台展示十条排名样本，选择 **Browse → All records** 可浏览全部匹配记录。地图仅绘制有态度标记的部分记录，放大可查看更多。

公开文件不含评论原文、账号、原始编号、帖子标题和来源链接。数据库解压后可用 SQLite 查询。离线地图解压后打开 **index.html** 即可使用。持有配套原始数据的研究者可在本地选择 **Connect local text**，载入 **Full corpus map files** 目录。内容只在本机读取，刷新或断开连接后清除。

## License and attribution

- Software and documentation — [MIT](LICENSE).
- Project-owned analytical data and annotations — [CC BY 4.0](DATA-LICENSE.md).

Suggested credit: HACD-SMIR contributors (2026). *Human–AI Conflicts in Context: A Bilingual Dataset of Cases and Public Discourse*. Layer 3 public discussion map and de-identified database. https://github.com/ZZZAry/HACD-SMIR-Layer3
