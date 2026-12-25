#!/usr/bin/env python3
"""Fetch the official source files for China GACC and Japan MHLW and save the rows as they were published.
China: data/china_raw_YYYY-MM.json   Japan: data/japan_raw.json
Usage: python3 scripts/fetch_asia_raw.py [china] [japan]
"""
import io, json, os, re, sys, html, urllib.parse, urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (compatible; foodok.org data updater)', 'Accept': '*/*'}


def get(u):
    p = urllib.parse.urlsplit(u)
    u = urllib.parse.urlunsplit((p.scheme, p.netloc, urllib.parse.quote(p.path, safe='/%'), p.query, ''))
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
        return r.read()


CN_LIST = 'http://jckspj.customs.gov.cn/spj/xxfw39/fxyj47/4677516/index.html'


def china(force=()):
    import pdfplumber
    t = get(CN_LIST).decode('utf-8', 'ignore')
    have = {x['d'] for x in json.load(open('china.json', encoding='utf-8'))}
    out = []
    months = {}
    for m in re.finditer(r'href="([^"]*article_\d+\.html)"[^>]*>(.*?)</a>', t, re.S):
        mm = re.search(r'(20\d\d)年(\d{1,2})月', html.unescape(m.group(2)))
        if mm:
            months.setdefault('%s-%02d' % (mm.group(1), int(mm.group(2))), urllib.parse.urljoin(CN_LIST, m.group(1)))
    print('china months listed:', sorted(months))
    if not months:
        raise SystemExit('china: no months found on the official list page')
    for ym, art in sorted(months.items()):
        if (ym in have or ym < max(have)) and ym not in force:
            continue
        a = get(art).decode('utf-8', 'ignore')
        pdf = [x for x in re.findall(r'href="([^"]+\.pdf)"', html.unescape(a)) if '食品信息' in urllib.parse.unquote(x)]
        if not pdf:
            raise SystemExit('china: no food PDF in ' + art)
        rows = []
        with pdfplumber.open(io.BytesIO(get(urllib.parse.urljoin(art, pdf[0])))) as doc:
            for pg in doc.pages:
                for tb in pg.extract_tables():
                    rows += [[(c or '').replace('\n', '') for c in r] for r in tb]
        path = 'data/china_raw_%s.json' % ym
        json.dump({'month': ym, 'article': art, 'rows': rows}, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        print('china', ym, len(rows), 'rows')
        out.append(path)
    return out


JP_PAGE = 'https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/kenkou_iryou/shokuhin/yunyu_kanshi/ihan/index.html'


def japan():
    import openpyxl, xlrd
    t = html.unescape(get(JP_PAGE).decode('utf-8', 'ignore'))
    files = []
    for m in re.finditer(r'<a[^>]+href="([^"]+\.xlsx?)"[^>]*>(.*?)</a>', t, re.S):
        lab = re.sub(r'<[^>]+>|\s+', '', m.group(2))
        # full fiscal-year files are labelled "令和8年4月～令和8年12月"
        if re.search(r'年4月[～~〜]', lab):
            files.append((lab, urllib.parse.urljoin(JP_PAGE, m.group(1))))
    print('japan files:', files[:3])
    if not files:
        raise SystemExit('japan: no yearly files found')
    res = []
    for lab, u in files[:2]:
        b = get(u)
        rows = []
        if b[:2] == b'PK':
            wb = openpyxl.load_workbook(io.BytesIO(b), data_only=True)
            for ws in wb.worksheets:
                for r in ws.iter_rows(values_only=True):
                    rows.append([v.strftime('%Y-%m-%d') if hasattr(v, 'strftime') else ('' if v is None else str(v)) for v in r])
        else:
            wb = xlrd.open_workbook(file_contents=b)
            for ws in wb.sheets():
                for i in range(ws.nrows):
                    r = []
                    for c in ws.row(i):
                        if c.ctype == xlrd.XL_CELL_DATE:
                            r.append(xlrd.xldate_as_datetime(c.value, wb.datemode).strftime('%Y-%m-%d'))
                        else:
                            r.append(str(c.value))
                    rows.append(r)
        rows = [r for r in rows if any(x.strip() for x in r)]
        res.append({'label': lab, 'url': u, 'rows': rows})
        print('japan', lab, len(rows), 'rows')
    json.dump(res, open('data/japan_raw.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)


if __name__ == '__main__':
    a = sys.argv[1:]
    if 'china' in a:
        china([x for x in a if re.match(r'20\d\d-\d\d$', x)])
    if 'japan' in a:
        japan()
