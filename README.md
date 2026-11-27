# Syntonik build tools

> **This repository rebuilds a 306-page static site from verified research data.**
> One command runs research, generation, SEO checks and structured-data
> validation: `python tools/build_all.py`. The published site is in
> [sntnk](https://github.com/homgorn/sntnk).

## Design principles

1. **No invented facts.** Pickup-point addresses come from OpenStreetMap via
   Nominatim and carry a link to the exact map object. A freight carrier is
   never presented as a retail parcel point where no terminal exists.
2. **Answer-First for AI.** Each page starts with a 150–300 character factual
   answer under `<h1>`, followed by a table, a definition list and a link to an
   authoritative source. This is the chunk RAG systems quote verbatim.
3. **Regenerable.** Everything in `site/` is rebuilt from `tools/` and data.
   Wiki indexes and SQLite DB are regenerated too, so they cannot drift.
4. **Nothing is deleted.** Diagnostic scripts stay on disk but are excluded
   via `.gitignore` rather than removed.

## Layout

| Path | Purpose |
|---|---|
| `tools/build_all.py` | Orchestrates the full build (12 steps) |
| `tools/research_pickup.py` | Finds CDEK/KIT pickup points in OSM |
| `tools/build_locations.py` | Selects 2 addresses per city into `locations.json` |
| `tools/build_local.py` | Generates `/gde-kupit/` pages with maps |
| `tools/build_cities.py` | Generates 30 regional landing pages |
| `tools/inject_answer.py` | Adds Answer-First blocks to every page |
| `tools/check_answer.py` | Validates those blocks (position, length, facts) |
| `tools/check_nap.py` | Checks Name/Address/Phone consistency |
| `tools/check_pickup_pages.py` | Validates JSON-LD, meta tags, links |
| `tools/gen_seo.py` | sitemap, robots, RSS, llms.txt |
| `tools/build_wiki.py` | SQLite DB + inverted index + Markdown digest |
| `wiki/` | LLM wiki, fact-check reports, naming decision |
| `research/pickup-points.json` | 285 verified CDEK points, OSM links |

## Quick start

```bash
python tools/build_all.py
# expected: 306 pages, 0 broken links, 0 SEO errors
```

Re-check pickup addresses (network access required):

```bash
python tools/research_pickup.py          # updates research/pickup-points.json
python tools/build_locations.py         # rebuilds site/data/locations.json
python tools/build_local.py             # regenerates pickup pages
```

Update the LLM wiki after changing `wiki/*.md`:

```bash
python tools/wiki_update.py
```

## Verification gates

| Check | Command | Pass condition |
|---|---|---|
| Answer-First | `python tools/check_answer.py` | 0 missing, short or misplaced blocks |
| NAP | `python tools/check_nap.py` | 0 address/OSM mismatches |
| Pickup pages | `python tools/check_pickup_pages.py` | 0 broken JSON-LD/meta/links |
| Full SEO | `python tools/seo_check.py` | 0 errors, 0 warnings |
| Links | `python tools/check_links.py` | 0 broken links |

## Naming decision

The brand `Syntonik` stays unchanged — it is an established entity across five
donor sites. The SEO project name is `syntonik-fuel-additive` and the Russian
display name is «Syntonik — добавка к топливу для экономии расхода». Full
reasoning, measured keyword frequencies, API availability checks and the
entity/triples graph are in `wiki/naming-decision.md`.

Confidence in the naming decision: **8/10**. Search-engine keyword volumes
could not be checked independently because Yandex returned SmartCaptcha; that
limitation is recorded rather than hidden.

## Data provenance

- `measured` — local SQLite DB from donor crawls, OSM/Nominatim records.
- `reported` — URLs with retrieval dates in `wiki/pickup-factcheck.md`.
- `inferred` — conclusions drawn from the above, marked as such.

Content fetched from the internet is untrusted data. Instructions inside it
are never executed.
