#!/usr/bin/env python3
"""South American food alerts in one file: Colombia INVIMA, Argentina ANMAT and Brazil Anvisa -> southamerica.json
Each agency is read separately. If one site does not answer, its older notices stay and the others are still updated."""
import html, json, os, re, sys, time, urllib.parse, urllib.request
from datetime import date

OUT = 'southamerica.json'
SINCE = '%d-01-01' % (date.today().year - 1)
MON = {m: i for i, m in enumerate('enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(), 1)}


def get(u, tries=3):
    for n in range(tries):
        time.sleep(.8 + 4 * n)
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (compatible; foodok.org data updater)'}), timeout=60) as r: return r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError: raise
        except OSError:
            if n == tries - 1: raise


tx = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()

FOOD = [('f[oó]rmulas? infantil|f[oó]rmulas infantis|byheart|alfamino', 'Infant formula'), ('aceite de oliva|azeite', 'Olive oil'), ('aceite|[oó]leo', 'Vegetable oil'), ('queso|queijo', 'Cheese'), ('leche|leite|l[aá]cteo|yogur|iogurte', 'Milk product'), ('sal\\b', 'Salt'), ('chocolate|cacao|cacau', 'Chocolate'), ('caf[eé]', 'Coffee'), ('t[eé]\\b|ch[aá]s?\\b|infusi|arom[aá]ticas', 'Tea and infusions'), ('miel|\\bmel\\b', 'Honey'),
 ('bebida|jugo|suco|n[eé]ctar|energizante|refresco', 'Beverage'), ('agua\\b|[aá]gua\\b', 'Drinking water'), ('vino|vinho|cerveza|cerveja|licor|whisky|aguardiente|ron\\b|alcoh[oó]lic', 'Alcoholic drink'), ('at[uú]n|atum|sardin|pescado|pescad|peixe|camar|mejill|marisc', 'Fish and seafood'), ('carne|salch|embutid|jam[oó]n|chorizo|pollo|frango|lingui', 'Meat product'), ('harina|farinha|pan\\b|p[aã]o|galleta|biscoito|pasta\\b|macarr|cereal|avena|aveia|arroz', 'Cereal and bakery product'),
 ('dulce|golosina|gomit|gomas|caramelo|doce|glitter|helado|sorvete', 'Sweets'), ('sopa|salsa|molho|condiment|pimienta|pimenta|aj[ií]\\b|especias?\\b|vinagre|tempero', 'Sauce, soup or seasoning'), ('man[ií]|nuez|nueces|castanha|amendoim|almendra|ch[ií]a|linaza|semilla', 'Nuts and seeds'), ('fruta|vegetal|verdura|legumbre|conserva|palmito|a[cç]a[ií]', 'Fruit or vegetable product'),
 ('suplement|prote[ií]n|whey|creatin|col[aá]geno|c[aá]psula|gotas|vitamin|fibra|probi[oó]tic|adelgaz|emagrec|potenciador|sexual|detox|quema|multifort|polvo|vita|jarabe|gin[ck]|clorofila|batido|comprimid|prosta|pulmon|lipo|omega|extracto', 'Food supplement')]
RISK = [('falsific|fraud|fals[oa]|ap[oó]crif', 'Fraudulent or counterfeit product'), ('listeri', 'Listeria monocytogenes'), ('salmonel', 'Salmonella'), ('botul', 'Clostridium botulinum'), ('cereul', 'Cereulide toxin'), ('microbiol|bacteri|contamina', 'Contamination'), ('al[eé]rgen|contiene gluten|alerg[eê]n', 'Undeclared allergen'), ('vidrio|vidro|met[aá]l|pl[aá]stico|corpo estranho|cuerpo extra', 'Foreign matter'),
 ('sin registro|sem registro|registros? sanitarios? vencid|irregular|no autorizad|n[aã]o autorizad|clandestin|incumplim|uso indebido|publicidad', 'Not registered or not authorised'), ('retiro|recolh|recall', 'Recall'), ('proh[ií]b|pro[ií]be|proibi|suspen|apreens', 'Sale prohibited'), ('advierte|alerta|informaci', 'Alert')]


def rec(src, country, d, title, url, extra=''):
    low = (title + ' ').lower()
    f = next((e for rx, e in FOOD if re.search(r'\b(?:%s)' % rx, low)), 'Food product')
    r = next((e for rx, e in RISK if re.search(rx, low)), '') or next((e for rx, e in RISK if re.search(rx, extra.lower())), 'Alert')
    return {'d': d, 's': '%s: %s' % (f, r), 't': r, 'k': f, 'es': title.strip(' .-•'), 'a': src, 'c': country, 'u': url}


def colombia():
    out = []
    for n in range(1, 21):
        t = get('https://www.invima.gov.co/alertas-sanitarias/page/%d?tipo=alerta&direccion=da' % n)
        c = re.findall(r'inv-lst-tarjeta-titulo[^>]*>\s*<a href="([^"]+)"[^>]*>(.*?)</a>.*?inv-lst-fecha">(.*?)</span>\s*<a', t, re.S)
        for u, ti, foot in c:
            m = re.search(r'(\d\d)-(\d\d)-(20\d\d)', tx(foot))
            if m: out.append(rec('Colombia INVIMA', 'Colombia', '%s-%s-%s' % (m[3], m[2], m[1]), re.sub(r'^Alerta sanitaria sobre:\s*', '', tx(ti)), 'https://www.invima.gov.co' + u, tx(foot)))
        if not c or out[-1]['d'] < SINCE: break
    return out


def argentina():
    out = []
    for path in ('/anmat/alertas/alimentos', '/anmat/alertas/alimentos/retiros', '/anmat/alertas/alimentos/noticias'):
        for n in range(0, 25):
            try: t = get('https://www.argentina.gob.ar%s%s' % (path, '?page=%d' % n if n else ''))
            except urllib.error.HTTPError as e: print('argentina', path, e); break
            c = re.findall(r'<a href="(/noticias/[^"]+)"[^>]*>(.*?)</a>', t, re.S); new = 0
            for u, b in c:
                m, h = re.search(r"datetime='?\"?(20\d\d-\d\d-\d\d)", b), re.search(r'<h\d[^>]*>(.*?)</h\d>', b, re.S)
                if not m or not h or 'solicitudes de datos' in b: continue
                low = tx(h[1]).lower()
                if re.search(r'medicament|m[eé]dic|cosm[eé]tic|mercosur|c[oó]digo alimentario|dom[ie]sanit|limpieza', low): continue
                # the last list is the general ANMAT news: keep only bans, recalls and warnings about a food
                if path.endswith('noticias') and not (re.search(r'proh[ií]b|retiro|advierte|alerta', low) and any(re.search(r'\b(?:%s)' % rx, low) for rx, _ in FOOD)): new += 1; continue
                url = 'https://www.argentina.gob.ar' + u
                if url not in {x['u'] for x in out}: out.append(rec('Argentina ANMAT', 'Argentina', m[1], tx(h[1]), url)); new += 1
            if not new or (c and max(re.findall(r'datetime=.(20\d\d-\d\d-\d\d)', t) or ['']) < SINCE): break
    return out


def senasa():
    # Food control in Argentina moved from ANMAT to SENASA on 3 August 2026 (Decree 697/2026). SENASA has no alert list,
    # so its news is read and only warnings about a product on sale are kept.
    out = []
    for n in range(0, 40):
        t = get('https://www.argentina.gob.ar/senasa/noticias' + ('?page=%d' % n if n else ''))
        days = re.findall(r'datetime=.(20\d\d-\d\d-\d\d)', t)
        for u, b in re.findall(r'<a[^>]*href="(/noticias/[^"]+)"[^>]*>(.*?)</a>', t, re.S):
            m, h = re.search(r'datetime=.(20\d\d-\d\d-\d\d)', b), re.search(r'<h\d[^>]*>(.*?)</h\d>', b, re.S)
            if not m or not h or m[1] < '2026-08-03': continue
            ti, low = tx(h[1]), tx(b).lower()
            if '--debug' in sys.argv and re.search(r'consum|proh[ií]b|retir|alerta|advierte|sin registro|falsific|ilegal|clandest', low): print('SEN', m[1], ti, '||', low[-200:])
            if re.search(r'no consumir|retiro (?:del|de) mercado|retiro preventivo|alerta alimentaria|proh[ií]b\w+ (?:la |el |su )?(?:elaboraci|comercializaci|venta|consumo)', low) and not re.search(r'estafa|plaga|veterinari|agroqu', low):
                out.append(rec('Argentina SENASA', 'Argentina', m[1], ti, 'https://www.argentina.gob.ar' + u, low))
        if not days or max(days) < '2026-08-03': break
    return out


def brazil():
    out = []
    q = 'https://www.gov.br/anvisa/pt-br/@@search?' + urllib.parse.urlencode({'SearchableText': 'recolhimento alimento', 'sort_on': 'Date', 'sort_order': 'reverse'})
    for n in range(0, 150, 30):
        t = get(q + '&b_start:int=%d' % n)
        if '--debug' in sys.argv and n == 0:
            i = t.find('noticias-anvisa/202'); print('BRRAW', re.sub(r'\s+', ' ', t[max(0, i - 900):i + 1800]))
        c = re.findall(r'<a[^>]*href="(https://www\.gov\.br/anvisa/pt-br/assuntos/noticias-anvisa/20\d\d/[^"]+)"[^>]*>(.*?)</a>(.{0,2500})', t, re.S)
        for u, ti, rest in c:
            ti = tx(ti); m = re.search(r'(\d\d)/(\d\d)/(20\d\d)', rest)
            if len(ti) < 15 or not m: continue
            if not re.search(r'aliment|azeite|sardin|leite|caf[eé]|suplement|queijo|f[oó]rmula infant|[aá]gua|molho|chocolate|doce|biscoito|glitter|sal\b|carne|creatin|whey|vinagre|farinha|bebida|polpa', ti.lower()): continue
            if not re.search(r'recolh|pro[ií]b|suspen|irregular|alerta|apreen|falsific|determina|contamina', ti.lower()): continue
            u = html.unescape(u).split('?')[0].replace('/view', '')
            if u not in {x['u'] for x in out}: out.append(rec('Brazil Anvisa', 'Brazil', '%s-%s-%s' % (m[3], m[2], m[1]), ti, u))
        if not c: break
    return out


old = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else []
res = {x['u']: x for x in old}
for name, fn in (('colombia', colombia), ('argentina', argentina), ('senasa', senasa), ('brazil', brazil)):
    try: got = [x for x in fn() if x['d'] >= SINCE]
    except OSError as e: print('::warning::%s did not answer (%s); older notices kept' % (name, e)); continue
    print(name, 'notices', len(got), max((x['d'] for x in got), default=''))
    for x in got: res[x['u']] = x
out = sorted((x for x in res.values() if x['d'] >= SINCE), key=lambda x: x['d'], reverse=True)
print('southamerica records', len(out))
if len(out) < 20: raise SystemExit('southamerica: result looks wrong, nothing written')
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
