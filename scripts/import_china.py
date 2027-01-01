#!/usr/bin/env python3
"""Add one monthly GACC list (附件1 YYYY年M月未准入境的食品信息.pdf) to china.json.
Usage: python3 -I scripts/import_china.py FILE.pdf [--write]
Existing months are never changed. Stops if anything could not be translated.
"""
import json, re, sys
import pdfplumber

COUNTRY = {'厄瓜多尔': 'Ecuador', '美国': 'United States', '俄罗斯': 'Russia', '印度': 'India', '越南': 'Vietnam', '泰国': 'Thailand', '巴西': 'Brazil', '日本': 'Japan',
 '印度尼西亚': 'Indonesia', '马来西亚': 'Malaysia', '中国台湾': 'Taiwan', '韩国': 'South Korea', '白俄罗斯': 'Belarus', '阿根廷': 'Argentina', '孟加拉国': 'Bangladesh', '伊朗': 'Iran',
 '挪威': 'Norway', '菲律宾': 'Philippines', '缅甸': 'Myanmar', '澳大利亚': 'Australia', '法国': 'France', '哈萨克斯坦': 'Kazakhstan', '中国香港': 'Hong Kong', '中国澳门': 'Macau',
 '比利时': 'Belgium', '意大利': 'Italy', '新西兰': 'New Zealand', '巴基斯坦': 'Pakistan', '乌拉圭': 'Uruguay', '希腊': 'Greece', '肯尼亚': 'Kenya', '西班牙': 'Spain', '波兰': 'Poland',
 '英国': 'United Kingdom', '科特迪瓦': 'Ivory Coast', '柬埔寨': 'Cambodia', '法罗群岛': 'Faroe Islands', '朝鲜': 'North Korea', '加拿大': 'Canada', '瑞士': 'Switzerland', '德国': 'Germany',
 '智利': 'Chile', '秘鲁': 'Peru', '土耳其': 'Turkey', '丹麦': 'Denmark', '荷兰': 'Netherlands', '沙特阿拉伯': 'Saudi Arabia', '委内瑞拉': 'Venezuela', '阿曼': 'Oman', '摩尔多瓦': 'Moldova',
 '蒙古': 'Mongolia', '玻利维亚': 'Bolivia', '老挝': 'Laos', '冰岛': 'Iceland', '格陵兰': 'Greenland', '阿富汗': 'Afghanistan', '乌兹别克斯坦': 'Uzbekistan', '吉尔吉斯斯坦': 'Kyrgyzstan',
 '斯里兰卡': 'Sri Lanka', '新加坡': 'Singapore', '乌克兰': 'Ukraine', '葡萄牙': 'Portugal', '奥地利': 'Austria', '爱尔兰': 'Ireland', '瑞典': 'Sweden', '埃及': 'Egypt', '墨西哥': 'Mexico', '南非': 'South Africa',
 '坦桑尼亚': 'Tanzania', '埃塞俄比亚': 'Ethiopia', '尼泊尔': 'Nepal', '匈牙利': 'Hungary', '保加利亚': 'Bulgaria', '格鲁吉亚': 'Georgia', '捷克': 'Czechia', '哥伦比亚': 'Colombia', '土库曼斯坦': 'Turkmenistan', '莫桑比克': 'Mozambique'}
PORT = {'上海': 'Shanghai', '天津': 'Tianjin', '深圳': 'Shenzhen', '广州': 'Guangzhou', '厦门': 'Xiamen', '湛江': 'Zhanjiang', '福州': 'Fuzhou', '青岛': 'Qingdao', '成都': 'Chengdu', '哈尔滨': 'Harbin',
 '乌鲁木齐': 'Urumqi', '宁波': 'Ningbo', '南宁': 'Nanning', '杭州': 'Hangzhou', '南京': 'Nanjing', '大连': 'Dalian', '黄埔': 'Huangpu', '济南': 'Jinan', '重庆': 'Chongqing', '拱北': 'Gongbei', '海口': 'Haikou',
 '江门': 'Jiangmen', '汕头': 'Shantou', '武汉': 'Wuhan', '北京': 'Beijing', '呼和浩特': 'Hohhot', '郑州': 'Zhengzhou', '西安': "Xi'an", '昆明': 'Kunming', '长沙': 'Changsha', '合肥': 'Hefei', '石家庄': 'Shijiazhuang',
 '满洲里': 'Manzhouli', '沈阳': 'Shenyang', '长春': 'Changchun', '太原': 'Taiyuan', '兰州': 'Lanzhou', '南昌': 'Nanchang', '贵阳': 'Guiyang'}
FI, ME, MI, CE, SU, AL, DR, CO, OI, NU, FR, HE, SA, HO, OT = ('Fish and seafood', 'Meat and poultry', 'Milk and eggs', 'Cereals, bakery and sweets', 'Supplements and fortified foods', 'Alcohol', 'Drinks',
 'Coffee, tea and cocoa', 'Fats and oils', 'Nuts and seeds', 'Fruit and vegetables', 'Herbs and spices', 'Sauces and prepared food', 'Honey', 'Other food')
# (HS code prefix, product name regex, English, category) - first match wins
P = [
 ('1901', '配方奶粉|配方乳粉', 'Infant and toddler formula', MI), ('0307|1605', '扇贝', 'Scallops', FI), ('2106', '调味酱', 'Sauces and seasonings', SA),
 ('0306|1605', '海螯虾', 'Deep-sea prawns', FI), ('1605', '海参|刺参', 'Sea cucumber', FI), ('0308', '海胆', 'Sea urchin', FI), ('1602', '山羊', 'Cooked goat meat', ME), ('1602', '羊', 'Cooked sheep or goat meat', ME), ('0504', '猪', 'Pork intestines', ME),
 ('0410', '燕窝', 'Bird nest', MI), ('0801', '巴西果', 'Brazil nuts', NU), ('0802|2008', '夏威夷果', 'Macadamia nuts', NU), ('0802|2008', '松子', 'Pine nuts', NU), ('2008', '巴旦木|扁桃', 'Almonds', NU), ('2008', '开心果', 'Pistachios', NU),
 ('2008', '榴莲', 'Durian', FR), ('2008', '番石榴', 'Preserved guava', FR), ('2008', '奇异果|猕猴桃', 'Kiwifruit pulp', FR), ('2008', '椰子', 'Coconut product', NU), ('2007', '', 'Jams and fruit preparations', SA), ('2105', '', 'Ice cream', CE), ('3504', '豌豆', 'Pea protein', OT),
 ('0207|1602', '火鸡', 'Turkey meat', ME), ('0207|1602', '鸡爪|凤爪|鸡脚', 'Chicken feet', ME), ('0207', '翅', 'Chicken wings', ME), ('0207|160232', '', 'Chicken', ME),
 ('0201|0202|020610|02062|1602.*', '牛', 'Beef', ME), ('0201|0202', '', 'Beef', ME), ('0203|02063|02064', '', 'Pork', ME), ('0204', '', 'Lamb', ME), ('0504', '牛', 'Beef tripe', ME),
 ('03|1604|1605', '鱿鱼', 'Squid', FI), ('03|1605', '墨鱼', 'Cuttlefish', FI), ('03|1605', '虾', 'Shrimp', FI), ('03|1604', '鲑|三文鱼', 'Salmon', FI), ('03', '黄姑鱼|叫姑鱼', 'Croaker fish', FI), ('03', '鲳', 'Pomfret fish', FI), ('03', '贝', 'Clams', FI), ('03|1605', '海参', 'Sea cucumber', FI), ('03|1605', '蟹', 'Crab', FI),
 ('03|1605', '龙虾', 'Lobster', FI), ('0302|0303|0304|0305|1604', '', 'Fish', FI),
 ('0401', '', 'Milk and cream', MI), ('0402', '', 'Milk powder', MI), ('0403', '', 'Yogurt and fermented milk', MI), ('0406', '', 'Cheese', MI), ('0409', '', 'Honey', HO),
 ('0801', '腰果', 'Cashew nuts', NU), ('0802', '巴旦木|扁桃', 'Almonds', NU), ('0802', '开心果', 'Pistachios', NU), ('0802|2008', '核桃', 'Walnuts', NU), ('0811|0810', '榴莲', 'Durian', FR), ('0811', '', 'Frozen fruit', FR), ('2006', '芒果', 'Dried mango', FR), ('2006', '', 'Candied fruit', FR), ('0813', '', 'Dried fruit', FR), ('1212', '魔芋', 'Dried konjac', FR), ('2005', '玉米', 'Sweet corn powder', FR),
 ('0901|2101', '咖啡', 'Coffee', CO), ('0902|2101', '茶', 'Tea', CO), ('1806|1905|2106', '巧克力苦味酒', 'Cocktail bitters', AL), ('1806', '', 'Chocolate', CE),
 ('0904', '辣椒', 'Chili powder', HE), ('0904', '', 'Pepper', HE), ('0909', '芫荽', 'Coriander powder', HE), ('0910', '玛沙拉', 'Masala spice mix', HE), ('0909|0910', '', 'Spices', HE),
 ('1006', '糯米', 'Glutinous rice', CE), ('100640', '', 'Broken rice', CE), ('1006', '', 'Rice', CE), ('1101', '', 'Wheat flour', CE), ('110814', '', 'Tapioca starch', CE),
 ('1514', '', 'Rapeseed oil', OI), ('1512', '', 'Sunflower oil', OI), ('1515', '牛油果', 'Avocado oil', OI), ('1509', '', 'Olive oil', OI), ('1517', '', 'Margarine and shortening', OI), ('15', '', 'Vegetable oils', OI),
 ('1901', '粉|面团', 'Flour mixes and dough', CE), ('1902', '馄饨', 'Wonton dumplings', CE), ('1902', '', 'Pasta and noodles', CE), ('1904', '', 'Cereals and snacks', CE), ('1905', '薯片', 'Potato chips', CE), ('1905', '蛋糕|糕点', 'Cakes and pastries', CE), ('1905', '', 'Biscuits', CE), ('1704', '', 'Candy', CE), ('17', '', 'Sugars and syrups', CE),
 ('2001', '辣椒', 'Pickled chili pepper', SA), ('2001', '', 'Pickled vegetables', SA), ('2009', '椰子', 'Coconut water', DR), ('2009', '', 'Fruit juice', DR), ('210310', '', 'Soy sauce', SA), ('2103', '', 'Sauces and seasonings', SA), ('2104', '', 'Soups and broths', SA), ('2209', '', 'Vinegar', SA),
 ('220299', '乳酸菌', 'Fermented milk drink', DR), ('2202', '茶', 'Tea drinks', DR), ('2202', '滴液', 'Fortified drops', SU), ('2201|2202', '', 'Beverages', DR), ('2203', '', 'Beer', AL), ('2204', '', 'Wine', AL), ('2206', '', 'Fermented and flavoured alcohol', AL), ('2208', '', 'Spirits and liqueurs', AL), ('2205', '', 'Vermouth', AL),
 ('2106', '酵母', 'Yeast extract', SA), ('2106', '', 'Food supplements and prepared foods', SU), ('2102', '', 'Cultures and enzymes', OT)]
F = ' exceeds or fails Chinese standard'; D = ' does not meet standard'
SPO, ADD, VET, LAB, REG, ANI, PAC, BAC, HM, CHE, COMP, PES, MYC = ('Spoilage and quality', 'Additives and colours', 'Veterinary drug residues', 'Labeling and documents', 'Not registered or not approved', 'Animal disease and parasites',
 'Packaging and shelf life', 'Bacteria and mold', 'Heavy metals', 'Chemical contaminants', 'Composition and nutrients', 'Pesticide residues', 'Mycotoxins')
R = [('呋喃唑酮', VET, 'Furazolidone (nitrofuran)' + F), ('胭脂红', ADD, 'Ponceau red dye' + F), ('酸性红', ADD, 'Acid red (carmoisine) dye' + F), ('亮蓝', ADD, 'Brilliant blue dye' + F), ('碱性嫩黄', CHE, 'Auramine O (industrial dye)' + F), ('山梨糖醇', ADD, 'Sorbitol' + F),
 ('热变性蛋白', COMP, 'Heat-denatured protein (cooking check) does not meet China-Mongolia requirements'), ('烟酸', COMP, 'Niacin' + D), ('检出辅酶Q10', COMP, 'Coenzyme Q10 detected'), ('铝(?:不|检)', HM, 'Aluminium' + F), ('携带有害生物', ANI, 'Pests detected'), ('对于糖果的定义', COMP, 'Does not meet the Chinese standard definition of candy'),
 ('标签不合格', LAB, 'Label does not meet requirements'), ('货证不符', LAB, 'Goods do not match documents'), ('未按要求提供证书', LAB, 'Required certificate not provided'), ('境外食品生产企业注册', REG, 'Foreign producer not registered'), ('产品未获准入', REG, 'Product not approved for import'),
 ('未获(?:检疫)?准入的', REG, 'Contains unapproved animal or plant ingredient'), ('新食品原料', REG, 'Unapproved novel food ingredient'), ('检出动物疫病', ANI, 'Animal disease detected'), ('寄生虫', ANI, 'Parasites detected'), ('感官检验', SPO, 'Sensory test (appearance, smell)' + F), ('污秽腐败', SPO, 'Spoiled or putrid'),
 ('产品霉变', BAC, 'Moldy product'), ('霉菌和酵母', BAC, 'Mold and yeast count' + F), ('霉菌', BAC, 'Mold count' + F), ('菌落总数', BAC, 'Total plate count' + F), ('大肠菌群', BAC, 'Coliforms' + F), ('沙门氏菌', BAC, 'Salmonella detected'), ('李斯特', BAC, 'Listeria detected'),
 ('挥发性盐基氮', SPO, 'Volatile basic nitrogen (spoilage)' + F), ('酸价', SPO, 'Acid value (rancidity)' + F), ('过氧化值', SPO, 'Peroxide value (rancidity)' + F), ('焦亚硫酸钠', ADD, 'Sodium metabisulfite' + F), ('二氧化硫', ADD, 'Sulfur dioxide' + F), ('磷酸', ADD, 'Phosphates' + F), ('山梨酸', ADD, 'Sorbic acid' + F), ('苯甲酸', ADD, 'Benzoic acid' + F),
 ('姜黄素', ADD, 'Curcumin' + F), ('二氧化钛', ADD, 'Titanium dioxide' + F), ('呋喃西林', VET, 'Nitrofurazone (nitrofuran)' + F), ('氯霉素', VET, 'Chloramphenicol' + F), ('醋酸美仑孕酮', VET, 'Melengestrol acetate' + F), ('醋酸甲羟孕酮', VET, 'Medroxyprogesterone acetate' + F), ('啶蜱脲', VET, 'Fluazuron' + F), ('氧氟沙星', VET, 'Ofloxacin' + F),
 ('镉', HM, 'Cadmium' + F), ('铅', HM, 'Lead' + F), ('砷', HM, 'Arsenic' + F), ('汞', HM, 'Mercury' + F), ('特丁硫磷', PES, 'Terbufos' + F), ('脱氧雪腐镰刀菌烯醇', MYC, 'Deoxynivalenol (DON)' + F), ('黄曲霉毒素', MYC, 'Aflatoxin' + F), ('氰化物', CHE, 'Cyanide' + F), ('甲醇', CHE, 'Methanol' + F), ('苯并', CHE, 'Benzo[a]pyrene' + F),
 ('核黄素', COMP, 'Vitamin B2' + D), ('维生素A', COMP, 'Vitamin A' + D), ('维生素C', COMP, 'Vitamin C' + D), ('维生素D', COMP, 'Vitamin D' + D), ('钙', COMP, 'Calcium' + D), ('铁', COMP, 'Iron' + D), ('锌', COMP, 'Zinc' + D), ('水分', COMP, 'Moisture' + D),
 ('储存温度', PAC, 'Storage temperature' + F), ('保质期', PAC, 'Shelf life does not meet standard'), ('包装', PAC, 'Packaging does not meet requirements')]
cl = lambda s: re.sub(r'\s', '', s or '')


def reason(t):
    gs, hs = [], []
    for part in re.split(r'(?:^|[；;])\d\.', cl(t)):
        if not part: continue
        if '转基因' in part:
            genes = sorted(set(re.findall(r'pCaMV35S|pFMV35S|tE9|tNOS|GOX|BAR|PAT|CTP2-CP4-EPSPS|(?<!CTP2-)CP4-EPSPS', part)))
            g, h = 'GMO', ('Unlabelled' if '未标示' in part else 'Unauthorized') + ' GMO detected' + (' (%s)' % ', '.join(genes) if genes else '')
        else:
            m = next(((g, h) for rx, g, h in R if re.search(rx, part)), None)
            if not m: return None
            g, h = m
        if g not in gs: gs.append(g)
        if h not in hs: hs.append(h)
    return (gs, hs) if hs else None


def main():
    rows, txt = [], ''
    with pdfplumber.open(sys.argv[1]) as doc:
        for p in doc.pages:
            txt = txt or cl(p.extract_text())
            for t in p.extract_tables({'text_x_tolerance': 1}):
                rows += [[(c or '').replace('\n', ' ').strip() for c in r] for r in t]
    m = re.search(r'(20\d\d)年(\d{1,2})月未准入境的食品信息', txt)
    if not m: raise SystemExit('not a GACC food list')
    ym = '%s-%02d' % (m.group(1), int(m.group(2)))
    rows = [r for r in rows if cl(r[0]).isdigit()]
    if [int(cl(r[0])) for r in rows] != list(range(1, len(rows) + 1)): raise SystemExit('row numbers are not continuous')
    new, bad = [], []
    for r in rows:
        hs, zh, o, port, rs = cl(r[1]), r[3], COUNTRY.get(cl(r[4])), PORT.get(cl(r[11])), reason(r[10])
        p = next(((en, cat) for h, rx, en, cat in P if re.match(h, hs) and re.search(rx, cl(zh))), None)
        w = float(cl(r[9]).replace(',', ''))
        if not (o and port and rs and p): bad.append(r); continue
        new.append({'d': ym, 's': '%s from %s: %s' % (p[0], o, '; '.join(rs[1])), 'f': p[1], 'o': o, 'n': port, 'g': rs[0], 'h': rs[1], 'zh': cl(zh), 'mf': re.sub(r' +', ' ', r[5]), 'w': w})
    print(ym, 'rows', len(rows), 'ready', len(new))
    for r in bad: print('NOT TRANSLATED', r)
    if bad: raise SystemExit(1)
    old = json.load(open('china.json', encoding='utf-8'))
    if any(x['d'] == ym for x in old): raise SystemExit(ym + ' is already in china.json')
    out = sorted(new + old, key=lambda x: x['d'], reverse=True)
    if '--write' in sys.argv:
        json.dump(out, open('china.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print('china.json', len(old), '->', len(out))
    json.dump(new, open('/tmp/new.json', 'w', encoding='utf-8'), ensure_ascii=False)


main()
