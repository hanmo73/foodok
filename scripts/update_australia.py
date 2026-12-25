#!/usr/bin/env python3
"""Merge the FSANZ food recall alert pages into australia.json. First run reads every page, later runs the first two."""
import html, json, os, re, sys, time, urllib.request
from datetime import datetime
BASE = 'https://www.foodstandards.gov.au'; OUT = 'australia.json'


def page(n):
    req = urllib.request.Request('%s/food-recalls/recall-alert?page=%d' % (BASE, n), headers={'User-Agent': 'Mozilla/5.0 (compatible; foodok.org data updater)'})
    with urllib.request.urlopen(req, timeout=60) as r: return r.read().decode('utf-8', 'ignore')


tx = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


def parse(t):
    out = []
    for a in re.findall(r'<article class="recall-card.*?</article>', t, re.S):
        g = lambda rx: (re.search(rx, a, re.S) or [None, ''])[1]
        m = re.search(r'recall-card__title"><a href="([^"]+)"[^>]*>(.*?)</a>', a, re.S)
        d = tx(g(r'recall-card__date">(.*?)</span>'))
        if not m or not d: continue
        out.append({'d': datetime.strptime(d, '%d %B %Y').strftime('%Y-%m-%d'), 's': tx(m[2]), 't': tx(g(r'type-label">(.*?)</span>')) or 'Food recall', 'c': tx(g(r'recall-card__business">(.*?)</p>')),
                    'l': [tx(x) for x in re.findall(r'location-pill">(.*?)</li>', a, re.S)], 'u': BASE + m[1]})
    return out


old = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else []
new, first = [], page(0)
last = max([int(x) for x in re.findall(r'\?page=(\d+)', first)] or [0])
new += parse(first)
if not new: raise SystemExit('australia: no recall cards found, nothing written')
for n in range(1, (last if not old else min(last, 1)) + 1):
    time.sleep(1); new += parse(page(n))
keep = {x['u']: x for x in old}
for x in new:  # keep the problem text already read
    o = keep.get(x['u'], {})
    if 'p' in o:
        x['p'] = o['p']
        if x['t'] == 'Food recall': x['t'] = o['t']
seen = {x['u'] for x in new}
out = sorted({x['u']: x for x in new + [x for x in old if x['u'] not in seen]}.values(), key=lambda x: x['d'], reverse=True)
KIND = [('allergen', 'Undeclared allergen'), ('listeria|salmonella|coli|microb|mould|bacter|virus|hepatitis|botul|cereulide|norovirus|yeast', 'Microbial contamination'), ('foreign|glass|metal|plastic|rubber|wood', 'Foreign matter'), ('label', 'Labelling'), ('packag|seal|ferment', 'Packaging fault'), ('biotoxin|histamine|chemical|aflatoxin|lead|cadmium|unapproved|prohibited|alkaloid|ethylene|toxin', 'Chemical or toxin')]
todo = [x for x in out if 'p' not in x]
for x in todo[:260]:  # the recall notice states the problem; read each notice once
    time.sleep(.7)
    try:
        req = urllib.request.Request(x['u'], headers={'User-Agent': 'Mozilla/5.0 (compatible; foodok.org data updater)'})
        with urllib.request.urlopen(req, timeout=60) as r: t = r.read().decode('utf-8', 'ignore')
    except OSError as e:
        print('skip', x['u'], e); continue
    m = re.search(r'Problem\s*:(.*?)(?:Food safety hazard|What to do|For further information|$)', tx(re.sub(r'<script.*?</script>', '', t[t.find('<main'):], flags=re.S)), re.S)
    x['p'] = m[1].strip(' :\xa0')[:300] if m else ''
    if x['t'] == 'Food recall' and x['p']:
        x['t'] = next((k for rx, k in KIND if re.search(rx, x['p'].lower())), 'Food recall')
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('australia records', len(out), out[0]['d'], out[-1]['d'])
