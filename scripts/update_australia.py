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
seen = {x['u'] for x in new}
out = sorted({x['u']: x for x in new + [x for x in old if x['u'] not in seen]}.values(), key=lambda x: x['d'], reverse=True)
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('australia records', len(out), out[0]['d'], out[-1]['d'])
