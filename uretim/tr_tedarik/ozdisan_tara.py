# ozdisan_tara.py -> ozdisan_sonuc.json : her kalem icin Ozdisan'da stoklu adaylari listeler
import json, re, time, urllib.request, urllib.parse, sys

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0 Safari/537.36'

import subprocess
def get(url):
    for att in range(4):
        r = subprocess.run(['curl', '-s', '-A', UA, '-H', 'Accept-Language: tr', '-w', 'HTTPCODE%{http_code}', url], capture_output=True)
        body, _, code = r.stdout.decode('utf-8', 'ignore').rpartition('HTTPCODE')
        if code == '200': return body
        time.sleep(8 + 6 * att)
    return ''

def nextdata(h):
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', h, re.S)
    return json.loads(m.group(1))['props']['pageProps'].get('dehydratedState', {}).get('queries', []) if m else []

def leaves(cats):
    for c in cats:
        if c.get('subCategories'): yield from leaves(c['subCategories'])
        else: yield c['slug']

def search(q):
    out = []
    for qq in nextdata(get('https://www.ozdisan.com/c?search=' + urllib.parse.quote(q))):
        if qq['queryKey'][0] == 'allIndexCategories':
            for slug in list(leaves(qq['state']['data'].get('categories', [])))[:3]:
                time.sleep(2.5)
                for p in nextdata(get(f'https://www.ozdisan.com/ps/{slug}?f=&s=' + urllib.parse.quote(q))):
                    vl = (p['state'].get('data') or {}).get('variantList') if isinstance(p['state'].get('data'), dict) else None
                    if not vl: continue
                    for v in vl['data']:
                        a = v.get('availability') or {}
                        out.append(dict(sku=v['sku'], mfr=(v.get('manufacturer') or {}).get('name'), desc=v.get('description'),
                                        stock=a.get('totalStock'), moq=a.get('minimumOrderQuantity'), mult=a.get('orderQuantityMultiplier'),
                                        price=v.get('totalPrice'), path=v.get('fullPath'), id=v.get('id')))
    return out

if __name__ == '__main__':
    items = json.load(open('kalemler.json', encoding='utf-8'))
    res = {}
    try: res = json.load(open('ozdisan_sonuc.json', encoding='utf-8'))
    except Exception: pass
    for it in items:
        if it['id'] in res and res[it['id']]: continue
        found = []
        for q in it['q']:
            r = search(q); time.sleep(2.5)
            found += [x for x in r if (x['stock'] or 0) > 0]
            if found: break
        res[it['id']] = found
        best = sorted(found, key=lambda x: x['price'] or 9e9)[:3]
        print(f"{it['id']:12s} {len(found):>3} aday  " + ' | '.join(f"{b['sku']} st{b['stock']} {b['price']}TL moq{b['moq']}" for b in best), flush=True)
        json.dump(res, open('ozdisan_sonuc.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
