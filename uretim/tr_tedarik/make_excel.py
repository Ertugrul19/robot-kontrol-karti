# make_excel.py -> Masaustu/robot_kontrol_karti_parca_listesi.xlsx
import csv, json, os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.comments import Comment
from openpyxl.utils import get_column_letter

U = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))          # uretim/
OUT = r'C:\Users\ertug\OneDrive\Desktop\robot_kontrol_karti_parca_listesi.xlsx'
bom = list(csv.reader(open(os.path.join(U, 'robot_kontrol_karti_BOM_JLC.csv'), encoding='utf-8')))[1:]
lc = json.load(open(os.path.join(U, 'tr_tedarik', 'lcsc_fiyat.json'), encoding='utf-8'))

THT = {'C98732', 'C22355741', 'C49190453'}           # J1 XT60, SW1, RV1
DIRENC = {  # LCSC kodu -> (Direnc.net urun adi, birim TL KDV dahil, not)
    'C50254': ('2.2uF 50V X7R 1206 (Samsung)', 1.29, ''),
    'C12747': ('12V 500mW SOD123 zener (Hottech)', 1.36, ''),
    'C85100': ('B560C-13-F (Diodes)', 16.42, ''),
    'C8598':  ('B5819W (Hottech)', 2.45, 'Direnc.net stoğu az (7)'),
    'C81598': ('1N4148W-HT (Hottech)', 0.39, 'Sepette min. paket ~10 adet'),
    'C20526': ('MMBT3904 (Onsemi)', 1.16, ''),
}
YEDEK = {'C90964': 1, 'C536719': 2}
skey = lambda r: (''.join(c for c in r if c.isalpha()), int(''.join(c for c in r if c.isdigit()) or 0))

rows = []
VAL_FIX = {'C28323': '1uF 50V X7R (tüm 1uF\'ler)', 'C49678': '100nF 50V X7R', 'C1710': '10nF 50V X7R'}
for v, refs, fp, code in bom:
    v = VAL_FIX.get(code, v)
    info = lc.get(code) or {}
    n = len(refs.split(','))
    if code in DIRENC:
        name, tl, note = DIRENC[code]
        rows.append(dict(refs=refs, val=v, fp=fp, mnt='SMD', n=n, sp=YEDEK.get(code, 0), sup='Direnc.net',
                         lcsc=code, mpn=name, mfr='', price=tl, cur='TL', stock=None, note=note))
    else:
        p1 = (info.get('prices') or [(1, None)])[0][1]
        note = 'Kritik – Türkiye\'de yok' if code in ('C90964', 'C536719', 'C2847583', 'C154669', 'C98732') else ''
        if code == 'C524806': note = 'Özdisan\'da TPS54360DDAR var (158 TL); LCSC daha uygun'
        rows.append(dict(refs=refs, val=v, fp=fp, mnt='THT' if code in THT else 'SMD', n=n, sp=YEDEK.get(code, 0),
                         sup='LCSC', lcsc=code, mpn=info.get('mpn', ''), mfr=info.get('brand', ''), price=p1, cur='USD',
                         stock=info.get('stock'), note=note))
# elle lehimlenecek THT parcalar (gruplanmis)
rows += [
    dict(refs='C2,C3', val='470uF 50V elektrolitik', fp='CP_Radial_D10.0mm_P5.00mm', mnt='THT', n=2, sp=0, sup='Direnc.net',
         lcsc='', mpn='470uF 50V 10x20mm (Lescon)', mfr='Lescon', price=7.16, cur='TL', stock=None, note=''),
    dict(refs='J2,J3', val='Motor klemensi 2 pin 5.08 mm', fp='TerminalBlock_Phoenix_MKDS-3-2-5.08', mnt='THT', n=2, sp=0,
         sup='Direnc.net', lcsc='', mpn='2 pin 0 no 5.08 mm yeşil klemens', mfr='Kaifeng/Jinkai', price=2.83, cur='TL',
         stock=None, note='Kablo girişi kart kenarına bakacak şekilde'),
    dict(refs='J6-J11,J15,JP1 (1x3) · J12-J14 (1x4)', val='Pin header erkek 2.54 mm (36 pin)', fp='PinHeader_1x03/1x04_P2.54mm',
         mnt='THT', n=1, sp=0, sup='Direnc.net', lcsc='', mpn='1x40 12 mm erkek header (keserek)', mfr='', price=4.28,
         cur='TL', stock=None, note='Kart başı 1 adet 1x40 şerit yeter'),
    dict(refs='BZ1', val='Aktif buzzer 5 V', fp='Buzzer_12x9.5RM7.6', mnt='THT', n=1, sp=0, sup='Direnc.net', lcsc='',
         mpn='12 mm aktif buzzer 5-12 V', mfr='Weidily', price=7.74, cur='TL', stock=None, note=''),
    dict(refs='U5', val='ESP32 DevKit V1 30 pin', fp='ESP32_DevKit_V1_30pin_THT', mnt='THT', n=1, sp=0, sup='Elde / Robotistan',
         lcsc='', mpn='ESP32-WROOM-32 DevKit V1 (30 pin)', mfr='', price=None, cur='TL', stock=None,
         note='Fiyatı gir; elinde varsa Durum = Elde'),
]
# DNP (yerlestirilmez) direncler - bilgi icin
try:
    S = r'C:\Users\ertug\AppData\Local\Temp\claude\9519414f725d5b3e\54029686-28e7-4972-bac9-9325d6b9ef81\scratchpad\sch_bom.csv'
    dnp = [r for r in csv.DictReader(open(S, encoding='utf-8')) if r.get('DNP')]
except Exception:
    dnp = []
if dnp:
    vals = sorted({r['Value'] for r in dnp})
    rows.append(dict(refs=','.join(sorted((r['Ref'] for r in dnp), key=skey)), val='DNP – ' + '/'.join(vals),
                     fp=dnp[0]['Footprint'].split(':')[-1], mnt='SMD', n=0, sp=0, sup='—', lcsc='', mpn='', mfr='',
                     price=None, cur='TL', stock=None, note='Yerleştirilmez (isteğe bağlı)'))
rows.sort(key=lambda r: (0 if r['sup'] == 'LCSC' else 1 if r['sup'] == 'Direnc.net' else 2, skey(r['refs'].split(',')[0].split(' ')[0])))

# ---------------- workbook ----------------
F = 'Arial'
font = lambda **k: Font(name=F, size=k.pop('size', 10), **k)
thin = Side(style='thin', color='BFBFBF'); border = Border(left=thin, right=thin, top=thin, bottom=thin)
HDR = PatternFill('solid', fgColor='1F3864'); INP = PatternFill('solid', fgColor='FFFF00'); ZEB = PatternFill('solid', fgColor='F2F5FA')
BLUE = '0000FF'

wb = Workbook(); ws = wb.active; ws.title = 'Parça Listesi'
ws['A1'] = 'Robot Kontrol Kartı – Parça Listesi'; ws['A1'].font = font(size=14, bold=True)
ws['A2'] = 'ESP32 DevKit + 2× DRV8701E / IPD053N06N H-köprü · github.com/Ertugrul19/robot-kontrol-karti'; ws['A2'].font = font(color='555555')
ws['A3'] = 'Kit (kart) sayısı'; ws['C3'] = 2
ws['A4'] = 'USD/TRY kuru'; ws['C4'] = 42.0
for c in ('C3', 'C4'):
    ws[c].fill = INP; ws[c].font = font(color=BLUE, bold=True); ws[c].border = border
ws['C4'].number_format = '0.00'
ws['C4'].comment = Comment('Varsayım: güncel kuru buraya gir. USD fiyatlı satırların TL karşılığı bu hücreden hesaplanır.', 'Claude')
ws['C3'].comment = Comment('Kaç kartlık set alınacağı. Sipariş adedi = kart başı adet × kit + yedek.', 'Claude')
ws['D3'] = '← sarı hücreler düzenlenebilir'; ws['D3'].font = font(italic=True, color='555555')

H = ['No', 'Referanslar', 'Değer / Açıklama', 'Kılıf', 'Montaj', 'Kart başı adet', 'Yedek', 'Sipariş adedi',
     'Tedarikçi', 'LCSC kodu', 'Üretici parça no / ürün', 'Üretici', 'Birim fiyat', 'Para birimi',
     'Birim fiyat (TL)', 'Toplam (TL)', 'LCSC stok', 'Durum', 'Not']
HR = 6
for i, h in enumerate(H, 1):
    c = ws.cell(HR, i, h); c.font = font(bold=True, color='FFFFFF'); c.fill = HDR
    c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True); c.border = border
ws.row_dimensions[HR].height = 30
r0 = HR + 1
for k, d in enumerate(rows):
    r = r0 + k
    vals = [k + 1, d['refs'], d['val'], d['fp'], d['mnt'], d['n'], d['sp'], f'=F{r}*$C$3+G{r}', d['sup'], d['lcsc'],
            d['mpn'], d['mfr'], d['price'], d['cur'], f'=IF(M{r}="","",IF(N{r}="USD",M{r}*$C$4,M{r}))',
            f'=IF(O{r}="","",H{r}*O{r})', d['stock'], 'Sipariş edilecek' if d['sup'] != '—' else '—', d['note']]
    for i, v in enumerate(vals, 1):
        c = ws.cell(r, i, v); c.font = font(); c.border = border
        if k % 2: c.fill = ZEB
    for col in ('F', 'G', 'M'):
        ws[f'{col}{r}'].font = font(color=BLUE)
    ws[f'M{r}'].number_format = '#,##0.0000' if d['cur'] == 'USD' else '#,##0.00'
    ws[f'O{r}'].number_format = '#,##0.00'; ws[f'P{r}'].number_format = '#,##0.00'
    ws[f'Q{r}'].number_format = '#,##0'
    if d['sup'] == 'Elde / Robotistan':
        ws[f'M{r}'].fill = INP
rl = r0 + len(rows) - 1
tr = rl + 1
ws[f'A{tr}'] = 'TOPLAM'; ws[f'A{tr}'].font = font(bold=True)
ws[f'H{tr}'] = f'=SUM(H{r0}:H{rl})'; ws[f'P{tr}'] = f'=SUM(P{r0}:P{rl})'
for c in (f'H{tr}', f'P{tr}'):
    ws[c].font = font(bold=True); ws[c].border = border
ws[f'P{tr}'].number_format = '#,##0.00 "TL"'
ws[f'A{tr+1}'] = ('Fiyatlar 2026-11-28 itibarıyla: LCSC = JLCPCB parça kataloğundaki 1 adet kademe fiyatı (USD, LCSC fiyatı benzer; '
                  'MOQ/kademe yuvarlaması hariç). Direnc.net = site fiyatı, KDV dahil. Kargo ve gümrük "Tedarikçi Özeti" sayfasında.')
ws[f'A{tr+1}'].font = font(italic=True, color='555555', size=9)

dv = DataValidation(type='list', formula1='"Sipariş edilecek,Sipariş edildi,Geldi,Lehimlendi,Elde,—"', allow_blank=True)
ws.add_data_validation(dv); dv.add(f'R{r0}:R{rl}')
W = [5, 30, 28, 30, 8, 9, 7, 9, 16, 11, 30, 22, 11, 8, 12, 12, 11, 16, 38]
for i, w in enumerate(W, 1):
    ws.column_dimensions[get_column_letter(i)].width = w
ws.freeze_panes = f'C{r0}'
ws.auto_filter.ref = f'A{HR}:S{rl}'

# ---------------- Tedarikci Ozeti ----------------
s2 = wb.create_sheet('Tedarikçi Özeti')
s2['A1'] = 'Tedarikçi Özeti'; s2['A1'].font = font(size=14, bold=True)
hh = ['Tedarikçi', 'Kalem sayısı', 'Parça tutarı (TL)', 'Kargo / gümrük (TL)', 'Genel toplam (TL)', 'Not']
for i, h in enumerate(hh, 1):
    c = s2.cell(3, i, h); c.font = font(bold=True, color='FFFFFF'); c.fill = HDR; c.border = border
    c.alignment = Alignment(horizontal='center', wrap_text=True)
sups = [('LCSC', None, 'Kargo + gümrük tahmini değil; sipariş ekranındaki tutarı gir'),
        ('Direnc.net', 144, 'Sepetteki kargo ücreti (1500 TL üzeri ücretsiz)'),
        ('Elde / Robotistan', 0, 'ESP32 DevKit')]
LP = "'Parça Listesi'"
for k, (s, ship, note) in enumerate(sups):
    r = 4 + k
    s2[f'A{r}'] = s
    s2[f'B{r}'] = f'=COUNTIF({LP}!$I${r0}:$I${rl},A{r})'
    s2[f'C{r}'] = f'=SUMIF({LP}!$I${r0}:$I${rl},A{r},{LP}!$P${r0}:$P${rl})'
    s2[f'D{r}'] = ship
    s2[f'E{r}'] = f'=C{r}+N(D{r})'
    s2[f'F{r}'] = note
    s2[f'D{r}'].fill = INP; s2[f'D{r}'].font = font(color=BLUE)
    for col in 'ABCDEF':
        s2[f'{col}{r}'].border = border
        if col != 'D': s2[f'{col}{r}'].font = font()
    for col in 'CDE':
        s2[f'{col}{r}'].number_format = '#,##0.00'
s2['A7'] = 'TOPLAM'; s2['A7'].font = font(bold=True)
for col in 'BCDE':
    s2[f'{col}7'] = f'=SUM({col}4:{col}6)'; s2[f'{col}7'].font = font(bold=True); s2[f'{col}7'].border = border
    if col != 'B': s2[f'{col}7'].number_format = '#,##0.00 "TL"'
s2['A9'] = 'PCB (Robotistan PCB servisi, 5 adet, siyah, 2 oz, dizgisiz)'; s2['D9'] = 110.12; s2['E9'] = '=D9*\'Parça Listesi\'!$C$4'
s2['D9'].fill = INP; s2['D9'].font = font(color=BLUE); s2['D9'].number_format = '"$"#,##0.00'; s2['E9'].number_format = '#,##0.00 "TL"'
s2['F9'] = 'USD, gümrük dahil standart kargo (~4 hafta) – site teklifinden'
s2['A10'] = 'Proje genel toplamı (parçalar + PCB)'; s2['A10'].font = font(bold=True)
s2['E10'] = '=E7+E9'; s2['E10'].font = font(bold=True); s2['E10'].number_format = '#,##0.00 "TL"'
for c in ('A9', 'F9'): s2[c].font = font()
for i, w in enumerate([44, 12, 18, 18, 18, 58], 1):
    s2.column_dimensions[get_column_letter(i)].width = w

# ---------------- Notlar ----------------
s3 = wb.create_sheet('Notlar')
notes = [
    ('Nasıl kullanılır', True),
    ('• Sarı hücreler düzenlenebilir: kit sayısı (C3), USD/TRY kuru (C4), DevKit fiyatı, kargo tutarları.', False),
    ('• Mavi yazılı sayılar elle girilmiş değerlerdir (adet, yedek, birim fiyat). Siyah hücreler formüldür, değiştirme.', False),
    ('• "Durum" sütununda açılır listeden parçanın durumunu seç: Sipariş edilecek → Sipariş edildi → Geldi → Lehimlendi.', False),
    ('• Filtre okları ile tedarikçiye veya duruma göre süzebilirsin.', False),
    ('', False),
    ('Varsayımlar ve kaynaklar', True),
    ('• LCSC fiyatları: JLCPCB parça kataloğu (1 adet kademe), 2026-11-28. LCSC minimum adet/kademe yuvarlaması toplamı biraz artırır.', False),
    ('• Direnc.net fiyatları: direnc.net ürün sayfaları, KDV dahil, 2026-11-28. Sepet: 261,04 TL (117,16 + 144 kargo).', False),
    ('• USD/TRY kuru (C4) bir varsayımdır, güncel kurla değiştir.', False),
    ('• Yedekler: DRV8701 +1 (QFN lehimleme riski), IPD053N06N +2.', False),
    ('• TPS54360BDDAR LCSC\'den; Özdisan\'da TPS54360DDAR (B\'siz, pin uyumlu) 158,31 TL ile stokta.', False),
    ('• DNP satırı: yerleştirilmeyen isteğe bağlı dirençler, sipariş adedi 0.', False),
    ('• Montaj sütunu: THT parçalar elle lehimlenir (J1 XT60, SW1, RV1 dahil).', False),
    ('', False),
    ('Dosyalar', True),
    ('• LCSC sipariş CSV: KİCAD\\robot_kontrol_karti\\uretim\\lcsc_siparis.csv (lcsc.com BOM Tool)', False),
    ('• JLC dizgi: uretim\\robot_kontrol_karti_BOM_JLC.csv + _CPL_JLC.csv · Gerber: uretim\\robot_kontrol_karti_gerber.zip', False),
]
for i, (t, b) in enumerate(notes, 1):
    s3.cell(i, 1, t).font = font(bold=b, size=12 if b else 10)
s3.column_dimensions['A'].width = 130

wb.save(OUT)
print('kaydedildi', OUT, len(rows), 'satir, tablo', r0, '-', rl)
