#!/usr/bin/env python3
"""Build japan.json from the official MHLW list of imported food violations (Excel files).
Usage: python3 scripts/update_japan.py [--raw data/japan_raw.json]
Covers the current and the previous Japanese fiscal year. Aborts without writing if the result looks wrong.
"""
import json, os, re, sys, unicodedata
from datetime import date, timedelta

OUT = 'japan.json'
UNKNOWN = {}


SUP = {ord(a): b for a, b in zip('⁰¹²³⁴⁵⁶⁷⁸⁹', '0123456789')}


def nk(s):
    # keep powers of ten readable: 8.9×10⁵ -> 8.9×10^5
    s = re.sub(r'[⁰¹²³⁴⁵⁶⁷⁸⁹]+', lambda m: '^' + m.group(0).translate(SUP), s or '')
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', s or '')).strip()


COUNTRY = {
 '中華人民共和国': 'China', '中国': 'China', 'アメリカ合衆国': 'United States', '米国': 'United States', 'ベトナム': 'Vietnam', 'インド': 'India',
 'タイ': 'Thailand', '大韓民国': 'South Korea', '韓国': 'South Korea', 'インドネシア': 'Indonesia', 'ウズベキスタン': 'Uzbekistan', 'イタリア': 'Italy',
 'フランス': 'France', 'ブラジル': 'Brazil', 'バングラデシュ': 'Bangladesh', '台湾': 'Taiwan', 'ネパール': 'Nepal', 'オーストラリア': 'Australia',
 'ニュージーランド': 'New Zealand', 'フィリピン': 'Philippines', 'スペイン': 'Spain', 'タンザニア': 'Tanzania', 'コートジボワール': 'Ivory Coast',
 'トルコ': 'Turkey', 'スリランカ': 'Sri Lanka', 'ドイツ': 'Germany', 'マレーシア': 'Malaysia', 'ミャンマー': 'Myanmar', 'ペルー': 'Peru',
 'パキスタン': 'Pakistan', 'カナダ': 'Canada', 'エクアドル': 'Ecuador', '英国': 'United Kingdom', 'メキシコ': 'Mexico', 'モザンビーク': 'Mozambique',
 'アイルランド': 'Ireland', 'イラン': 'Iran', 'ルーマニア': 'Romania', 'ベルギー': 'Belgium', 'スロバキア共和国': 'Slovakia', 'スロバキア': 'Slovakia',
 'カンボジア': 'Cambodia', 'スイス': 'Switzerland', 'オランダ': 'Netherlands', 'ハンガリー': 'Hungary', 'チリ': 'Chile', 'ブルキナファソ': 'Burkina Faso',
 'ガーナ': 'Ghana', 'ベネズエラ': 'Venezuela', '香港': 'Hong Kong', 'パラグアイ': 'Paraguay', 'デンマーク': 'Denmark', 'アラブ首長国連邦': 'United Arab Emirates',
 'セルビア': 'Serbia', 'ナイジェリア': 'Nigeria', 'グアテマラ': 'Guatemala', 'エストニア': 'Estonia', 'トーゴ': 'Togo', 'コスタリカ': 'Costa Rica',
 'アフガニスタン': 'Afghanistan', 'グリーンランド': 'Greenland', 'アルゼンチン': 'Argentina', 'トルクメニスタン': 'Turkmenistan', 'エジプト': 'Egypt',
 'チェコ': 'Czechia', 'チェコ共和国': 'Czechia', 'フィジー': 'Fiji', 'ブルガリア': 'Bulgaria', 'ロシア': 'Russia', 'シンガポール': 'Singapore', 'ラオス': 'Laos',
 'モンゴル': 'Mongolia', 'ポーランド': 'Poland', 'ポルトガル': 'Portugal', 'ギリシャ': 'Greece', 'オーストリア': 'Austria', 'スウェーデン': 'Sweden',
 'ノルウェー': 'Norway', 'フィンランド': 'Finland', 'ウクライナ': 'Ukraine', 'エチオピア': 'Ethiopia', 'ケニア': 'Kenya', 'ウガンダ': 'Uganda', 'マラウイ': 'Malawi',
 '南アフリカ': 'South Africa', '南アフリカ共和国': 'South Africa', 'コロンビア': 'Colombia', 'ボリビア': 'Bolivia', 'ウルグアイ': 'Uruguay', 'ニカラグア': 'Nicaragua',
 'ホンジュラス': 'Honduras', 'エルサルバドル': 'El Salvador', 'モロッコ': 'Morocco', 'チュニジア': 'Tunisia', 'イスラエル': 'Israel', 'レバノン': 'Lebanon',
 'サウジアラビア': 'Saudi Arabia', 'マダガスカル': 'Madagascar', 'セネガル': 'Senegal', 'カメルーン': 'Cameroon', 'ジョージア': 'Georgia', 'カザフスタン': 'Kazakhstan',
 'キルギス': 'Kyrgyzstan', 'リトアニア': 'Lithuania', 'ラトビア': 'Latvia', 'クロアチア': 'Croatia', 'スロベニア': 'Slovenia', 'アイスランド': 'Iceland',
 'モルディブ': 'Maldives', 'パプアニューギニア': 'Papua New Guinea', 'スーダン': 'Sudan', 'ギニア': 'Guinea', 'マリ': 'Mali', 'ベナン': 'Benin', '日本': 'Japan',
}
PORT = {
 '東京': 'Tokyo', '東京二課': 'Tokyo', '横浜': 'Yokohama', '成田空港': 'Narita Airport', '名古屋': 'Nagoya', '神戸': 'Kobe', '神戸二課': 'Kobe', '大阪': 'Osaka',
 '関西空港': 'Kansai Airport', '福岡': 'Fukuoka', '福岡空港': 'Fukuoka Airport', '川崎': 'Kawasaki', '仙台': 'Sendai', '羽田空港': 'Haneda Airport',
 '東京空港': 'Haneda Airport', '中部空港': 'Chubu Airport', '下関': 'Shimonoseki', '清水': 'Shimizu', '小樽': 'Otaru', '門司': 'Moji', '鹿児島': 'Kagoshima',
 '那覇': 'Naha', '那覇空港': 'Naha Airport', '千葉': 'Chiba', '新潟': 'Niigata', '広島': 'Hiroshima', '四日市': 'Yokkaichi', '境': 'Sakaiminato', '長崎': 'Nagasaki',
 '小松空港': 'Komatsu Airport', '千歳空港': 'New Chitose Airport', '仙台空港': 'Sendai Airport', '細島': 'Hososhima', '三崎口': 'Misaki', '佐賀': 'Saga',
}

CW, FI, ME, MI, CE, SU, AL, DR, CO, OI, NU, FR, HE, SA, OT, HO = (
 'Food contact materials', 'Fish and seafood', 'Meat and poultry', 'Milk and eggs', 'Cereals, bakery and sweets', 'Supplements and fortified foods', 'Alcohol',
 'Drinks', 'Coffee, tea and cocoa', 'Fats and oils', 'Nuts and seeds', 'Fruit and vegetables', 'Herbs and spices', 'Sauces and prepared food', 'Other food', 'Honey')

# first match wins; tested on the official product name with the bracketed brand name removed, then on the full text
FOODS = [
 (r'冷凍牛舌', 'Frozen beef tongue', ME), (r'カフェインレスコーヒー', 'Decaffeinated coffee beans', CO), (r'生鮮コーヒー豆', 'Green coffee beans', CO), (r'インスタントコーヒー', 'Instant coffee', CO),
 (r'COLD BREW COFFEE', 'Cold brew coffee', CO), (r'コーヒー', 'Coffee', CO), (r'生鮮カカオ豆', 'Cocoa beans', CO), (r'ココア', 'Cocoa powder', CO), (r'紅茶|半発酵茶|緑茶|茶葉|茶の代用品', 'Tea', CO),
 (r'ノンアルコールビール', 'Non-alcoholic beer', DR), (r'ぶどう酒', 'Wine', AL), (r'果実酒', 'Fruit wine', AL), (r'ブランデー|リキュール|^ジン$|ウイスキー|WILLIAMS PEAR|ウオッカ|スピリッツ', 'Spirits and liqueurs', AL), (r'ビール', 'Beer', AL),
 (r'グローブ|GLOVES|製.*器具|器具|容器|RETAINING RING|GASKET|dropper|まな板|製造用機械|TUMBLER|Side Plate|MAJOLIKA|^FD|^STOW|BULGARI|ポリアミド|^ソフト|SOFT PE|TRAY|CERAMIC', 'Tableware, utensils and packaging', CW),
 (r'その他のうるち精米|うるち精米|うるち玄米|もち精米', 'Rice', CE), (r'米の粉', 'Rice flour', CE), (r'ビーフン', 'Rice noodles', CE),
 (r'ピーナッツバター', 'Peanut butter', NU), (r'落花生油', 'Peanut oil', OI), (r'落花生|ピーナッツ', 'Peanuts', NU), (r'ピスタチオ', 'Pistachios', NU), (r'アーモンド', 'Almonds', NU), (r'カシュー', 'Cashew nuts', NU),
 (r'ゴマの種子', 'Sesame seeds', NU), (r'エゴマ', 'Perilla seeds', NU), (r'菜種', 'Rapeseed', NU), (r'亜麻', 'Flaxseed', NU), (r'チアシード', 'Chia seeds', NU), (r'ひまわり', 'Sunflower seeds', NU), (r'ハスの種子', 'Lotus seeds', NU), (r'ナッツ|種実|くり', 'Nuts', NU),
 (r'とうもろこしの粉', 'Corn flour', CE), (r'とうもろこし|ジャイアントコーン', 'Corn', CE), (r'小麦', 'Wheat', CE), (r'大麦', 'Barley', CE), (r'そば$', 'Buckwheat', CE), (r'こうりゃん', 'Sorghum', CE), (r'即席めん', 'Instant noodles', CE), (r'マカロニ|めん類', 'Pasta and noodles', CE),
 (r'キャッサバの粉', 'Cassava flour', CE), (r'揚げ豆', 'Fried beans', CE), (r'ひよこ豆の粉|豆類の粉', 'Bean flour', CE), (r'ひよこ豆', 'Chickpeas', CE), (r'大豆|ゆば|ソイ', 'Soy product', CE), (r'豆', 'Beans', CE),
 (r'スナック', 'Snacks', CE), (r'ビスケット|KNACKEBROT', 'Biscuits and crackers', CE), (r'チョコレート', 'Chocolate', CE), (r'キャンディー|WARHEADS|BARNETTS', 'Candy', CE), (r'ケーキ|洋菓子|パイ類', 'Cakes and pastries', CE), (r'中華菓子|菓子', 'Confectionery', CE), (r'パン|ベーカリー', 'Bread and bakery', CE),
 (r'シリアル|セレアル|オートミール|穀類', 'Cereal product', CE), (r'シロップ', 'Syrup', CE), (r'アイス|氷菓|ラクト', 'Ice cream and frozen desserts', MI), (r'チーズ', 'Cheese', MI), (r'バター$', 'Butter', MI), (r'乳飲料|ホエイ|乳製品', 'Dairy product', MI),
 (r'蒲焼きうなぎ|うなぎ', 'Eel', FI), (r'あなご', 'Conger eel', FI), (r'えび', 'Shrimp', FI), (r'かに|がに|CRAB', 'Crab', FI), (r'いか類|いか$|マツイカ|SQUID|CUTTLEFISH|イカ', 'Squid and cuttlefish', FI), (r'たこ|だこ|OCTOPUS', 'Octopus', FI), (r'まぐろ|マグロ|TUNA', 'Tuna', FI), (r'さけ|ます', 'Salmon and trout', FI),
 (r'ほたて', 'Scallops', FI), (r'貝|WHELK', 'Shellfish', FI), (r'魚卵|キャビア', 'Fish roe', FI), (r'魚肉ねり', 'Fish paste products', FI), (r'かれい|ガレイ|さんま|いわし|サヨリ|たら$|魚', 'Fish', FI), (r'わかめ|海藻', 'Seaweed', FI), (r'しゃこ|スッポン|水産', 'Seafood', FI),
 (r'カエル', 'Frog legs', ME), (r'ワニ', 'Crocodile meat', ME), (r'鶏肉', 'Chicken', ME), (r'牛肉|ジャーキー', 'Beef', ME), (r'食肉|ハム|ソーセージ', 'Meat products', ME),
 (r'冷凍赤とうがらし', 'Frozen red chili', FR), (r'とうがらし調整品', 'Chili pepper product', FR), (r'とうがらし', 'Chili pepper', HE), (r'ターメリック', 'Turmeric', HE), (r'ナツメグ', 'Nutmeg', HE), (r'クミン', 'Cumin', HE), (r'生鮮オオバコエンドロ', 'Culantro', HE), (r'コリアンダー', 'Coriander', HE), (r'花椒', 'Sichuan pepper', HE), (r'スパイス', 'Mixed spices', HE),
 (r'にんにく', 'Garlic', FR), (r'たまねぎ', 'Onions', FR), (r'だいこん', 'Radish', FR), (r'にんじん', 'Carrots', FR), (r'ツボクサ', 'Pennywort (gotu kola)', FR), (r'おくら|オクラ', 'Okra', FR), (r'スナップエンドウ|さやえんどう', 'Peas in pods', FR), (r'えだまめ', 'Edamame', FR), (r'ささげ', 'Yardlong beans', FR),
 (r'ワサビノキ', 'Moringa', FR), (r'ほうれんそう', 'Spinach', FR), (r'こまつな', 'Komatsuna', FR), (r'ブロッコリー', 'Broccoli', FR), (r'セロリ', 'Celery', FR), (r'たけのこ', 'Bamboo shoots', FR), (r'かんしょ', 'Sweet potato', FR), (r'かんぴょう', 'Dried gourd', FR), (r'アカシア|食用花', 'Edible flowers and leaves', FR),
 (r'きくらげ|きのこ|ポルチーニ', 'Mushrooms', FR), (r'酢漬け|塩漬け|塩蔵', 'Pickled vegetables', FR), (r'野菜', 'Vegetable product', FR),
 (r'ドリアン', 'Durian', FR), (r'マンゴー|MANGO', 'Mango', FR), (r'バナナ', 'Banana', FR), (r'パパイヤ', 'Papaya', FR), (r'ブルーベリ|ブル-ベリー', 'Blueberries', FR), (r'いちご', 'Strawberries', FR), (r'もも', 'Peaches', FR), (r'りんご', 'Apples', FR), (r'アップルジュース|グレープジュース|果汁|ジュース', 'Fruit juice', DR),
 (r'ライチ|レイシ', 'Lychee', FR), (r'リュウガン|ロンガン', 'Longan', FR), (r'ぶどう', 'Grapes', FR), (r'レモン', 'Lemon', FR), (r'いちじく', 'Dried figs', FR), (r'なつめやし', 'Dates', FR), (r'あんず', 'Apricots', FR), (r'うめ', 'Plums', FR), (r'アムラ', 'Amla', FR), (r'パイナップル', 'Pineapple', FR), (r'ジャム', 'Jam', FR), (r'ACAI|アサイー', 'Acai puree', FR), (r'乾燥果実', 'Dried fruit', FR), (r'果実', 'Fruit product', FR),
 (r'はちみつ', 'Honey product', HO), (r'醤油', 'Soy sauce', SA), (r'ケチャップ', 'Ketchup', SA), (r'ソース|調味料', 'Sauces and seasonings', SA), (r'スープ|シチュー', 'Soup and stew', SA),
 (r'清涼飲料|飲料|BEVERAGE|COCONUT WATER|NECTO', 'Beverages', DR), (r'植物性油脂', 'Vegetable oils', OI), (r'健康食品|クロレラ', 'Food supplements', SU),
 (r'フェニルアラニン|クエルセチン|ステビ|α-アセト|着色料|キサンタン|リゾチーム|ワックス|ヒアルロン|二酸化炭素|ピロリン酸|カフェイン|硫酸|ケイ素|ソルビン酸|デンプン|ナトリウム|グルタミン|ガム$|色素|クエン酸|タルク|アセスルファム|シュウ酸|クロロフィル|チタン|過酸化|レンネット|ソルビトール|酵素|香料', 'Food additive', OT),
]
FROZEN_RX = r'冷凍食品'

CHEM = {
 '2,4-ジクロロフェノキシ酢酸': '2,4-D', 'メピコートクロリド': 'Mepiquat chloride', 'チアメトキサム': 'Thiamethoxam', 'プロシミドン': 'Procymidone', 'クロルピリホス': 'Chlorpyrifos',
 'イミダクロプリド': 'Imidacloprid', 'ブピリメート': 'Bupirimate', 'カルバリル': 'Carbaryl', 'インドキサカルブ': 'Indoxacarb', 'トリシクラゾール': 'Tricyclazole', 'ハロキシホップ': 'Haloxyfop',
 'テブコナゾール': 'Tebuconazole', 'モノクロトホス': 'Monocrotophos', 'シロマジン': 'Cyromazine', 'ペルメトリン': 'Permethrin', 'ブプロフェジン': 'Buprofezin', 'チオジカルブ及びメソミル': 'Thiodicarb and methomyl',
 'メタミドホス': 'Methamidophos', 'フロニカミド': 'Flonicamid', 'シペルメトリン': 'Cypermethrin', 'ヘキサコナゾール': 'Hexaconazole', 'エトキサゾール': 'Etoxazole', 'ジフェノコナゾール': 'Difenoconazole',
 'ジメトモルフ': 'Dimethomorph', 'ノバルロン': 'Novaluron', 'クロルフェナピル': 'Chlorfenapyr', 'ピラクロストロビン': 'Pyraclostrobin', 'パクロブトラゾール': 'Paclobutrazol', 'エトフェンプロックス': 'Etofenprox',
 'ピリダベン': 'Pyridaben', 'カルタップ、チオシクラム及びベンスルタップ': 'Cartap group', 'アセフェート': 'Acephate', 'ビフェントリン': 'Bifenthrin', 'ミクロブタニル': 'Myclobutanil', 'トリアゾホス': 'Triazophos',
 'ピペロニルブトキシド': 'Piperonyl butoxide', 'クロチアニジン': 'Clothianidin', 'アセタミプリド': 'Acetamiprid', 'カルベンダジム': 'Carbendazim', 'フィプロニル': 'Fipronil', 'ジメトエート': 'Dimethoate',
 'オメトエート': 'Omethoate', 'プロフェノホス': 'Profenofos', 'アゾキシストロビン': 'Azoxystrobin', 'グリホサート': 'Glyphosate', 'マラチオン': 'Malathion', 'ピリミホスメチル': 'Pirimiphos-methyl',
 'ジクロルボス': 'Dichlorvos', 'フェンバレレート': 'Fenvalerate', 'デルタメトリン': 'Deltamethrin', 'シハロトリン': 'Cyhalothrin', 'メタラキシル': 'Metalaxyl', 'プロピコナゾール': 'Propiconazole',
 'イソプロチオラン': 'Isoprothiolane', 'ヘキサフルムロン': 'Hexaflumuron', 'ルフェヌロン': 'Lufenuron', 'フルアジホップ': 'Fluazifop', 'アトラジン': 'Atrazine', 'エチオン': 'Ethion', 'チアクロプリド': 'Thiacloprid', 'トリフロキシストロビン': 'Trifloxystrobin', 'ヘプタクロル': 'Heptachlor', 'ベンフラカルブ': 'Benfuracarb', 'アルドリン及びディルドリン': 'Aldrin and dieldrin',
}
VET = {'ドキシサイクリン': 'Doxycycline', 'エンロフロキサシン': 'Enrofloxacin', 'フラゾリドン': 'Furazolidone (nitrofuran)', 'フラルタドン': 'Furaltadone (nitrofuran)', 'ニトロフラントイン': 'Nitrofurantoin', 'クロラムフェニコール': 'Chloramphenicol',
 'マラカイトグリーン': 'Malachite green', 'オキシテトラサイクリン': 'Oxytetracycline', 'スルファジアジン': 'Sulfadiazine', 'スルファメトキサゾール': 'Sulfamethoxazole', 'シプロフロキサシン': 'Ciprofloxacin', 'ゼラノール': 'Zeranol', 'クレンブテロール': 'Clenbuterol', 'ラクトパミン': 'Ractopamine', 'フロルフェニコール': 'Florfenicol', 'フルベンダゾール': 'Flubendazole', 'イベルメクチン': 'Ivermectin', 'ナイカルバジン': 'Nicarbazin', 'オフロキサシン': 'Ofloxacin'}
PEST, VETG, ADD, BAC, MYC, HM, CHE, SPO, COM, FB, DOCG, OTH = (
 'Pesticide residues', 'Veterinary drug residues', 'Additives and colours', 'Bacteria and mold', 'Mycotoxins', 'Heavy metals', 'Chemical contaminants',
 'Spoilage and quality', 'Composition and nutrients', 'Foreign bodies', 'Labeling and documents', 'Other')
RULES = [
 (r'アフラトキシン', MYC, 'Aflatoxin detected'), (r'デオキシニバレノール|オクラトキシン|フモニシン|パツリン|ゼアラレノン', MYC, 'Mycotoxin over limit'),
 (r'大腸菌群', BAC, 'Coliforms detected'), (r'E\.? ?coli', BAC, 'E. coli detected'), (r'腸管出血性大腸菌|O157', BAC, 'Pathogenic E. coli (STEC) detected'), (r'細菌数', BAC, 'Bacterial count over limit'), (r'リステリア', BAC, 'Listeria monocytogenes over limit'),
 (r'サルモネラ', BAC, 'Salmonella detected'), (r'発育し(?:得|う)る微生物', BAC, 'Not sterile (live microorganisms)'), (r'ビブリオ|ブドウ球菌|クロストリジ|セレウス|緑膿菌|腸球菌', BAC, 'Harmful bacteria detected'), (r'カビ|かび', SPO, 'Mold, spoilage or odour'), (r'異臭|腐敗|変敗|変質', SPO, 'Mold, spoilage or odour'),
 (r'二酸化硫黄|亜硫酸', ADD, 'Sulfur dioxide / sulfites outside standard'), (r'ソルビン酸', ADD, 'Sorbic acid outside standard'), (r'安息香酸', ADD, 'Benzoic acid outside standard'), (r'プロピオン酸', ADD, 'Propionic acid outside standard'),
 (r'アゾルビン|キノリンイエロー|オレンジII|メタニルイエロー|パテントブルー|ローダミン|スダン|アマランス', ADD, 'Colour not permitted in Japan'), (r'食用(黄|赤|青)色', ADD, 'Colour used outside standard'), (r'TBHQ', ADD, 'TBHQ not permitted in Japan'), (r'サイクラミン酸', ADD, 'Cyclamate not permitted in Japan'),
 (r'ヨウ素化塩|ヨウ素酸カリウム', ADD, 'Iodized salt / iodate not permitted in Japan'), (r'プロピレングリコール', ADD, 'Propylene glycol outside standard'), (r'ポリソルベート', ADD, 'Polysorbate outside standard'), (r'アセスルファム|スクラロース|サッカリン|アスパルテーム', ADD, 'Sweetener outside standard'),
 (r'銅クロロフィ', ADD, 'Copper chlorophyll outside standard'), (r'ステアロイル乳酸', ADD, 'Stearoyl lactylate outside standard'), (r'ホウ砂|ホウ酸', ADD, 'Borax not permitted in Japan'), (r'過酸化水素', ADD, 'Hydrogen peroxide detected'),
 (r'カドミウム', HM, 'Cadmium over limit'), (r'(?<!亜)鉛', HM, 'Lead over limit'), (r'ヒ素|ひ素', HM, 'Arsenic over limit'), (r'水銀', HM, 'Mercury over limit'),
 (r'シアン化合物', CHE, 'Cyanide detected'), (r'フェオホルバイド', CHE, 'Pheophorbide over limit'), (r'メタノール', CHE, 'Methanol detected'), (r'蒸発残留物|総溶出物|過マンガン酸|カプロラクタム|ホルムアルデヒド|材質別規格.*亜鉛|ジブチルスズ', CHE, 'Migration from food contact material over limit'), (r'放射性物質', CHE, 'Radioactivity over limit'), (r'軽油|作業油', CHE, 'Contaminated with fuel or machine oil'),
 (r'ヒスタミン', CHE, 'Histamine over limit'), (r'貝毒|ふぐ|フグ|テトロドトキシン', 'Natural toxins', 'Natural marine toxin'), (r'遺伝子組換え', 'GMO', 'Unapproved GMO detected'), (r'放射線照射', OTH, 'Irradiation not permitted'), (r'スイートルーピン', OTH, 'Sweet lupin not permitted'),
 (r'衛生証明書', DOCG, 'Health certificate missing or incomplete'), (r'酸価|過酸化物価', SPO, 'Acid or peroxide value over limit (rancidity)'), (r'異物', FB, 'Foreign matter'),
 (r'常温で保管|保存基準', SPO, 'Storage temperature outside standard'), (r'製造基準|製造、加工', OTH, 'Manufacturing standard not met'), (r'指定外添加物', ADD, 'Additive not permitted in Japan'),
 (r'含量|純度試験|融点|強熱残分|酵素活性|水分活性|確認試験|pH|色価|性状|溶状|沈殿物|乾燥減量|比旋光度|一酸化炭素', COM, 'Composition does not meet standard'), (r'使用基準', ADD, 'Additive used outside permitted standard'),
]


def reason(t):
    x = nk(t); gs, hs = [], []
    def add(g, h):
        if g not in gs: gs.append(g)
        if h not in hs: hs.append(h)
    for k, v in VET.items():
        if k in x: add(VETG, v + ' residue')
    names = [v for k, v in CHEM.items() if k in x]
    for v in names: add(PEST, v + ' residue over limit')
    for rx, g, h in RULES:
        if re.search(rx, x):
            if h in ('Additive not permitted in Japan', 'Additive used outside permitted standard', 'Composition does not meet standard', 'Manufacturing standard not met') and hs: continue
            add(g, h)
    if not hs:
        if re.search(r'量を超えて残留', x): add(PEST, 'Pesticide residue over limit')
        else: add(OTH, 'Other (see Japanese notice)')
        UNKNOWN.setdefault('reason', []).append(x)
    elif re.search(r'量を超えて残留', x) and not names and VETG not in gs:
        add(PEST, 'Pesticide residue over limit'); UNKNOWN.setdefault('pesticide', []).append(x)
    # the first measured value, as published
    m = re.search(r'(\d[\d.,]*) ?(ppm|g/kg|mg/kg|μg/kg|μg/g|Bq/kg|μg/mL|μg/ml)', x.replace('μ', 'μ'))
    return gs[:3], hs[:4], (m.group(1) + ' ' + m.group(2)) if m and len(hs) == 1 else ''


def food(name):
    full = nk(name)
    tail = re.split(r'[::]', re.sub(r'\([^()]*(\([^()]*\)[^()]*)*\)?', '', full, count=0))
    base = tail[-1].strip() or full
    for txt in (base, full):
        for rx, en, cat in FOODS:
            if re.search(rx, txt): return en, cat
    if re.search(FROZEN_RX, full): return 'Frozen food', SA
    if 'レトルト' in full: return 'Ready-made retort food', SA
    if '農産加工品' in full: return 'Processed vegetable or grain product', FR
    UNKNOWN.setdefault('food', []).append(full)
    return 'Food product', OT


def brand(name):
    """Latin-script product name printed in brackets on the notice."""
    m = [z.strip(' -/') for z in re.findall(r'[A-Za-z][A-Za-z0-9 ,.&\'’%/+-]{3,}', nk(name))]
    m = [z for z in m if len(z) > 3]
    return max(m, key=len)[:70] if m else ''


def iso(v):
    v = v.strip()
    m = re.match(r'(20\d\d)[-/.年](\d{1,2})[-/.月](\d{1,2})', nk(v))
    if m: return '%s-%02d-%02d' % (m.group(1), int(m.group(2)), int(m.group(3)))
    try:
        d = date(1899, 12, 30) + timedelta(days=int(float(v)))
        return d.isoformat() if 2020 <= d.year <= 2100 else ''
    except ValueError:
        return ''


def build(raw):
    out = []; bad = 0
    for f in raw:
        hi = next((i for i, r in enumerate(f['rows'][:10]) if '公表日' in [nk(c) for c in r]), None)
        if hi is None: raise SystemExit('japan: header row not found in ' + f['label'])
        col = {nk(c).replace(' ', ''): i for i, c in enumerate(f['rows'][hi]) if nk(c)}
        for need in ('品名', '生産国', '不適格内容', '担当検疫所', '公表日'):
            if need not in col: raise SystemExit('japan: column missing: ' + need)
        g = lambda r, k: r[col[k]] if k in col and col[k] < len(r) else ''
        for r in f['rows'][hi + 1:]:
            d = iso(g(r, '公表日')); nm = nk(g(r, '品名'))
            if not d or not (nm or nk(g(r, '不適格内容'))): bad += 1; continue
            c = nk(g(r, '生産国')); o = COUNTRY.get(c)
            if not o: UNKNOWN.setdefault('country', []).append(c); o = c or 'Unknown origin'
            p = nk(g(r, '担当検疫所')); port = PORT.get(p)
            if not port: UNKNOWN.setdefault('port', []).append(p); port = p
            en, cat = food(nm); gs, hs, val = reason(g(r, '不適格内容'))
            out.append({'d': d, 's': '%s from %s: %s%s' % (en, o, '; '.join(hs), ' (%s)' % val if val else ''), 'f': cat, 'o': o, 'n': port, 'g': gs, 'h': hs,
                        'ko': nm, 'kr': nk(g(r, '不適格内容')), 'b': brand(nm), 'mf': nk(g(r, '製造者'))})
    out.sort(key=lambda x: x['d'], reverse=True)
    return out, bad


def main():
    if '--raw' in sys.argv:
        raw = json.load(open(sys.argv[sys.argv.index('--raw') + 1], encoding='utf-8'))
    else:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import fetch_mhlw
        raw = fetch_mhlw.fetch()
    out, bad = build(raw)
    print('japan records:', len(out), 'skipped rows:', bad, 'latest:', out[0]['d'] if out else None)
    for k, v in UNKNOWN.items(): print('NOT TRANSLATED', k, len(v), sorted(set(v))[:40])
    old = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else []
    # each April the window moves to the next fiscal year, so only a large drop is treated as an error
    if len(out) < 300 or bad > 25 or (old and (out[0]['d'] < old[0]['d'] or len(out) < len(old) * 0.4)):
        raise SystemExit('japan: result looks wrong, nothing written')
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    main()
