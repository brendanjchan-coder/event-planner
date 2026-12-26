# Event planner
RSVP and pot luck pages for any gathering (GitHub Pages + Google Apps Script + one Google Sheet per event).

    events/<date>-<name>/   one folder per event: config.json, index.html, Code.gs
    templates/              the page and backend every event is generated from
    planner.py              new / build / check
    health.py               daily live check (run by GitHub Actions; GitHub emails you if it fails)
    skills/event-planner/   instructions for Claude

## New event
    python3 planner.py new "Easter Lunch" 2027-03-28 "12pm to 4pm" --where "Address" --guests "Ann, Bob"
Then create its sheet and web app (see skills/event-planner/SKILL.md), put `sheet_id` and `api_url`
in config.json, run `python3 planner.py build` and `python3 planner.py check`, and push.

The old `superfriendsgiving` repo only holds redirects, so earlier links keep working. Do not delete it.

## Rules that protect RSVPs
1. One sheet per event. Never delete or recreate the sheet of a live event.
2. A date change is a config edit plus a new version of the same deployment. Never a new sheet.
3. The backend never clears the sheet. Every change is also written to its History tab.
4. Every RSVP is emailed to the host ("[RSVP backup]"). Keep those until the event is over.
5. Lost rows: run `restoreFromHistory` in the script editor, or use the sheet's version history.
   Lost sheet: check Drive's trash, then rebuild from the backup emails.

The guest, address and sheet-id details in this repo are public.
