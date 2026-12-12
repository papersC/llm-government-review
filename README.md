# LLMs in Government: a PRISMA 2020 systematic review (code and data)

Code and data for the manuscript **"Large Language Models in Government: A PRISMA 2020 Systematic Review of Use Cases, Deployment Patterns, Evidence, and Governance, with Implications for the UAE and Dubai"** by Khaled Almi'ani (Higher Colleges of Technology, Fujairah, UAE; kalmiani@hct.ac.ae).
Target journal: *Government Information Quarterly* (Elsevier). Manuscript status: prepared for submission (not yet published).

## What is here
- `scripts/` retrieval (OpenAlex, Semantic Scholar, Crossref x2, arXiv), screening, eligibility/extraction, statistics and figures, BibTeX generation.
- `data/raw/` raw API outputs and search logs (searches run 11 Dec 2026).
- `data/records_all_identified.csv` all 23,423 identified records; `data/screening_titleabstract.csv` 436 screened records with every decision and `final_status`; `data/eligibility_decisions.csv`; `data/manual_review_*.csv` manual re-reading of the 171 candidates (39 exclusions with reason codes G1-G5); `data/extraction_sheet.csv` the **132 included studies** with codes, MMAT-style scores and verified links.
- `data/prisma_counts_stage1.json`, `prisma_counts_stage2.json`, `descriptive_stats.json` PRISMA counts and statistics.
- `tex/` manuscript source (`main.tex`, bibliography, figures, highlights, cover letter); `main.pdf` compiled manuscript.

## PRISMA counts
23,423 identified -> 22,006 removed by title rule/date, 981 duplicates -> 436 screened -> 192 excluded -> 244 assessed -> 73 excluded -> 171 candidates -> 39 excluded on manual re-reading -> **132 included**.

## Reproduce
```
pip install -r requirements.txt
python3 scripts/02_screen.py && python3 scripts/03_eligibility_extract.py && python3 scripts/04_stats_figs.py && python3 scripts/05_bib.py
```
Run from the repository root. Re-running `01_retrieve.py` / `01b_crossref_sharp.py` queries live indexes and will return different records; the saved raw files reproduce all reported counts.

## Transparency note
Title/abstract screening was performed by a single screener using rule-assisted decisions plus a manual check of every candidate. An independent dual-screener audit is recommended and planned but has not been done. Coding of use cases, risks, deployment and region is keyword-assisted and abstract-based.

## Licence
MIT (see `LICENSE`). Third-party records remain subject to their publishers' terms.
