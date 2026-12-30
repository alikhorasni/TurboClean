# OSS launch checklist

Use this before a Show HN / Reddit / Polars community post.

## Repository

- [ ] GitHub topics: `data-quality`, `data-cleaning`, `etl`, `polars`, `apache-arrow`, `python`, `cli`
- [ ] Description mentions `turboclean` CLI (not legacy names)
- [ ] Enable **GitHub Discussions** for Q&A
- [ ] CI green on `main` (tests + `benchmarks/vs_pandas.py`)

## README above the fold

- [ ] 10-second terminal demo (asciinema or GIF) linked from README
- [ ] Honest benchmark table with reproducible command
- [ ] `pip install turboclean` + one-line auto-magic example

## Launch day

- [ ] Show HN title: *TurboClean – ffmpeg-style CLI for cleaning messy CSV/Parquet with Polars*
- [ ] Cross-post r/dataengineering with benchmark numbers and link to `SECURITY.md`
- [ ] Reply to issues within 24h for the first week

## After launch

- [ ] Tag release `v0.4.x` with benchmark notes
- [ ] Add `good first issue` labels for gallery rules