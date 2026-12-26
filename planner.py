#!/usr/bin/env python3
"""Event planner. Each event lives in events/<date>-<name>/.

  python3 planner.py new "Easter Lunch" 2027-03-28 "12pm to 4pm" --where "..." --guests "Ann, Bob"
  python3 planner.py build [slug]     regenerate index.html and Code.gs from config.json
  python3 planner.py check            validate all events (run before every push)

To change a date: edit date_iso in config.json, run build and check, push, then redeploy Code.gs
as a NEW VERSION of the SAME deployment. RSVPs live in the sheet and are not touched.
"""
import argparse, datetime, glob, html, json, os, re, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
ADMIN = 'brendanjchan@gmail.com'

def long_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d:%A} {d.day} {d:%B %Y}"

def configs():
    return {os.path.basename(os.path.dirname(p)): json.load(open(p))
            for p in sorted(glob.glob(os.path.join(ROOT, 'events/*/config.json')))}

def render(slug, cfg):
    """Return (index.html, Code.gs) for one event."""
    name, label = cfg['name'], cfg.get('guest_label', 'name')
    date = long_date(cfg['date_iso'])
    event = {'date': date, 'time': cfg['time'], 'where': cfg['where']}
    js = lambda v: json.dumps(v, ensure_ascii=False).replace('</', '<\\/')
    invite = cfg.get('invite') or "You're invited. Let us know if you're coming and what you'll bring."
    js_name = js(name)[1:-1].replace('`', '\\`').replace('${', '\\${')
    extra_css = '' if cfg.get('kids', True) else '  div:has(> label + .stepper[data-for="kids"]), #kidAgesWrap { display: none !important; }'
    sheet = cfg.get('sheet_id') or 'PASTE_SHEET_ID'

    p = open(os.path.join(ROOT, 'templates/index.template.html')).read()
    for a, b in [('__NAME_HTML__', cfg.get('name_html') or html.escape(name)), ('__NAME_JS__', js_name),
                 ('__NAME__', html.escape(name)), ('__EMOJI__', cfg.get('emoji', '🎉')),
                 ('__EYEBROW__', html.escape(cfg.get('eyebrow', 'Pot luck'))), ('__API_URL__', cfg.get('api_url', '')),
                 ('__INVITE__', html.escape(invite, quote=False)), ('__EXTRA_CSS__', extra_css), ('__SLUG__', slug),
                 ('__SHEET_ID__', sheet), ('__NOTICE_HIDDEN__', '' if cfg.get('notice') else ' hidden'),
                 ('__EVENT__', js(event))]:
        p = p.replace(a, b)
    if label == 'name':
        for a, b in [('Your family', 'Your name'), ('Choose your family…', 'Choose your name…'),
                     ('Please choose your family from the list.', 'Please choose your name from the list.'),
                     ('Please choose your family', 'Please choose your name'),
                     ('Choose your family, add your email', 'Choose your name, add your email'),
                     ('Everything each family entered.', 'Everything each guest entered.'),
                     (' have already RSVP’d.', ' has already RSVP’d.'),
                     ('<th>Family</th>', '<th>Name</th>'), ('families replied', 'replied'),
                     ("[yes.length, 'households']", "[yes.length, 'coming']")]:
            p = p.replace(a, b)

    c = open(os.path.join(ROOT, 'templates/Code.template.gs')).read()
    guests = '[\n  ' + ',\n  '.join(js(g) for g in cfg['guests']) + '\n]'
    for a, b in [('__NAME__', name.replace('\\', '').replace("'", '’')), ('__SHEET_ID__', sheet),
                 ('__ADMINS__', js(cfg['admins'])), ('__EVENT__', js(event)), ('__GUESTS__', guests)]:
        c = c.replace(a, b)
    if label == 'name':
        c = c.replace('choose your family from the list', 'choose your name from the list')
        c = c.replace("household + ' have already RSVP", "household + ' has already RSVP")
    return p, c

def build(only=None):
    for slug, cfg in configs().items():
        if cfg.get('archived') or (only and slug != only): continue
        page, code = render(slug, cfg)
        d = os.path.join(ROOT, 'events', slug)
        open(os.path.join(d, 'index.html'), 'w').write(page)
        open(os.path.join(d, 'Code.gs'), 'w').write(code)
        print('built', slug)

def check():
    errors, used = [], {}
    for slug, cfg in configs().items():
        err = lambda m: errors.append(f'{slug}: {m}')
        if cfg.get('slug') != slug: err('slug does not match folder name')
        if not slug.startswith(cfg.get('date_iso', '?')) and not cfg.get('date_changed'):
            err('folder date differs from date_iso (set "date_changed": true if the event moved)')
        for key in ('sheet_id', 'api_url'):
            v = cfg.get(key)
            if v and v in used: err(f'{key} is shared with {used[v]}: events must never share data')
            if v: used[v] = slug
        if cfg.get('archived'): continue
        missing = [k for k in ('name', 'date_iso', 'time', 'where', 'guests', 'admins') if not cfg.get(k)]
        if missing: err('missing ' + ', '.join(missing)); continue
        try: long_date(cfg['date_iso'])
        except ValueError: err('date_iso must be YYYY-MM-DD'); continue
        page, code = render(slug, cfg)
        for fn, want in (('index.html', page), ('Code.gs', code)):
            f = os.path.join(ROOT, 'events', slug, fn)
            if not os.path.exists(f) or open(f).read() != want: err(f'{fn} is out of date: run planner.py build')
        if re.search(r'\bsh\.clear\(', code): err('backend must never clear the sheet')
        for k in ('sheet_id', 'api_url'):
            if not cfg.get(k): print(f'warning {slug}: {k} not set yet, so the event is not live')
    print('\n'.join(errors) or 'all events OK')
    return 1 if errors else 0

def new(a):
    slug = a.date + '-' + re.sub(r'[^a-z0-9]+', '-', a.name.lower()).strip('-')
    long_date(a.date)
    d = os.path.join(ROOT, 'events', slug)
    if os.path.exists(d): sys.exit(slug + ' already exists; nothing changed')
    guests = [g.strip() for g in a.guests.split(',') if g.strip()]
    if not guests: sys.exit('give at least one guest')
    os.makedirs(d)
    cfg = {'slug': slug, 'name': a.name, 'date_iso': a.date, 'time': a.time, 'where': a.where,
           'guests': guests, 'admins': [ADMIN], 'guest_label': 'name', 'kids': True, 'notice': False,
           'sheet_id': '', 'api_url': ''}
    json.dump(cfg, open(os.path.join(d, 'config.json'), 'w'), indent=2, ensure_ascii=False)
    build(slug)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest='cmd', required=True)
    n = s.add_parser('new')
    for f in ('name', 'date', 'time'): n.add_argument(f)
    n.add_argument('--where', required=True); n.add_argument('--guests', required=True)
    s.add_parser('build').add_argument('slug', nargs='?')
    s.add_parser('check')
    a = ap.parse_args()
    if a.cmd == 'new': new(a)
    elif a.cmd == 'build': build(a.slug)
    else: sys.exit(check())
