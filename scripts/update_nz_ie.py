#!/usr/bin/env python3
"""Food recalls from New Zealand (MPI) and Ireland (FSAI). Usage: update_nz_ie.py newzealand|ireland
Notices already in the JSON file are not read again. The first run goes back to 1 January of last year."""
import html, json, os, re, sys, time, urllib.parse, urllib.request
from datetime import date, datetime

SINCE = '%d-01-01' % (date.today().year - 1)
KIND = [('damaged glass|cause injury', 'Packaging or quality fault'), ('food safety controls|control', 'Food safety controls'), ('allergen|undeclared|incorrectly declared|not declared|not mentioned|gluten|hazelnut|peanut', 'Undeclared allergen'), ('listeria|salmonella|\\bcoli|microb|mould|mold|bacter|virus|hepatitis|botul|cereulide|norovirus|yeast|cronobacter|bacillus|cereus|under-?cooked|under-?process|stec', 'Microbial contamination'),
 ('foreign|glass|metal|plastic|rubber|wood|stone|insect|beetle|larva|wire', 'Foreign matter'), ('toxin|histamine|chemical|aflatoxin|lead\\b|cadmium|arsenic|unapproved|unauthorised|prohibited|illegal|alkaloid|ethylene|pesticide|sildenafil|thc|cannabi|abrus|chlorate|medicin|vitamin|patulin|mercury|poison|mineral oil|moah|glycerol|monacolin|sulphite|microwave', 'Chemical or toxin'),
 ('unregistered|not registered|unapproved establishment', 'Not registered or approved'), ('label|declaration|declared|use-by|best before|date mark', 'Labelling'), ('packag|seal|ferment|spoil|chok|burst|leak|quality', 'Packaging or quality fault')]


def get(u):
    time.sleep(.7)
    p = urllib.parse.urlsplit(u)
    u = urllib.parse.urlunsplit((p.scheme, p.netloc, urllib.parse.quote(p.path, safe='/%()'), p.query, ''))
    with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (compatible; foodok.org data updater)'}), timeout=60) as r: return r.read().decode('utf-8', 'ignore')


tx = lambda s: re.sub(r'\s+', ' ', re.sub(r'(?:[\w.#:, -]+\{[^{}]*\}\s*)+', ' ', html.unescape(re.sub(r'<style.*?</style>|<[^>]+>', ' ', s, flags=re.S)))).strip()


def one(rx, t):
    m = re.search(rx, t, re.S); return tx(m[1]) if m else ''


def day(s):
    m = re.search(r'(\d{1,2}) ([A-Z][a-z]+),? (20\d\d)', s)
    try: return datetime.strptime(' '.join(m.groups()), '%d %B %Y').strftime('%Y-%m-%d') if m else ''
    except ValueError: return ''


COUNTRY = {'UK': 'United Kingdom', 'USA': 'United States', 'US': 'United States', 'United States of America': 'United States', 'Viet Nam': 'Vietnam', 'Korea': 'South Korea', 'Republic of Korea': 'South Korea', 'England': 'United Kingdom', 'Scotland': 'United Kingdom', 'Northern Ireland': 'United Kingdom', 'Great Britain': 'United Kingdom', 'Türkiye': 'Turkey', 'The Netherlands': 'Netherlands', 'Holland': 'Netherlands'}


def kind(*texts):
    for t in texts:
        for rx, k in KIND:
            if re.search(rx, t.lower()): return k
    return 'Food recall'


def clause(t):
    # "X Ltd is recalling a batch of Y due to Z." -> "Due to Z."
    m = re.search(r'\b(due to|because|as (?:the|it|they|some|there)|may contain)\b.*', t)
    return m[0][0].upper() + m[0][1:] if m else t


def nz(u):
    t = get(u); t = t[t.find('<h1'):]
    h, st, body = one(r'<h1[^>]*>(.*?)</h1>', t), one(r'strapline-intro[^>]*>(.*?)</div>', t), tx(t[:t.find('Who to contact')])
    m = re.search(r'imported from (?:the )?([A-Z][\w-]+(?: (?!The\b|This\b|It\b|There\b|No\b|If\b)[A-Z][\w-]+)*)', body)
    o = COUNTRY.get(m[1], m[1]) if m else ''
    c = re.search(r'20\d\d,? by (.*?)(?: Updated\b.*)?\.?$', st)
    r = re.search(r'recalled\s+(.*)$', h)
    # the reason is in the title, or in the introduction, or in a sentence that states it; packaging text is never used
    why = r[1] if r else ''
    if not why:
        z = [q for q in re.split(r'(?<=[.!?]) ', st + ' ' + body) if re.search(r'due to|because|may contain|as (?:it|they|the product)|possible presence|undeclared|not declared|not (?:listed|mentioned)', q) and not re.search(r'illness|does not affect|Customers|refund', q)]
        why = z[0] if z else ''
    if not r: why = clause(why)
    return {'d': day(st) or day(body[:600]), 's': h, 't': kind(why), 'p': '' if r else why[:260], 'c': (c[1] if c else '')[:90], 'o': [o] if o else [], 'u': u}


def ie(u):
    t = get(u); t = t[t.find('<article'):]; t = t[:t.find('</article>')]
    row = lambda k: one(r'<strong>\s*%s[^<]*</strong></td>\s*<td[^>]*>(.*?)</td>' % k, t)
    h, msg = one(r'<h2[^>]*>(.*?)</h2>', t), one(r'>\s*Message\s*:?(.*?)(?:Nature\s+Of\s+Danger|Action\s+Required|$)', t).strip(' :')
    m = re.search(r'due to (.*)$', h)
    k = 'Undeclared allergen' if '/allergen-alerts/' in u else kind(m[1] if m else '', h, msg)
    co = row('Country Of Origin')
    co = COUNTRY.get(co, co)
    return {'d': day(one(r'<p class="date">(.*?)</p>', t)), 's': h, 't': k, 'p': msg[:260], 'c': '', 'o': [co] if re.match(r'[A-Z][A-Za-z ]{2,30}$', co) else [], 'u': u}


def run(out_file, listing, read, name):
    old = json.load(open(out_file, encoding='utf-8')) if os.path.exists(out_file) else []
    have, new, early = {x['u'] for x in old}, [], 0
    for u in listing(have, bool(old)):
        if u in have: continue
        have.add(u)
        try: x = read(u)
        except OSError as e: print('skip', u, e); continue
        if not x['d'] or not x['s']: print('not read', u); continue
        if x['d'] < SINCE:
            early += 1
            if early >= 5: break
            continue
        new.append(x)
    out = sorted(old + new, key=lambda x: x['d'], reverse=True)
    print(name, 'new', len(new), 'records', len(out), out[0]['d'] if out else '')
    if len(out) < 20: raise SystemExit(name + ': result looks wrong, nothing written')
    json.dump(out, open(out_file, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))


def nz_list(have, short):
    t = get('https://www.mpi.govt.nz/food-safety-home/food-recalls-and-complaints/recalled-food-products')
    L = list(dict.fromkeys(re.findall(r'<li><a href="([^"]*/recalled-food-products/[^"]+)"', t)))
    if len(L) < 50: raise SystemExit('newzealand: list page looks wrong: %d links, %d characters, title %r, text %r' % (len(L), len(t), one(r'<title[^>]*>(.*?)</title>', t), tx(t)[:200]))
    return [urllib.parse.urljoin('https://www.mpi.govt.nz', html.unescape(u)) for u in (L[:40] if short else L)]


def ie_list(have, short):
    for part in ('food-alerts', 'allergen-alerts'):
        for n in range(1, 2 if short else 13):
            t = get('https://www.fsai.ie/news-and-alerts/%s?page=%d' % (part, n))
            L = list(dict.fromkeys(re.findall(r'href="(/news-and-alerts/%s/[^"]+)"' % part, t)))
            if n == 1 and not L: raise SystemExit('ireland: list page looks wrong')
            for u in L: yield 'https://www.fsai.ie' + html.unescape(u)


def ie_run():
    # two lists, so old items in the first list must not stop the second: read each list on its own
    global ie_list
    base = ie_list
    for part in (0, 1):
        def only(have, short, part=part):
            return [u for u in base(have, short) if ('/allergen-alerts/' in u) == bool(part)]
        run('ireland.json', only if part == 0 else (lambda have, short: only(have, False) if not any('/allergen-alerts/' in z for z in have) else only(have, short)), ie, 'ireland')


if sys.argv[1] == 'newzealand': run('newzealand.json', nz_list, nz, 'newzealand')
else: ie_run()
