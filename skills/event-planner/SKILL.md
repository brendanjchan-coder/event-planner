---
name: event-planner
description: Create or change an event in Brendan's event planner (RSVP and pot luck pages). Use when he gives a name, date and time for a new gathering, or moves an existing one.
---

# Event planner
Repo: brendanjchan-coder/event-planner. Read README.md first; its "Rules that protect RSVPs" are mandatory.

## New event
1. Get name, date, time, place and guest names. Ask only for what is missing.
2. `python3 planner.py new ...`
3. In the signed-in browser: create a sheet "<name> RSVPs"; put its id in config.json; `planner.py build`.
4. New Apps Script project "<name> RSVP", paste Code.gs, run `setup` once (Brendan clicks Authorise),
   Deploy > New deployment > Web app > Execute as Me, access Anyone. Put the /exec URL in config.json as api_url.
5. build, check, push. Verify the live page loads and `health.py` passes.
6. Offer a short link (tinyurl.com). Free links cannot be repointed, so only create it once the page URL is final.

## Moving an event
Edit date_iso (and time) in config.json and set "date_changed": true. build, check, push. Paste the new
Code.gs, then Deploy > Manage deployments > edit > New version. Keep the same deployment, sheet and links.
