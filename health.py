#!/usr/bin/env python3
"""Daily check that every live event's backend answers and shows the configured date."""
import datetime, json, sys, urllib.request
import planner

bad = 0
for slug, c in planner.configs().items():
    if c.get('archived') or not c.get('api_url'): continue
    if datetime.date.fromisoformat(c['date_iso']) < datetime.date.today(): continue
    try:
        req = urllib.request.Request(c['api_url'], json.dumps({'fn': 'boot', 'args': []}).encode(),
                                     {'Content-Type': 'text/plain;charset=utf-8'})
        r = json.load(urllib.request.urlopen(req, timeout=60))
        assert r.get('ok'), r.get('error')
        got = r['result']['event']['date']
        assert got == planner.long_date(c['date_iso']), f'live date is {got!r}'
        print('OK', slug, len(r['result']['all']), 'RSVPs')
    except Exception as e:
        print('FAIL', slug, e); bad = 1
sys.exit(bad)
