# Security policy

## Scope

This is a static site with no server-side code, no user accounts and nopayment
processing. The contacts page lists a phone number, email and Telegram
channel. No credentials or secrets are stored in the repository.

## Reporting

Email x.element@bk.ru with a description and, if relevant, the affected URL.
Do not include secrets in the report. We will acknowledge within seven days.

## What we treat as a vulnerability

- A pickup-point address that sends customers to a wrong or private location.
- Exposure of seller credentials in the repository or on a page.
- A script that silently replaces verified data with hardcoded guesses.
- An injected script or external tag that was not part of the build.

## Build-time checks

`tools/build_all.py` runs check_nap, check_links, check_pickup_pages and
seo_check. A commit that fails these gates is not deployed.

## Data provenance

Pickup addresses come from OpenStreetMap and carry `osm` links. Addresses can
change; the site states that the exact point is confirmed when the order is
placed. This is a deliberate trust signal, not a hidden disclaimer.
