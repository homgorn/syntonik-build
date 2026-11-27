# Changelog

All notable changes to this project are recorded here. Format follows
Keep a Changelog; versions follow calendar dates.

## [2026-11-27]

### Added

- Answer-First factual blocks on all 306 pages: a 150–300 character answer
  under `<h1>`, a facts table, a definition list and authoritative source links.
- `tools/check_answer.py` and `tools/check_nap.py` verification gates.
- Naming decision with measured keyword frequencies and entity triples
  (`wiki/naming-decision.md`).
- README in English and Russian for both repositories.

## [2026-10-12]

### Changed

- Replaced three gas-station "pickup points" with verified CDEK parcel points.
- Expanded `/gde-kupit/` from 3 to 30 cities with two addresses each.
- Added KIT terminals only in three cities where they were confirmed.
- Fixed Russian case of city names in 30 landing pages («в Самаре», not
  «в Самара»).
- Replaced `LocalBusiness` markup pointing at a third-party parcel point with
  honest `Organization` and `FAQPage` markup.
- Added all 30 cities to `llms.txt`.

### Verified

- 306 pages, 12,364 links checked, 0 broken, 0 SEO errors.
- Desktop and mobile screenshots of pickup pages.
