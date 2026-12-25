"""Download the yearly Excel lists of imported food violations from the MHLW (Japan) website."""
import html, io, re, urllib.parse, urllib.request

PAGE = 'https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/kenkou_iryou/shokuhin/yunyu_kanshi/ihan/index.html'
UA = {'User-Agent': 'Mozilla/5.0 (compatible; foodok.org data updater)', 'Accept': '*/*'}


def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
        return r.read()


def rows_of(b):
    out = []
    if b[:2] == b'PK':
        import openpyxl
        for ws in openpyxl.load_workbook(io.BytesIO(b), data_only=True).worksheets:
            for r in ws.iter_rows(values_only=True):
                out.append([v.strftime('%Y-%m-%d') if hasattr(v, 'strftime') else ('' if v is None else str(v)) for v in r])
    else:
        import xlrd
        wb = xlrd.open_workbook(file_contents=b)
        for ws in wb.sheets():
            for i in range(ws.nrows):
                out.append([xlrd.xldate_as_datetime(c.value, wb.datemode).strftime('%Y-%m-%d') if c.ctype == xlrd.XL_CELL_DATE else str(c.value) for c in ws.row(i)])
    return [r for r in out if any(x.strip() for x in r)]


def fetch():
    t = html.unescape(get(PAGE).decode('utf-8', 'ignore'))
    files = []
    for m in re.finditer(r'<a[^>]+href="([^"]+\.xlsx?)"[^>]*>(.*?)</a>', t, re.S):
        lab = re.sub(r'<[^>]+>|\s+', '', m.group(2))
        if re.search(r'年4月[～~〜]', lab):  # the full fiscal-year files, e.g. 令和8年4月～令和8年12月
            files.append((lab, urllib.parse.urljoin(PAGE, m.group(1))))
    if len(files) < 2:
        raise SystemExit('japan: yearly files not found on the MHLW page')
    return [{'label': lab, 'url': u, 'rows': rows_of(get(u))} for lab, u in files[:2]]
