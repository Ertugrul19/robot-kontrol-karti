# Robot Kontrol Kartı

ESP32 DevKit tabanlı, iki kanallı fırçalı DC motor sürücü kartı. Her kanalda bir DRV8701E kapı sürücüsü
ve ayrık MOSFET'lerden kurulu bir H-köprü var. ≤6S pil, kanal başına 20 A tepe akım.

![3D üst](uretim/3d/iso.png)

## Özellikler
- **Motor sürücü:** 2× DRV8701ERGER (PH/EN) + kanal başına 4× IPD053N06N (60 V, 5.3 mΩ, DPAK)
- **Akım ölçümü:** 3 mΩ şönt + DRV8701 SO çıkışı → ESP32 ADC1. ITRIP ≈ 21.7 A
- **Giriş:** XT60, ≤6S. Ters polarite koruması ve açma/kapama için low-side 2× MOSFET, SMCJ28A TVS, 2× 470 µF
- **Güç:** TPS54360B buck → 5 V (DevKit VIN, B5819W diyot üzerinden), AP2112K → 3.3 V sensör hattı
- **Arayüz:** 6 port (S1–S6), 2× I²C, UART2, 2× WS2812B (74AHCT1G125 seviye çevirici), buzzer, buton, pot, PWR LED
- **Kart:** 130 × 80 mm, 2 katman, 2 oz bakır önerilir, 4× M3

## ESP32 pinleri
| İşlev | GPIO |
|---|---|
| Kanal A EN / PH | 18 / 19 |
| Kanal B EN / PH | 23 / 5 |
| nSLEEP (pull-down) | 13 |
| nFAULT | 39 |
| ISENSE A / B | 34 / 35 |
| VBAT ölçümü | 36 |
| Pot / Buton | 33 / 15 |
| WS2812 / Buzzer | 4 / 2 |
| I²C SDA / SCL | 21 / 22 |
| UART2 RX / TX | 16 / 17 |
| Portlar S1…S6 | 32, 25, 26, 27, 14, 12 (S6 yalnızca çıkış/servo) |

## Klasörler
| Klasör / dosya | İçerik |
|---|---|
| `robot_kontrol_karti.kicad_*` | KiCad 10 projesi (şematik, PCB, sembol ve ayak izi kütüphaneleri) |
| `robot_kontrol_karti_sematik.pdf` | Şematik PDF |
| `_generator/` | Şematiği ve PCB'yi üreten Python script'leri (`circuit.py` = parça ve net listesi) |
| `_generator/pcb/` | Yerleşim, Freerouting akışı, `sense_route.py` (hedefli A* router), `silk.py` (etiket yerleşimi) |
| `uretim/` | Gerber ZIP, JLC BOM/CPL, LCSC sipariş listesi, elle lehim listesi, 3D görüntüler |
| `uretim/tr_tedarik/` | Türkiye tedarik notları ve tarama script'leri |

## Durum
- Şematik ERC temiz. PCB DRC: 0 açık bağlantı, 0 aralık ihlali, şematik ile tam uyumlu.
- Motor klemensleri (J2/J3) 180° çevrildi, kablo girişi kart kenarına bakıyor. Pin 1/2 ağları takas edildi;
  motor yönü yazılımdan çevrilebilir.
- Henüz üretilmedi / test edilmedi.

## Üretim
- **PCB:** `uretim/robot_kontrol_karti_gerber.zip` (2 katman, 1.6 mm, 2 oz önerilir).
- **Dizgi (JLC):** `uretim/robot_kontrol_karti_BOM_JLC.csv` + `_CPL_JLC.csv`. Dönüş açılarını sipariş önizlemesinde kontrol et.
- **Elle montaj:** `uretim/lcsc_siparis.csv` (LCSC BOM aracı) + `uretim/tr_tedarik/SIPARIS_OZETI.md`.
