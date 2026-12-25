#!/usr/bin/env python3
"""Food alerts of six more Asian authorities in one file -> asia.json
Thailand FDA, Saudi Arabia SFDA, Israel Ministry of Health, Nepal DFTQC, Indonesia BPOM, Brunei BDFA.
Each authority is read separately. If one site does not answer, its older notices stay and the others are still updated.
Needs: pip install nepali-datetime (Nepal dates its notices in the Bikram Sambat calendar)."""
import html, json, os, re, time, urllib.error, urllib.request
from datetime import date, datetime, timezone

import nepali_datetime

OUT = 'asia.json'
SINCE = '%d-01-01' % (date.today().year - 1)


def get(u, tries=3):
    for n in range(tries):
        time.sleep(1 + 5 * n)
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (compatible; foodok.org data updater)'}), timeout=60) as r: return r.read().decode('utf-8', 'ignore')
        except urllib.error.HTTPError: raise
        except OSError:
            if n == tries - 1: raise


tx = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<(script|style).*?</\1>|<[^>]+>', ' ', s, flags=re.S)).replace('\u200b', '')).strip()


def rec(agency, country, d, title, url, risk, food='', local='', origin='', key=''):
    r = {'d': d, 's': title, 'a': agency, 'c': country, 't': risk, 'k': food, 'l': local, 'u': url}
    if origin: r['o'] = [origin]
    r['i'] = key or url
    return r


RISK = [('listeri', 'Listeria monocytogenes'), ('salmonel', 'Salmonella'), ('staphyl', 'Staphylococcus aureus'), ('cereul|bacillus', 'Cereulide or Bacillus cereus'), ('botul', 'Clostridium botulinum'), ('e\\. ?coli', 'E. coli'), ('mold|mould|aflatox|mycotox|ochratox', 'Mould or mycotoxin'), ('bromate', 'Bromate'),
 ('ethylene oxide|etilen oksida', 'Ethylene oxide'), ('insecticid|pesticid|insektisida|pestisida', 'Pesticide'), ('heavy metal|\\blead\\b|cadmium|arsenic|mercury', 'Heavy metal'), ('allergen|undeclared|gluten|peanut', 'Undeclared allergen'), ('foreign|glass|metal|plastic|machine oil|insect', 'Foreign matter or contamination'),
 ('unlicen|unauthor|unregister|sibutramin|undisclosed|illegal|unsupervis|counterfeit|tanpa izin', 'Not authorised'), ('penolakan', 'Refused abroad'), ('contaminat|bacteria|hygien|cemaran', 'Contamination'), ('recall|penarikan|withdraw', 'Recall')]
risk = lambda s, other='Food alert': next((e for rx, e in RISK if re.search(rx, s.lower())), other)

# ---------------------------------------------------------------- Thailand
TH_SUB = [('sibut|ไซบู', 'Sibutramine'), ('sildenafil|ซิลเดน', 'Sildenafil'), ('tadalafil|ทาดา', 'Tadalafil'), ('vardenafil|วาร์เดน', 'Vardenafil'), ('fluoxetin|ฟลูออก', 'Fluoxetine'), ('bisacodyl|บิซาโค', 'Bisacodyl'), ('furosemid|ฟูโรซี|ฟูโรเซ', 'Furosemide'), ('finaster|ฟินาส', 'Finasteride'), ('minoxidil|ไมน็อก', 'Minoxidil'), ('melaton|เมลาโท', 'Melatonin'),
 ('orlistat|ออลิสแตท|ออร์ลิ', 'Orlistat'), ('phenolphthal|ฟีนอล์ฟ|ฟีนอฟ', 'Phenolphthalein'), ('lorcaserin|ลอร์คา', 'Lorcaserin'), ('dexameth|เดกซาเมท|เด็กซาเมท', 'Dexamethasone'), ('predniso|เพรดนิ', 'Prednisolone'), ('hydrochlorothia|ไฮโดรคลอโรไท', 'Hydrochlorothiazide'), ('glibencl|ไกลเบน', 'Glibenclamide'), ('metformin|เมทฟอร์', 'Metformin'), ('paracetam|พาราเซ', 'Paracetamol'), ('diclofenac|ไดโคลฟี', 'Diclofenac'), ('cyprohept|ไซโปรเฮป', 'Cyproheptadine'), ('chlorphen|คลอร์เฟ', 'Chlorpheniramine'),
 ('senno|เซนโน', 'Sennosides'), ('cannabi|thc|กัญชา', 'Cannabinoids'), ('ไนอะซี|niacin', 'Niacin (vitamin B3)'), ('เบนโซ|benzoic', 'Benzoic acid'), ('ซอร์บิก|sorbic', 'Sorbic acid'), ('ไนไตร|nitrit', 'Nitrite'), ('ซัลเฟอร์ไดออก|sulfur', 'Sulphur dioxide'), ('โคลิฟอร์ม|coliform', 'Coliform bacteria'), ('e\\. ?coli|อีโคไล', 'E. coli'), ('salmonel|ซาลโม', 'Salmonella'), ('staph|สแตฟ', 'Staphylococcus aureus'), ('แคดเมียม|cadmium', 'Cadmium'), ('ตะกั่ว', 'Lead'), ('ปรอท|mercury', 'Mercury'), ('อะฟลา|aflatox', 'Aflatoxin'), ('ฟอร์มาล|formal', 'Formaldehyde'), ('ยีสต์|เชื้อรา', 'Yeast or mould'), ('ลิสที|ลิสเท|listeri', 'Listeria monocytogenes'), ('บาซิลลัส|bacillus', 'Bacillus cereus')]
DRUGS = [e for _, e in TH_SUB[:21]]
TH_FOOD = [('เสริมอาหาร|อาหารเสริม|แคปซูล|capsule', 'Food supplement'), ('กาแฟ|coffee', 'Coffee'), ('โกโก้|cocoa', 'Cocoa'), ('เครื่องดื่ม|น้ำผลไม้', 'Beverage'), ('น้ำดื่ม|น้ำแข็ง|น้ำบริโภค', 'Drinking water or ice'), ('เนื้อ|หมู|ไก่|ไส้กรอก|หมึก|ปลา|กุ้ง', 'Meat or seafood'), ('ก๋วยเตี๋ยว|เส้น|บะหมี่', 'Noodles'), ('ผัก|ผลไม้|พริก', 'Fruit or vegetable')]
TH_MON = {m: i for i, m in enumerate('ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.'.split(), 1)}


def th_name(p):
    p = re.sub(r'^\W*\d*[.)]?\s*', '', p)
    p = re.sub(r'^(?:ผลิตภัณฑ์(?:อาหาร)?[^:"“]{0,25}?ฉลาก(?:ระบุ)?|ฉลากระบุ)\s*[:：]?\s*', '', p)
    p = re.split(r'เลข ?สารบบ|เลขที่ ?อย|เลข ?อย|อย\. ?:|อย\. ?\d|รายงานผล|ส่วนประกอบ|น้ำหนัก ?(?:สุทธิ|รวม|:)|ผลิตโดย|ผลิตจาก|\(ผลิตโดย|จัดจำหน่าย|นำเข้าโดย|วันที่ ?ผลิต|วัน/|วันผลิต|รุ่นการ|LOT|Lot|MFG|MFD|EXP', p)[0]
    return p.strip(' "“”:-,.')[:140]


def thailand():
    out, base = [], 'https://food.fda.moph.go.th/consumer-alertnews/category/announcement-of-food-verification-results'
    for n in range(1, 5):
        t = get(base + ('?page=%d' % n if n > 1 else '')); stop = True
        for u, x in re.findall(r'<a href="(https://food\.fda\.moph\.go\.th/consumer-alertnews/[^"]+)"[^>]*class="d-flex[^>]*>(.*?)</a>', t, re.S):
            m = re.search(r'(\d\d?) (\S+?\.\S*?\.) (25\d\d)', tx(x))
            if not m or m[2] not in TH_MON: continue
            d = '%d-%02d-%02d' % (int(m[3]) - 543, TH_MON[m[2]], int(m[1]))
            if d < SINCE: continue
            stop = False; got = {}
            for row in re.findall(r'<tr[^>]*>(.*?)</tr>', get(u), re.S):
                c = [tx(z) for z in re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)]
                if len(c) >= 5: prod, find = c[3], c[4]
                elif len(c) == 2: prod, find = c
                else: continue
                if 'ลำดับ' in c[0] or not find: continue
                low = find.lower(); sub = [e for rx, e in TH_SUB if re.search(rx, low)]
                if not sub and re.search('ไม่พบ|ไม่ตรวจพบ', find): continue
                food = next((e for rx, e in TH_FOOD if re.search(rx, prod.lower())), '')
                if any(x in DRUGS for x in sub) and food not in ('Coffee', 'Cocoa', 'Beverage'): food = 'Food supplement'
                food = food or 'Food product'
                if not sub: print('thailand unknown finding:', find[:200])
                name = th_name(prod); head = '%s: %s' % (food, ', '.join(sub) + ' found in official test' if sub else 'failed official test (see Thai notice)')
                got[(name, head)] = rec('Thailand FDA', 'Thailand', d, head, u, sub[0] if sub else 'Failed test', food, name, key=u + '#' + name + head)
            out += got.values()
        if stop: break
    return out


# ------------------------------------------------------------ Saudi Arabia
def saudi():
    out = []
    for n in range(0, 6):
        t = get('https://www.sfda.gov.sa/en/warnings?page=%d&tags=1' % n); last = ''
        for card in t.split('data-history-node-id="')[1:]:
            h, d, u = re.search(r'head-subtitle[^>]*>(.*?)</p>', card, re.S), re.search(r'<span>(20\d\d-\d\d-\d\d)</span>', card), re.search(r'href="(/en/warnings/\d+)"', card)
            if not (h and d and u) or not re.search(r'class="tag[^>]*>\s*Food', card): continue
            last = d[1]
            if last < SINCE: continue
            url, body = 'https://www.sfda.gov.sa' + u[1], ''
            try: body = tx(get(url))
            except OSError as e: print('saudi detail', url, e)
            m = re.search(r'Manufactur\w+ Country ([A-Z][A-Za-z ]+?) (?:Related|Manufactur|Comments|Warning|Other|Reason|Corrective|Consumer)', body)
            i = body.lower().find('warning date'); main = body[max(0, i - 2200):i] if i > 0 else ''
            out.append(rec('Saudi Arabia SFDA', 'Saudi Arabia', last, tx(h[1]), url, risk(tx(h[1]), risk(main)) if 'recall' in tx(h[1]).lower() else risk(tx(h[1]).replace('Recall', ''), risk(main.replace('recall', '').replace('withdraw', ''), 'Warning')), origin=m[1].strip() if m else ''))
        if not last or last < SINCE: break
    return out


# ------------------------------------------------------------------ Israel
def israel():
    j = json.loads(get('https://www.gov.il/en/api/NewsApi/Index?skip=0&limit=50&OfficeId=104cb0f4-d65a-4692-b590-94af928c19c0'))
    out = []
    for r in j['results']:
        t, body = tx(r['Title']), tx((r.get('Description') or '') + ' ' + (r.get('Content') or ''))
        if not re.search(r'recall|cease order|not (?:to )?(?:purchase or )?(?:consume|eat)|against (?:\w+ and )?consuming|food (?:poison|safety|warning)|listeria|salmonella', t.lower()): continue
        if re.search(r'medic|drug|gel\b|cosmetic|tablet|syrup for|device|pharma|cream\b(?! ?cheese)|rabi|shampoo|soap|vaccin|ointment|capsules? of|lotion|eye ', t.lower()): continue
        if not re.search(r'\bfood|\beat|consum|bakery|drink|meat|restaurant|kitchen', (t + ' ' + body).lower()): continue
        out.append(rec('Israel Ministry of Health', 'Israel', r['DocPublishedDate'][:10], t, 'https://www.gov.il/en/pages/' + r['UrlName'], risk(t, risk(body))))
    return out


# ------------------------------------------------------------------- Nepal
NP_FOOD = [('तोरीको तेल|[Mm]ustard [Oo]il', 'Mustard oil'), ('चिकेन खाजा सेट', 'Chicken snack set'), ('चाउचाउ|नुडल्स|[Nn]oodles', 'Noodles'), ('घ्यु|घिउ', 'Ghee'), ('फलफूलको पेय', 'Fruit drink'), ('दही', 'Yoghurt'), ('चिया', 'Tea'), ('छुर्पी', 'Chhurpi (hard cheese)'), ('भुजिया', 'Potato bhujia snack'), ('बेसार', 'Turmeric'), ('खुर्सानी', 'Chili powder'), ('चामल', 'Rice'), ('मुंग', 'Mung dal'), ('मह[,) ]', 'Honey'), ('आइसक्रिम', 'Ice cream'), ('दालमोठ', 'Dalmoth snack'), ('बिस्कुट|[Bb]iscuit', 'Biscuits'), ('आहारपुरक|आहारपूरक', 'Food supplement'),
 ('दूध', 'Milk'), ('पनिर|चीज|चिज', 'Cheese or paneer'), ('मसला', 'Spice mix'), ('जिरा', 'Cumin'), ('धनिया', 'Coriander'), ('पिठो|मैदा', 'Flour'), ('पानी', 'Drinking water'), ('नुन', 'Salt'), ('मिठाई', 'Sweets'), ('भटमासको तेल', 'Soybean oil'), ('सूर्यमुखी', 'Sunflower oil'), ('दाल\\b', 'Pulses'), ('अचार', 'Pickle'), ('मासु', 'Meat'), ('कफी', 'Coffee'), ('चिनी', 'Sugar')]
DEV = str.maketrans('०१२३४५६७८९', '0123456789')


def nepal():
    out, seen = [], set()
    for u, x in re.findall(r'<a[^>]*href="([^"]*/notice-details/\d+/\d+)"[^>]*>(.*?)</a>', get('https://dftqc.gov.np/'), re.S):
        t = tx(x).strip(' |'); no = int(re.search(r'details/(\d+)', u)[1])
        if u in seen or not re.search('फिर्ता|रिकल|recall|रोक', t, re.I) or not re.search('खाद्य|food|recall', t, re.I): continue
        seen.add(u); d = ''
        m = re.search(r'(20[89]\d)[/.\-](\d\d?)[/.\-](\d\d?)', t.translate(DEV))
        try: d = nepali_datetime.date(int(m[1]), int(m[2]), int(m[3])).to_datetime_date().isoformat() if m else ''
        except ValueError: pass
        if not d and no > 250:
            try: page = get(u.replace('http://', 'https://'))
            except OSError: continue
            i = page.find('noticefiles', max(page.rfind(t[:30]), 0)); m = re.search(r'noticefiles/[^"]*?-(1[6-9]\d{8})\.', page[i:]) if i > 0 else None
            print('nepal undated', no, m and m[0])
            if m: d = datetime.fromtimestamp(int(m[1]), timezone.utc).date().isoformat()
        if not d or d < SINCE: continue
        foods = []
        for rx, e in NP_FOOD:
            if re.search(rx, t) and not (e == 'Pulses' and 'Mung dal' in foods): foods.append(e)
        what = 'Recall order' if re.search('फिर्ता|रिकल|recall', t, re.I) else 'Sale stopped'
        if re.search('पैठारी.*रोक', t): what = 'Import stopped' + (' and product recall' if what == 'Recall order' else '')
        origin = 'India' if 'भारत' in t else ''
        out.append(rec('Nepal DFTQC', 'Nepal', d, '%s: %s' % (', '.join(foods) or 'Food products', what), u.replace('http://', 'https://'), 'Recall' if 'ecall' in what else 'Sale prohibited', foods[0] if foods else '', t, origin))
    return out


# --------------------------------------------------------------- Indonesia
ID_FOOD = [('formula bayi', 'Infant formula'), ('ikan asin', 'Salted dried fish'), ('merica.*kopi', 'Ground pepper and coffee beans'), ('merica', 'Ground pepper'), ('mi instan', 'Instant noodles'), ('cabai|cabe', 'Chili'), ('kopi', 'Coffee'), ('anggur', 'Grapes'), ('latiao', 'Latiao snack'), ('roti', 'Bread'), ('susu', 'Milk'), ('minuman', 'Beverage'), ('jajanan|permen|marshmallow', 'Sweets'), ('air minum', 'Drinking water'), ('pangan', 'Food products')]


def indonesia():
    out = []
    mon = {m: i for i, m in enumerate('Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des'.split(), 1)}; mon.update(May=5, Aug=8, Oct=10, Dec=12, Agt=8)
    for n in range(1, 8):
        last = ''
        for a in get('https://www.pom.go.id/penjelasan-publik?page=%d' % n).split('<article')[1:]:
            u, h, m = re.search(r'href="((?:https://www\.pom\.go\.id)?/penjelasan-publik/[^"]+)"', a), re.search(r'card-title[^>]*>(.*?)</h5>', a, re.S), re.search(r'(\d\d?) ([A-Z][a-z]{2})\w* (20\d\d)', tx(a))
            if not (u and h and m) or m[2] not in mon: continue
            last = '%s-%02d-%02d' % (m[3], mon[m[2]], int(m[1])); t = tx(h[1]); low = t.lower()
            f = next((e for rx, e in ID_FOOD if re.search(rx, low)), '')
            if last < SINCE or not f or not re.search('penarikan|penolakan|etilen oksida|insektisida|cemaran|keracunan|berbahaya|tanpa izin|ditarik|bakteri|tidak aman', low): continue
            r = risk(low); extra = ' in Taiwan' if 'taiwan' in low else ' by Singapore' if 'sfa' in low.split() else ''
            word = {'Refused abroad': 'refused' + extra, 'Ethylene oxide': 'ethylene oxide finding' + extra, 'Pesticide': 'suspected insecticide use', 'Recall': 'recall' + extra}.get(r, r)
            out.append(rec('Indonesia BPOM', 'Indonesia', last, '%s: %s' % (f, word), u[1] if u[1].startswith('http') else 'https://www.pom.go.id' + u[1], r, f, t))
        if not last or last < SINCE: break
    return out


# ------------------------------------------------------------------ Brunei
def brunei():
    out = []
    for u, x, d in re.findall(r'entry-title[^>]*><a href="([^"]+)">(.*?)</a>.*?updated rich-snippet-hidden">(.{10})', get('https://bdfa.gov.bn/news/'), re.S):
        t = re.sub(r'^PRESS(?: INFO)?:\s*', '', tx(x))
        if d < SINCE or not re.search(r'recall|risk|contaminat|unsafe', t.lower()): continue
        low = t.lower()
        out.append(rec('Brunei BDFA', 'Brunei', d, t.capitalize().replace('nestlé nan', 'Nestlé NAN').replace('byheart whole nutrition', 'ByHeart Whole Nutrition').replace('mie sedaap', 'Mie Sedaap'), u, risk(low), 'Infant formula' if 'infant' in low else ''))
    return out


if __name__ == '__main__':
    old = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else []
    res = {x['i']: x for x in old}
    for name, fn in (('thailand', thailand), ('saudi', saudi), ('israel', israel), ('nepal', nepal), ('indonesia', indonesia), ('brunei', brunei)):
        try: got = [x for x in fn() if x['d'] >= SINCE]
        except (OSError, ValueError, KeyError) as e: print('::warning::%s did not answer (%s); older notices kept' % (name, e)); continue
        print(name, 'notices', len(got), max((x['d'] for x in got), default=''))
        if not got: print('::warning::%s returned no notices' % name)
        for x in got: res[x['i']] = x
    out = sorted((x for x in res.values() if x['d'] >= SINCE), key=lambda x: (x['d'], x['i']), reverse=True)
    print('asia records', len(out))
    if len(out) < 30: raise SystemExit('asia: result looks wrong, nothing written')
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
