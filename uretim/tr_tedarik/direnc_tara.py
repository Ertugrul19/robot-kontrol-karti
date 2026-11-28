# direnc_tara.py -> direnc_sonuc.json : Direnc.net arama sonuclari (PRODUCT_DATA)
import json, re, time, urllib.request, urllib.parse

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0 Safari/537.36'
Q2 = {
 'C_1u': ['1uf 50v 0805', '1uf 0805'], 'C_100n': ['100nf 50v 0805', '100nf 0805'], 'C_2u2': ['2.2uf 1206'],
 'C_6n8': ['6.8nf 0805', '6n8 0805'], 'C_39p': ['39pf 0805'], 'C_47u': ['47uf 1210'], 'C_10u50': ['10uf 50v 1210', '10uf 1210'],
 'C_10n': ['10nf 0805'], 'D_BZT12': ['bzt52c12', '12v zener sod123'], 'D_SMCJ28': ['smcj28a'], 'D_B560C': ['b560c', 'ss56 smc', 'sk56'],
 'D_B5819': ['b5819w', 'sod123 schottky'], 'D_LEDG': ['0805 yesil led', '0805 smd led yeşil'], 'D_4148': ['1n4148w'],
 'Q_3904': ['mmbt3904'], 'U_TPS': ['tps54360'], 'U_AP2112': ['ap2112k'], 'U_AHCT': ['74ahct1g125'], 'RV_3296': ['3296w 10k'],
 'R_0805': ['0805 smd direnç 1%', '0805 direnç'],
}
Q = {
 'C_470u':   ['470uf 50v'],
 'BZ_5V':    ['aktif buzzer 5v', 'buzzer 5v 12mm'],
 'HDR_M40':  ['40 pin erkek header 2.54', '1x40 erkek header'],
 'KLEMENS':  ['klemens 5.08 2 pin', '2 li klemens 5.08'],
 'ESP32':    ['esp32 devkit 30 pin', 'esp32 wroom 30 pin'],
 'XT60PW':   ['xt60pw', 'xt60 pcb yatay'],
 'SW_SLIDE': ['ss12d00', 'ss-12d00 kayar anahtar'],
 'SW_TACT':  ['5x5 smd tact', 'smd buton 5.1x5.1'],
 'SHUNT':    ['2512 shunt 3mr', '0.003 ohm 2512'],
 'IND10u':   ['10uh 10a smd bobin', 'mda1365'],
 'WS2812':   ['ws2812b smd led 5050'],
}

def get(url):
    for att in range(3):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=40).read().decode('utf-8', 'ignore')
        except Exception:
            time.sleep(6)
    return ''

import sys
Q = Q2 if 'pasif' in sys.argv else Q
res = {}
for k, qs in Q.items():
    items = []
    for q in qs:
        h = get('https://www.direnc.net/arama?q=' + urllib.parse.quote(q))
        for m in re.finditer(r"PRODUCT_DATA\.push\(JSON\.parse\('(.*?)'\)\);", h):
            s = m.group(1).encode().decode('unicode_escape').encode('latin-1', 'ignore').decode('utf-8', 'ignore')
            try: d = json.loads(s)
            except Exception: continue
            items.append(dict(id=d.get('id'), name=d.get('name'), price=d.get('total_sale_price'), stock=d.get('quantity'),
                              available=d.get('available'), url='https://www.direnc.net' + (d.get('url') or ''), brand=d.get('brand')))
        time.sleep(3)
        if items: break
    seen = set(); items = [i for i in items if not (i['id'] in seen or seen.add(i['id']))]
    res[k] = items
    print(f'== {k} ({len(items)})')
    for i in items[:8]:
        print(f"   {str(i['price']):>8} TL  stok {str(i['stock']):>6} {'OK' if i['available'] else '--'}  {i['name'][:70]}")
json.dump(res, open('direnc_sonuc2.json' if 'pasif' in sys.argv else 'direnc_sonuc.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
