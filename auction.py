"""Raid Botu - yasko tarafından yapıldı.

Auction House görevi: uygulamada seçilen eşyaları satışa koyar, satılmazsa yeniden koyar. Bot sınıfı miras alır.

Oyunun kuralı: aynı anda 1 ilan. Her ilanın ücreti satılmasa da yanıyor. İlan bitince yenisi için 15 dakika bekleniyor.
"""
import hashlib
import json
import re
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from oyun import Takildi, sade, sayilar

ESYA_KLASORU = Path(__file__).with_name("auction")
ESYA_DOSYASI = ESYA_KLASORU / "esyalar.json"
SUTUN = [256 + 132.3 * i for i in range(6)]  # satılabilirler listesi, kart ortaları
LISTE = (285, 983)  # listenin üst ve alt kenarı
# süre: dakika, düğmesinin yeri, oyunda yazan
SURELER = {"15 dakika": (15, 1243, "15M"), "30 dakika": (30, 1329, "30M"),
           "1 saat": (60, 1415, "1H"), "2 saat": (120, 1501, "2H")}


ISRAR = 180  # auction doluysa bir seferde kaç saniye üst üste denesin


class Auction:
    # --- satış döngüsü ---
    def satilacak(self):
        """Sırada satışa konacak kayıt: en az denenmiş olan. Hepsi bittiyse None."""
        sayac, sinir = self.durum.get("auction_sayac", {}), self.ayar["auction.deneme"]
        kalan = []
        for kayit in self.ayar["auction.liste"]:
            satilan, donen = sayac.get(kayit["id"], [0, 0])
            if self.durum.get("auction_yok", {}).get(kayit["id"], 0) < 3 and satilan < kayit["kez"] and not (sinir and donen >= sinir):
                kalan.append((satilan + donen, kayit))
        return min(kalan, key=lambda k: k[0])[1] if kalan else None

    def auction_vakti(self):
        return time.time() >= self.durum.get("auction", 0) and (
            self.durum.get("auction_aktif") or self.satilacak()) is not None

    def auction(self):
        """Tek ilan hakkını dolu tutar: süren ilanı bekler, biteni sayar, sıradakini koyar."""
        o = self.oyun
        self.auction_ac("MY AUCTIONS", "YOUR BIDS")
        ilan = o.yazi((180, 275, 870, 385)).upper()
        if "ENDS IN" in ilan:
            self.isaretle("auction", time.time() + sure_oku(ilan.split("ENDS IN")[-1]) + 20)
        elif "NEXT" not in ilan and "FREE" not in ilan:
            raise Takildi(f"ilan durumu okunamadı ({ilan})")
        elif self.durum.get("auction_aktif"):
            self.ilan_bitti()
            if "NEXT" in ilan:
                self.isaretle("auction", time.time() + sure_oku(ilan.split(" IN ")[-1]) + 5)
        elif "NEXT" in ilan:  # oyun biten ilandan sonra 15 dakika bekletiyor
            self.isaretle("auction", time.time() + sure_oku(ilan.split(" IN ")[-1]) + 5)
        else:
            self.sirayi_koy(self.satilacak())
        o.menuleri_kapat()

    def ilan_bitti(self):
        """Sonucu YOUR RECENT RESULTS'ın en üst satırından okur, postadaki gemi veya eşyayı alır."""
        o, kimlik = self.oyun, self.durum["auction_aktif"]
        sonuc = o.yazi((930, 728, 1665, 758)).upper()
        satildi = "SOLD" in sonuc
        if not satildi and "BACK" not in sonuc:
            raise Takildi(f"ilan sonucu okunamadı ({sonuc})")
        sayac = self.durum.get("auction_sayac", {})
        satilan, donen = sayac.get(kimlik, [0, 0])
        sayac[kimlik] = [satilan + satildi, donen + (not satildi)]
        self.isaretle("auction_sayac", sayac)
        self.isaretle("auction_aktif", None)
        ad = next((k["ad"] for k in self.ayar["auction.liste"] if k["id"] == kimlik), "eşya")
        gem = sayilar(sonuc.split("+")[-1]) if "+" in sonuc else []
        self.yaz(f"Auction: {ad} satıldı" + (f", {gem[-1]:,} gem." if gem else ".") if satildi
                 else f"Auction: {ad} satılmadı, geri geldi.")
        o.bas("MAIL", "YOUR MAIL", (800, 165, 980, 220))
        if o.ara("CLAIM ALL", (1400, 230, 1640, 290))[0]:
            o.bas("CLAIM ALL", bolge=(1400, 230, 1640, 290))

    def sirayi_koy(self, kayit):
        sonuc = self.satisa_koy(kayit)
        ad = kayit["ad"] + (f" x{kayit['adet']}" if kayit["adet"] > 1 else "")
        if sonuc == "kondu":
            self.isaretle("auction_aktif", kayit["id"])
            self.isaretle("auction", time.time() + SURELER[kayit["sure"]][0] * 60 + 20)
            self.yaz(f"Auction: {ad} satışta, {kayit['fiyat']:,} gemden başlıyor.")
        elif sonuc == "dolu":
            self.isaretle("auction", time.time() + 120)
            self.yaz(f"Auction dolu, {ad} için 2 dakika sonra yine deneyeceğim.")
        else:
            yok = self.durum.get("auction_yok", {})
            yok[kayit["id"]] = yok.get(kayit["id"], 0) + 1
            self.isaretle("auction_yok", yok)
            self.isaretle("auction", time.time() + 120)
            self.oyun.resim_sakla()
            self.yaz(f"Auction: {ad} satılabilirler listesinde yok ({yok[kayit['id']]}/3).")

    def auction_ac(self, sekme, beklenen):
        o = self.oyun
        if not o.bul(o.oku(), "AUCTION HOUSE", (600, 40, 1250, 110)):
            self.infinitee_don()
            o.bas("MORE", "SETTINGS", (0, 150, 170, 960))
            o.bas("AUCTION HOUSE", "YOUR GEMS")
        o.bas(sekme, beklenen, (180, 165, 1190, 220))
        o.bekle(1)

    def kartlar(self):
        """Ekranda tam görünen kartlar: [(x, y, resim)]."""
        kare = self.oyun.kare().convert("RGB")
        a = np.asarray(kare, dtype=int)
        zemin = np.abs(a - (44, 33, 88)).sum(2) < 40
        dolu = np.r_[0, zemin[LISTE[0]:LISTE[1], 206:306].mean(1) < 0.5, 0].astype(int)
        sonuc = []
        for ust, alt in zip(np.where(np.diff(dolu) == 1)[0], np.where(np.diff(dolu) == -1)[0]):
            if not 105 <= alt - ust <= 130:
                continue
            y = LISTE[0] + (ust + alt) // 2
            for x in SUTUN:
                kutu = round(x) - 54, y - 54, round(x) + 54, y + 54
                if zemin[kutu[1]:kutu[3], kutu[0]:kutu[2]].mean() < 0.5:
                    sonuc.append((round(x), y, kare.crop(kutu)))
        return sonuc

    def esya_bilgisi(self):
        """Seçili eşyanın sağda yazan adı ve özellikleri."""
        satirlar = self.oyun.satirlar(self.oyun.oku(self.oyun.kare().crop((1170, 205, 1655, 385)), 2))
        satirlar = [s.metin for s in sorted(satirlar, key=lambda s: (s.y // 15, s.x))]
        ad = satirlar[0].title().replace("Thin ", "Twin ") if satirlar else ""  # okuyucu W'yi H sanıyor
        return ad, " ".join(satirlar[1:])

    def auction_tara(self):
        """Satılabilen her eşyanın fotoğrafını ve adını uygulama için kaydeder."""
        o = self.oyun
        self.auction_ac("SELL", "WHAT YOU CAN PUT UP")
        ESYA_KLASORU.mkdir(exist_ok=True)
        esyalar, gorulen = [], []
        o.tekerlek(560, 800, 30)
        while True:
            yeni = False
            for x, y, resim in self.kartlar():
                # Kaydırınca aynı kartlar tekrar görünüyor; özdeş petler de tek fotoğrafta toplanıyor.
                if any(fark(resim, r) < 1.5 for r in gorulen):
                    continue
                yeni = True
                gorulen.append(resim)
                o.tikla_piksel(x, y)
                ad, bilgi = self.esya_bilgisi()
                if not ad or any(e["ad"] == ad and e["bilgi"] == bilgi for e in esyalar):
                    continue
                dosya = hashlib.md5((ad + bilgi).encode()).hexdigest()[:12] + ".png"
                resim.save(ESYA_KLASORU / dosya)
                esyalar.append({"resim": dosya, "ad": ad, "bilgi": bilgi, "cok": bilgi.startswith("GOES INTO")})
            if not yeni:
                break
            o.tekerlek(560, 800, -2)
        ESYA_DOSYASI.write_text(json.dumps(esyalar, ensure_ascii=False, indent=2), encoding="utf-8")
        self.yaz(f"Satılabilen {len(esyalar)} çeşit eşya buldum.")
        o.menuleri_kapat()


    def esya_sec(self, kayit):
        """Kayıtlı eşyayı listede fotoğrafından bulur, adı ve özellikleri de tutuyorsa seçili bırakır."""
        o = self.oyun
        sablon = Image.open(ESYA_KLASORU / kayit["resim"]).convert("RGB")
        ust = 34 if kayit["cok"] else 6  # adetlilerin üstünde sayı yazıyor (x68), sattıkça değişir
        o.tekerlek(560, 800, 30)
        onceki = None
        while True:
            kartlar = self.kartlar()
            for x, y, resim in sorted(kartlar, key=lambda k: fark(k[2], sablon, ust)):
                # Aynı eşya kaydırmayla 45'e kadar, alakasız eşya 63'ten fazla farklı çıkıyor. Yalnızca derecesi
                # farklı petler burada ayrılmıyor; kesin kararı sağda yazan metin veriyor.
                if fark(resim, sablon, ust) < 55:
                    o.tikla_piksel(x, y)
                    ad, bilgi = self.esya_bilgisi()
                    if ad == kayit["ad"] and bilgi == kayit["bilgi"]:
                        return True
            if onceki and len(onceki) == len(kartlar) and all(
                    fark(a[2], b[2]) < 1.5 for a, b in zip(onceki, kartlar)):
                return False
            onceki = kartlar
            o.tekerlek(560, 800, -2)

    def satisa_koy(self, kayit):
        """Eşyayı seçip adet, fiyat ve süreyi girer, yer açılana kadar koymayı dener.

        "kondu", "dolu" (auction dolu, sonra dene) veya "yok" (eşya listede yok). Ekranda yazanlar tutmuyorsa koymaz.
        """
        o, adet, fiyat = self.oyun, kayit["adet"], kayit["fiyat"]
        self.auction_ac("SELL", "WHAT YOU CAN PUT UP")
        if not self.esya_sec(kayit):
            return "yok"
        o.tikla_piksel(1200, 510)
        o.klavye(str(fiyat))
        o.tikla_piksel(SURELER[kayit["sure"]][1], 647)
        for _ in range(adet - 1):
            o.tikla_piksel(1444, 403)
        if kayit["cok"]:
            oyunda = sayilar(o.yazi((1160, 390, 1400, 425)).split(":")[-1])
            if not oyunda or oyunda[0] != adet:
                raise Takildi(f"adet {adet} yapılamadı ({oyunda})")
        dugme = o.yazi((1170, 860, 1640, 920))
        yazan = sayilar(dugme.upper().split("FOR")[0].replace("START AT", ""))
        if yazan != [fiyat] or not sade(dugme).endswith(sade(SURELER[kayit["sure"]][2])):
            raise Takildi(f"fiyat {fiyat} yapılamadı ({dugme})")
        bitis = time.time() + ISRAR
        o.git(1338, 891)
        while time.time() < bitis:  # dolu deyince ücret kesilmiyor, aynı ekranda tekrar basılabiliyor
            o.kullaniciyi_bekle()
            if o.son_fare is None:
                o.git(1338, 891)
            dugme = o.yazi((1170, 860, 1640, 920)).upper()
            if "TAP AG" in dugme or sayilar(dugme.split("FOR")[0].replace("START AT", "")) == [fiyat]:
                o.tik()
                o.bekle(0.5)
            elif "PICK" in dugme:
                return "kondu"
            else:
                o.bekle(0.5)
        return "dolu"


def sure_oku(metin):
    """'14M 57S' veya '0:30' > saniye. Saniye okunmazsa dakikada bir eksik kalır, sonra tekrar bakılır."""
    iki_nokta = re.search(r"(\S+) ?: ?(\S+)", metin)
    if iki_nokta:
        return (sayilar(iki_nokta[1]) or [0])[0] * 60 + (sayilar(iki_nokta[2]) or [0])[0]
    saat, dakika = re.search(r"(\S+?)H", metin), re.search(r"(\S+?)M", metin)
    saat, dakika = ((sayilar(m[1]) or [0])[0] if m else 0 for m in (saat, dakika))
    return min(saat * 3600 + dakika * 60 + 60, 2 * 3600)


def fark(resim, sablon, ust=6):
    """İki kart resminin farkı (0 = aynı). Kaydırma yüzünden birkaç piksel kaymış olabilir. ust: bakılmayan üst satırlar."""
    a = np.asarray(resim, dtype=np.float32)[ust - 6:]
    b = np.asarray(sablon, dtype=np.float32)[ust:-6, 6:-6]
    return cv2.minMaxLoc(cv2.matchTemplate(a, b, cv2.TM_SQDIFF))[0] ** 0.5 / b.size ** 0.5
