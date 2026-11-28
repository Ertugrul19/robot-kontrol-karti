# lcsc_lookup.py -> lcsc_map.json : pasifler icin JLC'de Basic/stoklu parca secer (kural tabanli, sonuc elle kontrol edilmeli)
import json, re, urllib.request, time

API = 'https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList'

def search(kw):
    req = urllib.request.Request(API, data=json.dumps({'keyword': kw, 'currentPage': 1, 'pageSize': 50}).encode(),
                                 headers={'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0'})
    d = json.load(urllib.request.urlopen(req, timeout=30))
    return ((d.get('data') or {}).get('componentPageInfo') or {}).get('list') or []

def volts(s):
    m = re.findall(r'(\d+(?:\.\d+)?)V\b', s); return max(map(float, m)) if m else 0

# (deger, footprint) -> (arama, paket, deger_regex, min_volt, dielektrik, tolerans)
R = lambda v, rx: (f'{v}Ω 0805 1%', '0805', rx, 0, None, '±1%')
SPEC = {
 ('100nF', 'C_0805_2012Metric'):          ('100nF 50V X7R 0805', '0805', r'\b100nF\b', 50, ('X7R',), None),
 ('100nF 50V', 'C_0805_2012Metric'):      ('100nF 50V X7R 0805', '0805', r'\b100nF\b', 50, ('X7R',), None),
 ('100nF 50V X7R', 'C_0805_2012Metric'):  ('100nF 50V X7R 0805', '0805', r'\b100nF\b', 50, ('X7R',), None),
 ('1uF', 'C_0805_2012Metric'):            ('1uF 25V 0805', '0805', r'\b1uF\b', 16, ('X7R', 'X5R'), None),
 ('1uF 16V', 'C_0805_2012Metric'):        ('1uF 25V X7R 0805', '0805', r'\b1uF\b', 16, ('X7R', 'X5R'), None),
 ('1uF 50V', 'C_0805_2012Metric'):        ('1uF 50V 0805', '0805', r'\b1uF\b', 50, ('X7R', 'X5R'), None),
 ('10nF', 'C_0805_2012Metric'):           ('10nF 50V X7R 0805', '0805', r'\b10nF\b', 16, ('X7R',), None),
 ('6.8nF', 'C_0805_2012Metric'):          ('6.8nF 50V 0805', '0805', r'\b6\.8nF\b', 16, ('X7R', 'C0G', 'NP0'), None),
 ('39pF', 'C_0805_2012Metric'):           ('39pF 50V C0G 0805', '0805', r'\b39pF\b', 16, ('C0G', 'NP0'), None),
 ('2.2uF 50V', 'C_1206_3216Metric'):      ('2.2uF 50V 1206', '1206', r'\b2\.2uF\b', 50, ('X7R', 'X5R'), None),
 ('10uF 50V', 'C_1210_3225Metric'):       ('10uF 50V 1210', '1210', r'\b10uF\b', 50, ('X7R', 'X5R'), None),
 ('47uF 10V', 'C_1210_3225Metric'):       ('47uF 1210', '1210', r'\b47uF\b', 10, ('X7R', 'X5R'), None),
 ('PWR (yesil)', 'LED_0805_2012Metric'):  ('green LED 0805', '0805', r'(?i)green', 0, None, None),
 ('10k', 'R_0805_2012Metric'):    R('10k', r'\b10kΩ'),
 ('200k', 'R_0805_2012Metric'):   R('200k', r'\b200kΩ'),
 ('1k', 'R_0805_2012Metric'):     R('1k', r'\b1kΩ'),
 ('3.9k', 'R_0805_2012Metric'):   R('3.9k', r'\b3\.9kΩ'),
 ('4.7k', 'R_0805_2012Metric'):   R('4.7k', r'\b4\.7kΩ'),
 ('220k', 'R_0805_2012Metric'):   R('220k', r'\b220kΩ'),
 ('10.2k', 'R_0805_2012Metric'):  R('10.2k', r'\b10\.2kΩ'),
 ('330', 'R_0805_2012Metric'):    R('330', r'(?<![\d.])330Ω'),
 ('47k', 'R_0805_2012Metric'):    R('47k', r'\b47kΩ'),
 ('13k', 'R_0805_2012Metric'):    R('13k', r'\b13kΩ'),
 ('84.5k', 'R_0805_2012Metric'):  R('84.5k', r'\b84\.5kΩ'),
 ('53.6k', 'R_0805_2012Metric'):  R('53.6k', r'\b53\.6kΩ'),
 ('100k', 'R_0805_2012Metric'):   R('100k', r'\b100kΩ'),
 ('523k', 'R_0805_2012Metric'):   R('523k', r'\b523kΩ'),
 ('162k', 'R_0805_2012Metric'):   R('162k', r'\b162kΩ'),
}

out = {}
for (val, fp), (kw, pkg, vrx, vmin, diel, tol) in SPEC.items():
    best = None
    for c in search(kw):
        desc = (c.get('describe') or '') + ' ' + (c.get('componentSpecificationEn') or '')
        if c.get('componentSpecificationEn') != pkg: continue
        if not re.search(vrx, desc): continue
        if vmin and volts(desc) < vmin: continue
        if diel and not any(x in desc for x in diel): continue
        if tol and tol not in desc: continue
        stock = c.get('stockCount') or 0
        if stock < 500: continue
        score = (c.get('componentLibraryType') == 'base', bool(c.get('preferredComponentFlag')), stock)
        if best is None or score > best[0]:
            best = (score, c['componentCode'], c.get('componentLibraryType'), stock, (c.get('describe') or '')[:90])
    time.sleep(0.4)
    key = val + '|' + fp
    if best:
        out[key] = dict(lcsc=best[1], type=best[2], stock=best[3], desc=best[4])
        print(f'{val:14s} {fp:20s} {best[1]:9s} {best[2]:6s} {best[3]:>8} {best[4]}')
    else:
        out[key] = None; print(f'{val:14s} {fp:20s} BULUNAMADI')
json.dump(out, open('lcsc_map.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
