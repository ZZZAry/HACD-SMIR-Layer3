# HACD-SMIR research data

[Data dictionary and reproduction guide](GUIDE.md) · [Summary tables and charts](summary_tables.zip) · [Interactive map](https://zzzary.github.io/HACD-SMIR-Layer3/)

Join [1,297 case records](cases.csv) to [1,809 case–comment links](case_comment_links.csv) by `case_key`. See the [bilingual classification key](classification.csv) and [STM weights](stm_weights.csv). The [policy index](policy_index.csv) and [governance index](governance_index.csv) point to institutional sources.

From the repository root, run `python3 research/analyze.py` to validate the data and generate aggregate tables. The guide distinguishes public calculations from analyses needing restricted inputs.
