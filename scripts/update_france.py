#!/usr/bin/env python3
"""Build france.json (last 12 months of food recalls) from the French government open data API, RappelConso V2."""
import json, os, re, sys, urllib.parse, urllib.request
from datetime import date, timedelta
OUT = 'france.json'; UNKNOWN = set()
CAT = {'viandes': 'Meat and poultry', "produits de la pêche et d'aquaculture": 'Fish and seafood', 'lait et produits laitiers': 'Milk and eggs', "oeufs et produits à base d'oeufs": 'Milk and eggs', 'plats préparés et snacks': 'Prepared meals and snacks', 'fruits et légumes': 'Fruit and vegetables',
 'céréales et produits de boulangerie': 'Cereals, bakery and sweets', 'produits sucrés': 'Cereals, bakery and sweets', 'aliments pour bébés': 'Baby food', 'noix et graines': 'Nuts and seeds', 'herbes et épices': 'Herbs and spices', 'aliments diététiques et nutrition': 'Supplements and fortified foods', 'cacao, café et thé': 'Coffee, tea and cocoa',
 'boissons non alcoolisées': 'Drinks', 'soupes, sauces et condiments': 'Sauces and prepared food', "beurres d'origine végétale, graisses margarines et huiles": 'Fats and oils', 'alcool et vin': 'Alcohol', 'additifs alimentaires': 'Food additives', 'miel et gelée royale': 'Honey', 'autres': 'Other food'}
PET = ('aliments pour animaux domestiques', "aliments pour animaux d'élevage")
B, C, Q, P, F, M, H, A, L, V, O = 'Bacteria and mold', 'Chemical contaminants', 'Spoilage and quality', 'Pesticide residues', 'Foreign bodies', 'Mycotoxins', 'Heavy metals', 'Additives and colours', 'Labeling and documents', 'Veterinary drug residues', 'Other'
RISK = [('listeria', B, 'Listeria monocytogenes'), ('salmonella', B, 'Salmonella'), ('shiga|stec', B, 'E. coli (STEC)'), ('escherichia', B, 'E. coli'), ('botulinum', B, 'Clostridium botulinum'), ('perfringens', B, 'Clostridium perfringens'), ('staphylo', B, 'Staphylococcus aureus'), ('bacillus', B, 'Bacillus cereus'), ('norovirus', B, 'Norovirus'), ('campylo', B, 'Campylobacter'), ('vibrio', B, 'Vibrio'), ('pseudomonas', B, 'Pseudomonas'),
 ('microbiologique|contaminants biologiques', B, 'Microbiological risk'), ('non inertes', F, 'Insects or other foreign matter'), ('inertes', F, 'Foreign matter (glass, metal, plastic)'), ('allergisantes', 'Allergens', 'Undeclared allergen'), ('étiquetage', L, 'Labelling error'), ('pesticides', P, 'Pesticide residue over limit'), ('phytosanitaires', P, 'Unauthorised pesticide'), ('histamine', C, 'Histamine'), ('biotoxines', 'Natural toxins', 'Marine biotoxins'), ('datura', 'Natural toxins', 'Tropane alkaloids (datura)'),
 ('aflatoxines', M, 'Aflatoxin'), ('patuline', M, 'Patulin'), ('ochratoxine|mycotoxine|déoxynivalénol|zéaralénone|fumonisine', M, 'Mycotoxin'), ('métaux lourds|eléments traces', H, 'Heavy metals'), ('polycycliques', C, 'PAH contaminants'), ('additifs', A, 'Additive or flavouring outside rules'), ('médicaments vétérinaires|règlement ue 37', V, 'Veterinary drug residue'), ('contaminants chimiques|risque chimique|dioxine', C, 'Chemical contaminant'), ('substance interdite', C, 'Prohibited substance'), ('dépassement de seuils', C, 'Safety threshold exceeded'),
 ('fabrication|conditionnement', 'Packaging and shelf life', 'Manufacturing or packaging fault'), ('organoleptiques', Q, 'Change in smell, taste or appearance'), ('étouffement|suffocation', O, 'Choking risk'), ('blessures|vue|brûlures|coupure', O, 'Injury risk'), ('autre risque', O, 'Other risk')]
q = urllib.parse.urlencode({'where': "categorie_produit='alimentation' and date_publication>='%s'" % (date.today() - timedelta(days=365)),
  'select': 'date_publication,sous_categorie_produit,marque_produit,libelle,modeles_ou_references,motif_rappel,risques_encourus,lien_vers_la_fiche_rappel,id,numero_version'})
if len(sys.argv) > 1: raw = json.load(open(sys.argv[1], encoding='utf-8'))
else:
    u = 'https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/rappelconso-v2-gtin-espaces/exports/json?' + q
    with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'foodok.org data updater'}), timeout=120) as r: raw = json.load(r)
out = {}
for x in raw:
    c = (x.get('sous_categorie_produit') or 'autres').strip()
    if c in PET: continue
    gs, hs = [], []
    for z in (x.get('risques_encourus') or '').lower().split('|'):
        if not z.strip(): continue
        m = next(((g, h) for rx, g, h in RISK if re.search(rx, z)), None)
        if not m: UNKNOWN.add(z); m = (O, 'Other risk')
        if m[0] not in gs: gs.append(m[0])
        if m[1] not in hs: hs.append(m[1])
    if not hs: gs, hs = [O], ['Risk not stated']
    if c not in CAT: UNKNOWN.add('category ' + c)
    nm = re.sub(r'\s+', ' ', x.get('libelle') or x.get('modeles_ou_references') or 'food product').strip()[:140]; b = (x.get('marque_produit') or '').strip()
    rec = {'d': x['date_publication'][:10], 's': '%s: %s' % (nm[0].upper() + nm[1:], ', '.join(hs)), 'f': CAT.get(c, 'Other food'), 'b': b if not re.match(r'sans marque|/$', b) else '', 'g': gs[:3], 'h': hs, 'fr': re.sub(r'\s+', ' ', x.get('motif_rappel') or '').strip()[:220], 'u': x.get('lien_vers_la_fiche_rappel') or '', 'v': x.get('numero_version') or 1}
    k = rec['u'] or x['id']
    if k not in out or out[k]['v'] <= rec['v']: out[k] = rec
out = sorted(out.values(), key=lambda r: r['d'], reverse=True)
for r in out: r.pop('v')
print('france records', len(out), out[0]['d'] if out else '')
if UNKNOWN: print('NOT TRANSLATED', sorted(UNKNOWN))
if len(out) < 300: raise SystemExit('france: result looks wrong, nothing written')
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
