# Contributing

This is a production content repository. Two rules matter more than style.

**Never delete a file without double confirmation from the owner.** If a
script is no longer used, add it to `.gitignore` instead — the file stays on
disk. This applies to every agent working here.

**Never invent a fact.** Pickup addresses must come from a source that can be
checked: OpenStreetMap with an `osm` link, or an official carrier list. A
freight carrier is not a retail parcel point. If a city has no verified
address, say so on the page instead of filling the slot with a guess.

## Before changing the site

1. Edit data or generators, not generated HTML. Addresses live in
   `site/data/locations.json` and are rebuilt by `tools/build_locations.py`
   from `research/pickup-points.json` in the build repository.
2. Run `python tools/build_all.py` from the build repository.
3. All gates must pass: check_answer, check_nap, check_pickup_pages,
   check_links, seo_check. Zero errors and zero warnings.
4. Commit both repositories: generated site here, scripts in `syntonik-build`.

## Changing contacts or the domain

Edit `site/data/contacts.json`, then rebuild. Do not hand-edit telephones or
canonical tags in HTML — the build writes them in 600+ places.

## Reporting a problem

Open an issue with the page URL, what you saw and what you expected. For a
wrong pickup address, include the OpenStreetMap object you believe is correct.
