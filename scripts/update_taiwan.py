#!/usr/bin/env python3
"""Build taiwan.json from the Taiwan FDA open data set of foods that failed border inspection (data.fda.gov.tw, set 52).
Pesticide names are translated with the Taiwan FDA's own residue-limit list (set 13)."""
import csv, io, json, os, re, sys, urllib.request
from datetime import date

URL = 'https://data.fda.gov.tw/opendata/exportDataList.do?method=ExportData&InfoId=%d&logType=2'
OUT = 'taiwan.json'; UNKNOWN = {}
FI, ME, MI, CE, SU, AL, DR, CO, OI, NU, FR, HE, SA, OT, CW = ('Fish and seafood', 'Meat and poultry', 'Milk and eggs', 'Cereals, bakery and sweets', 'Supplements and fortified foods', 'Alcohol', 'Drinks',
 'Coffee, tea and cocoa', 'Fats and oils', 'Nuts and seeds', 'Fruit and vegetables', 'Herbs and spices', 'Sauces and prepared food', 'Other food', 'Food contact materials')
COUNTRY = dict(x.split('=') for x in '''中國大陸=China,日本=Japan,越南=Vietnam,印尼=Indonesia,印度=India,泰國=Thailand,美國=United States,法國=France,澳大利亞=Australia,馬來西亞=Malaysia,韓國=South Korea,南韓=South Korea,菲律賓=Philippines,義大利=Italy,埃及=Egypt,智利=Chile,西班牙=Spain,緬甸=Myanmar,德國=Germany,巴拉圭=Paraguay,阿拉伯聯合大公國=United Arab Emirates,塞席爾=Seychelles,保加利亞=Bulgaria,紐西蘭=New Zealand,加拿大=Canada,斯里蘭卡=Sri Lanka,秘魯=Peru,肯亞=Kenya,土耳其=Turkey,瑞士=Switzerland,羅馬尼亞=Romania,香港=Hong Kong,巴基斯坦=Pakistan,墨西哥=Mexico,巴西=Brazil,南非=South Africa,阿根廷=Argentina,委內瑞拉=Venezuela,伊朗=Iran,坦尚尼亞=Tanzania,奧地利=Austria,柬埔寨王國=Cambodia,柬埔寨=Cambodia,孟加拉=Bangladesh,衣索比亞=Ethiopia,玻利維亞=Bolivia,荷蘭=Netherlands,挪威=Norway,比利時=Belgium,尼日=Niger,奈及利亞=Nigeria,汶萊=Brunei,英國=United Kingdom,波蘭=Poland,希臘=Greece,葡萄牙=Portugal,丹麥=Denmark,瑞典=Sweden,芬蘭=Finland,愛爾蘭=Ireland,烏克蘭=Ukraine,俄羅斯=Russia,匈牙利=Hungary,捷克=Czechia,新加坡=Singapore,寮國=Laos,尼泊爾=Nepal,瓜地馬拉=Guatemala,宏都拉斯=Honduras,尼加拉瓜=Nicaragua,哥倫比亞=Colombia,厄瓜多=Ecuador,烏拉圭=Uruguay,以色列=Israel,沙烏地阿拉伯=Saudi Arabia,摩洛哥=Morocco,突尼西亞=Tunisia,烏干達=Uganda,迦納=Ghana,馬達加斯加=Madagascar,蒙古=Mongolia,哈薩克=Kazakhstan,烏茲別克=Uzbekistan,阿富汗=Afghanistan,斐濟=Fiji,巴布亞紐幾內亞=Papua New Guinea,克羅埃西亞=Croatia,立陶宛=Lithuania,拉脫維亞=Latvia,愛沙尼亞=Estonia,斯洛伐克=Slovakia,斯洛維尼亞=Slovenia,冰島=Iceland,塞爾維亞=Serbia,哥斯大黎加=Costa Rica,薩爾瓦多=El Salvador,澳門=Macau,帛琉=Palau,格陵蘭=Greenland,喬治亞=Georgia,黎巴嫩=Lebanon,約旦=Jordan,阿曼=Oman'''.split(','))
# name regex, English, category, optional HS prefix. First match wins, so specific names come first.
P = [
 ('砧板|餐具|飯勺|筷|容器|塑膠盒|湯勺|配件組|保溫|紙|手套|鏟|煎匙|搗蒜|杯|茶具|碗|吸管|軟管|保鮮膜|盤|外帶盒|底托|模|刀|刮板|茶托|撈|勺|盒|膜', 'Tableware, utensils and packaging', CW, '39|40|44|48|69|70|73|76|82|63|94|96'),
 ('', 'Tableware, utensils and packaging', CW, '39|40|44|48|69|70|73|76|82'),
 ('旭蟹|絨螯蟹|蟹', 'Crab', FI, '03|16'), ('龍蝦', 'Lobster', FI, '03'), ('蝦醬', 'Shrimp paste', FI, '16'), ('蝦', 'Shrimp', FI, '03|16'), ('海膽', 'Sea urchin', FI, '03'), ('蠔', 'Oysters', FI, '03'), ('扇貝|日月蛤|蛤', 'Scallops and clams', FI, '03|16'), ('烏賊|小卷|透抽|魷', 'Squid and cuttlefish', FI, '03|16'), ('章魚', 'Octopus', FI, '03'),
 ('鮪', 'Tuna', FI, '03|16'), ('鯊', 'Shark', FI, '03'), ('鯰|巴沙', 'Pangasius and catfish', FI, '03'), ('', 'Fish', FI, '03|1604'), ('牛舌', 'Beef tongue', ME, '02'), ('牛肚', 'Beef tripe', ME, '05'), ('雞', 'Chicken', ME, '02'), ('', 'Meat', ME, '02'), ('鹿茸', 'Deer antler powder', SU, '05'), ('空膠囊', 'Empty capsules', SU, ''),
 ('乾酪|起司', 'Cheese', MI, '04'), ('海帶|羊[棲栖]菜|水雲|海蘊|褐藻|海茸|海苔', 'Seaweed', FI, '12|20|21'),
 ('馬鈴薯', 'Potatoes', FR, '07'), ('大蒜', 'Garlic', FR, '07'), ('蔥', 'Spring onions', FR, '07'), ('雙色花椰菜|青花菜|花椰菜', 'Broccoli and cauliflower', FR, '07'), ('白菜|高麗菜|甘藍|青江菜|芥蘭', 'Cabbage and leafy brassicas', FR, '07|20'), ('萵苣|蘿蔓', 'Lettuce', FR, '07'), ('蘿蔔', 'Radish', FR, '07|20'), ('菜脯', 'Dried radish', FR, '07'),
 ('蘆筍', 'Asparagus', FR, '07'), ('芹菜|西芹', 'Celery', FR, '07'), ('松露', 'Truffles', FR, '07'), ('菇|菌|木耳|竹蓀|竹笙|羊肚|猴頭', 'Mushrooms', FR, '07|20'), ('甜椒|彩椒|青椒|^椒$', 'Sweet peppers', FR, '07'), ('辣椒油樹脂', 'Chili oleoresin', OT, ''), ('辣椒紅', 'Paprika colour', OT, ''), ('辣椒魚露', 'Chili fish sauce', SA, ''), ('辣椒', 'Fresh chili', FR, '07'), ('辣椒', 'Pickled chili pepper', SA, '20'),
 ('辣椒粉', 'Chili powder', HE, ''), ('辣椒', 'Dried chili', HE, '09'), ('菠菜', 'Spinach', FR, '07'), ('南瓜子|南瓜籽仁', 'Pumpkin seeds', NU, '12'), ('南瓜', 'Pumpkin', FR, '07'), ('香菜$', 'Coriander leaves', FR, '07'), ('冬瓜', 'Winter melon', FR, ''), ('苦瓜', 'Bitter melon', FR, ''), ('百合', 'Lily bulbs', FR, '07'), ('豌豆苗', 'Pea shoots', FR, '07'), ('黃秋葵', 'Okra', FR, '07'), ('綠豆', 'Mung beans', CE, '07'), ('豆', 'Beans', CE, '07'),
 ('地瓜|甘藷|蜜薯', 'Sweet potato', FR, ''), ('山藥', 'Yam', FR, '07'), ('芋頭', 'Taro', FR, '07'), ('荸薺|馬蹄', 'Water chestnuts', FR, '07'), ('', 'Vegetables', FR, '07'),
 ('開心果', 'Pistachios', NU, ''), ('夏威夷豆', 'Macadamia nuts', NU, ''), ('蓮子', 'Lotus seeds', NU, ''), ('核桃油', 'Walnut oil', OI, ''), ('核桃', 'Walnuts', NU, ''), ('牛軋糖', 'Candy', CE, ''), ('花生醬', 'Peanut butter', NU, ''), ('花生|調製豆', 'Peanuts', NU, ''), ('胡麻|芝麻|黑麻', 'Sesame seeds', NU, '12'), ('亞麻', 'Flaxseed', NU, ''), ('黃豆|黑豆', 'Soybeans', CE, '12'),
 ('酪梨油|山茶油|米糠油|玄米油|米油|葡萄籽油|南瓜籽油|乳木果', 'Vegetable oils', OI, ''), ('橄欖油', 'Olive oil', OI, ''), ('棕櫚油', 'Palm oil', OI, ''), ('芥籽油', 'Mustard oil', OI, ''), ('', 'Vegetable oils', OI, '15'),
 ('酪梨', 'Avocado', FR, ''), ('柚子|黃柚', 'Pomelo', FR, ''), ('金桔汁', 'Kumquat juice', DR, ''), ('金柑|金桔', 'Kumquats', FR, ''), ('蜜柑|柑橘|茂谷柑', 'Mandarins', FR, ''), ('橙', 'Oranges', FR, '08'), ('檸檬', 'Lemon', FR, '08'), ('葡萄', 'Grapes', FR, '08'), ('蜜瓜|哈密瓜|哈蜜瓜', 'Melon', FR, ''), ('蘋果', 'Apples', FR, '08'), ('梨', 'Pears', FR, '08'), ('櫻桃', 'Cherries', FR, ''), ('油桃|水蜜桃|冷凍桃', 'Peaches and nectarines', FR, ''),
 ('草莓', 'Strawberries', FR, '08'), ('藍莓', 'Blueberries', FR, ''), ('奇異果', 'Kiwifruit', FR, ''), ('榴槤', 'Durian', FR, ''), ('芭樂', 'Guava', FR, ''), ('石榴', 'Pomegranate', FR, ''), ('百香果', 'Passion fruit', FR, '08'), ('荔枝', 'Lychee', FR, '08'), ('紅棗', 'Jujube', FR, ''), ('烏梅', 'Smoked plums', FR, ''), ('山楂', 'Hawthorn', FR, ''), ('火龍果', 'Dragon fruit', FR, ''), ('鳳梨', 'Pineapple', FR, ''), ('芒果', 'Mango', FR, ''), ('', 'Fruit', FR, '08'),
 ('咖啡', 'Coffee', CO, '09|21'), ('抹茶', 'Matcha', CO, ''), ('伯爵|紅茶|綠茶|金萱|阿薩姆', 'Tea', CO, '09|21'), ('可可|巧克力', 'Chocolate and cocoa', CO, '18'), ('胡椒', 'Pepper', HE, '09'), ('肉桂', 'Cinnamon', HE, ''), ('砂仁|荳蔻|豆蔻', 'Cardamom', HE, ''), ('胡荽|芫荽', 'Coriander', HE, ''), ('馬芹|孜然', 'Cumin', HE, ''), ('茴香|八角', 'Star anise and fennel', HE, ''), ('南薑|薑片', 'Ginger and galangal', HE, ''), ('薑黃', 'Turmeric', HE, ''),
 ('咖[哩喱]', 'Curry powder', HE, '09'), ('月桂葉', 'Bay leaves', HE, ''), ('百里香', 'Thyme', HE, ''), ('痲瘋柑|麻瘋柑', 'Kaffir lime leaves', HE, ''), ('', 'Spices', HE, '09'),
 ('米餅|米果', 'Rice crackers', CE, ''), ('香米|糙米|黑糙|紫米|白米|^米$|黑糯|歐米', 'Rice', CE, ''), ('炒粿條', 'Rice noodles', CE, ''), ('玉米澱粉', 'Corn starch', CE, ''), ('玉米|玉蜀黍', 'Corn', CE, '10'), ('麥', 'Wheat', CE, '10'), ('', 'Grains', CE, '10'),
 ('西洋參|人參', 'Ginseng', HE, ''), ('桂花', 'Osmanthus flowers', HE, ''), ('玫瑰', 'Rose flowers', HE, '12'), ('薄荷', 'Mint', HE, ''), ('羅勒', 'Basil', HE, ''), ('花椒', 'Sichuan pepper', HE, ''), ('仙草|涼粉草', 'Grass jelly herb', HE, ''), ('蒟蒻', 'Konjac', FR, ''), ('靈芝', 'Reishi mushroom', HE, ''), ('枸杞', 'Goji berries', FR, ''), ('茶籽', 'Tea seeds', NU, ''), ('菊花', 'Chrysanthemum', HE, ''), ('', 'Herbs and plant material', HE, '12'), ('萃取|提取', 'Plant extract', SU, '13'), ('', 'Plant extract', SU, '13'),
 ('木薯|樹薯', 'Cassava chips', CE, ''), ('蝦', 'Shrimp crackers', CE, '19'), ('魚餅|魚味', 'Fish crackers', CE, '19'), ('奶粉', 'Milk powder', MI, '19'), ('麵', 'Noodles and dough', CE, '19'), ('', 'Biscuits and snacks', CE, '19'), ('', 'Candy', CE, '17'), ('', 'Starch', CE, '11'),
 ('香蕉', 'Banana product', FR, '20'), ('波羅蜜', 'Jackfruit', FR, ''), ('龍眼', 'Longan', FR, ''), ('竹筍', 'Bamboo shoots', FR, ''), ('汁', 'Fruit juice', DR, '2009'), ('', 'Processed fruit and vegetables', FR, '20'),
 ('醬油|調味液', 'Soy sauce', SA, '2103'), ('香蕉醬', 'Banana sauce', SA, ''), ('芥末', 'Mustard and wasabi', SA, ''), ('', 'Sauces and seasonings', SA, '2103'), ('', 'Soup', SA, '2104'), ('醋', 'Vinegar', SA, ''), ('美乃滋|沙拉醬', 'Mayonnaise and dressings', SA, ''), ('膠原蛋白|口含片|維生素|營養', 'Food supplements', SU, ''), ('', 'Prepared foods', OT, '21'), ('', 'Beverages', DR, '2201|2202'), ('', 'Alcoholic drinks', AL, '22'), ('', 'Food additive', OT, '28|29|32|33|35|38')]
PEST, VET, ADD, BAC, MYC, HM, CHE, OTH, PAR = ('Pesticide residues', 'Veterinary drug residues', 'Additives and colours', 'Bacteria and mold', 'Mycotoxins', 'Heavy metals', 'Chemical contaminants', 'Other', 'Animal disease and parasites')
R = [('甲基汞|汞', HM, 'Mercury over limit'), ('鎘', HM, 'Cadmium over limit'), ('鉛', HM, 'Lead over limit'), ('砷', HM, 'Arsenic over limit'), ('二氧化硫', ADD, 'Sulfur dioxide over limit'), ('對羥苯甲酸', ADD, 'Parabens outside standard'), ('(?<!羥)苯甲酸', ADD, 'Benzoic acid outside standard'), ('己二烯酸', ADD, 'Sorbic acid outside standard'), ('去水醋酸', ADD, 'Dehydroacetic acid outside standard'), ('丙酸', ADD, 'Propionic acid outside standard'), ('水楊酸', ADD, 'Salicylic acid not permitted'), ('雙十二烷基|硫胺明|噻胺', ADD, 'Thiamine dilaurylsulfate outside standard'),
 ('蘇丹', ADD, 'Sudan dye detected'), ('著色劑|莧菜紅|食用黃色|食用紅色|食用藍色|橙黃', ADD, 'Colour not permitted'), ('糖精', ADD, 'Saccharin outside standard'), ('磺醯胺酸|甜精', ADD, 'Cyclamate outside standard'), ('甜菊', ADD, 'Steviol glycosides outside standard'), ('甜味劑|醋磺內酯鉀|阿斯巴甜|蔗糖素|二氫查', ADD, 'Sweetener outside standard'), ('銅葉綠素', ADD, 'Copper chlorophyll detected'), ('磷酸', ADD, 'Phosphates outside standard'), ('螢光增白', CHE, 'Fluorescent whitening agent detected'),
 ('蒸發殘渣|過錳酸鉀|高錳酸鉀|氯仿可溶|三聚氰胺|溶出', CHE, 'Migration from food contact material over limit'), ('大腸桿菌', BAC, 'E. coli over limit'), ('沙門氏', BAC, 'Salmonella detected'), ('李斯特', BAC, 'Listeria detected'), ('(?<!大)腸桿菌|生菌數|弧菌|葡萄球菌', BAC, 'Bacteria over limit'), ('縮水甘油', CHE, 'Glycidyl esters over limit'), ('環氧乙烷', CHE, 'Ethylene oxide detected'), ('苯.?a.?駢芘', CHE, 'Benzo[a]pyrene over limit'), ('戴奧辛', CHE, 'Dioxins over limit'), ('配醣生物鹼|茄鹼', CHE, 'Glycoalkaloids over limit'),
 ('黃麴毒素', MYC, 'Aflatoxin over limit'), ('赭麴毒素', MYC, 'Ochratoxin A over limit'), ('毒素', MYC, 'Mycotoxin over limit'), ('住肉孢子蟲', PAR, 'Sarcocystis parasite detected'), ('恩氟', VET, 'Enrofloxacin residue'), ('硝基.喃|AOZ|AMOZ|SEM', VET, 'Nitrofuran residue'), ('孔雀.?綠', VET, 'Malachite green residue'), ('氯黴素', VET, 'Chloramphenicol residue'), ('萊克多巴胺', VET, 'Ractopamine residue'), ('銫|放射', CHE, 'Radioactivity over limit')]
GENERIC = ('Sweetener outside standard', 'Mycotoxin over limit', 'Colour not permitted', 'Migration from food contact material over limit')
# used only if the detail text did not match anything above
BYREASON = [('農藥', PEST, 'Pesticide residue over limit'), ('重金屬', HM, 'Heavy metal over limit'), ('容器具', CHE, 'Migration from food contact material over limit'), ('甜味', ADD, 'Sweetener outside standard'), ('防腐', ADD, 'Preservative outside standard'), ('漂白', ADD, 'Bleaching agent outside standard'), ('抗氧化', ADD, 'Antioxidant outside standard'), ('著色', ADD, 'Colour not permitted'), ('微生物', BAC, 'Bacteria over limit'), ('真菌毒素', MYC, 'Mycotoxin over limit'), ('動物用藥', VET, 'Veterinary drug residue'), ('污染物質', CHE, 'Contaminant over limit'), ('原子塵', CHE, 'Radioactivity over limit'), ('其他衛生', OTH, 'Other (see Chinese notice)')]


def product(name, hs):
    for rx, en, cat, pre in P:
        if (not pre or re.match(pre, hs)) and re.search(rx, name): return en, cat
    UNKNOWN.setdefault('product', []).append(hs[:4] + ' ' + name)
    return 'Food product', OT


def reason(why, det, names):
    gs, hs = [], []
    def add(g, h):
        if g not in gs: gs.append(g)
        if h not in hs: hs.append(h)
    if '農藥' in why:
        rest, found = det, []
        for zh in names:  # longest names first
            if zh in rest:
                found.append((det.find(zh), names[zh])); rest = rest.replace(zh, '#')
        for m in re.finditer(r'(?<![A-Za-z])((?:\d(?:,\d)*-)?[A-Z][A-Za-z-]{2,}|\d(?:,\d)*-[A-Za-z]{1,}[A-Za-z-]*)(?=[ \d])', rest):
            found.append((det.find(m.group(1)), m.group(1).replace('2-phenyl', '2-Phenyl')))
        for _, en in sorted(found): add(PEST, en + ' residue over limit')
        head = re.split('依據|依業者|業者所|業者檢', rest)[0]
        left = [z for z in re.findall(r'([\u4e00-\u9fff‧]{2,12}|\b[a-z]{6,}) *(?=\d[\d.]* *ppm)', re.sub('檢出|殘留|農藥|及|與|成分', ' ', head)) if '代謝物' not in z and '容許量' not in z]
        if left and found:
            add(PEST, 'Other pesticide (see Chinese notice)'); UNKNOWN.setdefault('pesticide name', []).extend(left)
    for rx, g, h in R:
        if h in GENERIC and g in gs: continue
        if '農藥' in why and h.startswith('Phosphates'): continue
        if re.search(rx, det): add(g, h)
    for rx, g, h in BYREASON:
        if rx in why and g not in gs and not (hs and (g == OTH or '環氧乙烷' in det)):
            add(g, h)
            if g == PEST: UNKNOWN.setdefault('pesticide', []).append(det[:60])
    if not hs: add(OTH, 'Other (see Chinese notice)'); UNKNOWN.setdefault('reason', []).append(why + det[:60])
    v = re.search(r'(\d[\d.,]*)\s*(ppm|ppb|mg/kg|g/kg|[μµ]g/kg)', det)
    return gs[:3], hs[:5], '%s %s' % v.groups() if v and len(hs) == 1 else ''


def main():
    def rows(i):
        with urllib.request.urlopen(urllib.request.Request(URL % i, headers={'User-Agent': 'Mozilla/5.0 (compatible; foodok.org data updater)'}), timeout=120) as r: b = r.read()
        return list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'))))
    names = {}
    for r in rows(13):
        z, e = (r.get('普通名稱') or '').strip(), (r.get('國際普通名稱') or '').strip()
        if len(z) > 1 and e: names[z] = e[0].upper() + e[1:]
    # banned or renamed pesticides that are not in the residue-limit list
    names.update({'陶斯松': 'Chlorpyrifos', '普硫松': 'Prothiofos', '芬普蟎': 'Fenpyroximate', '蟎離丹': 'Chinomethionat', '賽芬蟎': 'Cyflumetofen', '二氯松': 'Dichlorvos', '必芬蟎': 'Bifenazate', '毆蟎多': 'Etoxazole', '歐殺松': 'Acephate'})
    print('pesticide names', len(names))
    names = dict(sorted(names.items(), key=lambda x: -len(x[0])))
    since = '%d-01-01' % (date.today().year - 1)
    out = []
    for r in rows(52):
        d = r['發布日期'].strip().replace('/', '-')
        if not re.match(r'20\d\d-\d\d-\d\d$', d) or d < since: continue
        z, hs = r['主旨'].strip(), r['貨品分類號列'].strip()
        o = COUNTRY.get(r['產地'].strip())
        if not o: UNKNOWN.setdefault('country', []).append(r['產地']); o = r['產地'].strip() or 'Unknown origin'
        en, cat = product(z, hs); gs, h, v = reason(r['原因'], r['不合格原因暨檢出量詳細說明'], names)
        w = r['重量'].split('/')[-1].replace(',', '').strip()
        out.append({'d': d, 's': '%s from %s: %s%s' % (en, o, '; '.join(h), ' (%s)' % v if v else ''), 'f': cat, 'o': o, 'n': 'Taiwan FDA', 'g': gs, 'h': h, 'zh': z, 'kr': re.sub(r'\s+', ' ', r['不合格原因暨檢出量詳細說明']).strip()[:200],
                    'mf': r['製造廠或出口商名稱'].strip(), 'w': float(w) if re.match(r'[\d.]+$', w) else None})
    out.sort(key=lambda x: x['d'], reverse=True)
    print('taiwan records', len(out), out[0]['d'] if out else '')
    for k, v in UNKNOWN.items(): print('NOT TRANSLATED', k, len(v), sorted(set(v))[:40])
    old = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else []
    if len(out) < 300 or (old and (out[0]['d'] < old[0]['d'] or len(out) < len(old) * .4)): raise SystemExit('taiwan: result looks wrong, nothing written')
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))


main()
