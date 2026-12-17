"""Raid Botu - yasko tarafından yapıldı.

Menü görevleri: yemek, ödüller, eşya, kahraman, harcama. Bot sınıfı bunları miras alır.

Hepsi Infinite'teyken çalışır; raid sürerken menü açılmaz (kayıp penceresindeki Robux butonu menünün üstüne geliyor).
"""
import json
import re
import time
from difflib import SequenceMatcher
from pathlib import Path

import cv2
import numpy as np

import takim

from oyun import Takildi, sade, sayilar


def sure_oku(metin):
    """'EATING: TAIYAKI 4:59:30' > saniye. Süre yoksa None."""
    metin = metin.upper().replace("O", "0").replace("S", "8")
    m = re.search(r"(?:(\d) ?[:.] ?)?(\d{1,2}) ?[:.] ?(\d\d)(?!\d)", metin)
    return int(m[1] or 0) * 3600 + int(m[2]) * 60 + int(m[3]) if m else None


SOL_MENU = (0, 150, 170, 960)
SLOT = (304, 540, 776, 1012)  # takım ekranında arka sol, arka sağ, ön sağ, ön sol
ELEMENTAL = {"puck": ("PUCK", "Nature"), "ifrit": ("IFRIT", "Water"), "adam": ("ADAM", "Dark"),
             "guanyin": ("GUANYIN", "Fire"), "statue": ("STATUE OF GOD", "Light")}
KADRO_DOSYASI = Path(__file__).with_name("kadro.json")


def benzer(a, b):
    return SequenceMatcher(None, sade(a), sade(b)).ratio() > 0.8


class Gorevler:
    # --- yemek ---
    def mutfak_ac(self):
        o = self.oyun
        self.infinitee_don()
        o.bas("HEROES", "TEAM POWER", (0, 150, 170, 960))
        o.bas("UPGRADE", "KITCHEN", (850, 100, 1030, 170))
        o.bas("KITCHEN", "FOOD BAG")
        o.bas("FOOD BAG", "IN BAG", (800, 170, 1030, 215))

    def yenen(self):
        """(yenen yemeğin yazısı, kalan saniye); yemek yoksa ("", 0)."""
        o = self.oyun
        for _ in range(5):
            k = o.oku()
            yazi = " ".join(s.metin for s in o.satirlar(k) if s.orta[0] > 1150 and 170 < s.orta[1] < 212)
            if "FOOD" in yazi:
                return "", 0
            if sure_oku(yazi) is not None:
                return yazi, sure_oku(yazi)
            o.bekle(0.7)
        raise Takildi("yemeğin kalan süresi okunamadı")

    def yemek_dugmesi(self, ad):
        """Food Bag'de yemeğin düğmesinin yeri: iki sütun, adın sağında."""
        yer, _ = self.oyun.ara(ad, (200, 230, 1600, 880))
        if not yer:
            raise Takildi(f"{ad} Food Bag'de bulunamadı")
        return (811 if yer.x < 850 else 1466), yer.orta[1] + 31

    def pisir(self, ad, adet):
        o = self.oyun
        o.bas("RECIPES", "INGREDIENTS", (280, 170, 480, 215))
        for _ in range(3):
            yer, _ = o.ara(ad, (230, 230, 970, 960))
            if yer:
                o.tikla_piksel(*yer.orta)
                if o.ara(ad, (1150, 240, 1600, 330))[0]:
                    break
            o.tekerlek(600, 600, -5)
        else:
            raise Takildi(f"{ad} tarifi bulunamadı")
        for _ in range(adet):
            o.tikla_yazi("COOK", (1150, 820, 1450, 910))
            o.bekle(2)
        o.bas("FOOD BAG", "IN BAG", (800, 170, 1030, 215))

    def yemek(self, ad=None):
        """Farm yemeğini 4 saatin üstüne doldurur. ad verilirse (World Boss) ondan bir tane yer."""
        o, boss = self.oyun, ad is not None
        ad = ad or self.ayar["yemek.farm"]
        self.mutfak_ac()
        yazi, kalan = self.yenen()
        ayni = sade(ad) in sade(yazi)
        if kalan and not ayni and not boss:
            self.yaz("Başka yemek aktif, bitince yenisini yiyeceğim.")  # değiştirirsek kalan süre yanar
            self.isaretle("yemek", time.time() + kalan)
            o.menuleri_kapat()
            return
        pisti = False
        for _ in range(8):
            if ayni and (boss or kalan > 4 * 3600):
                break
            yer = self.yemek_dugmesi(ad)
            if not o.yesil(*yer):
                if pisti or not self.ayar["yemek.pisir"]:
                    self.yaz(f"{ad} kalmadı" + (", malzeme yetmiyor." if pisti else "."))
                    break
                self.pisir(ad, 5)
                pisti = True
                continue
            o.tikla_piksel(*yer)
            if o.var(o.oku(), "REPLACE IT"):
                o.bas("REPLACE IT")
            yazi, kalan = self.yenen()
            ayni = sade(ad) in sade(yazi)
        if ayni:
            self.yaz(f"{ad} yedim, {kalan // 3600} saat {kalan % 3600 // 60} dk var.")
        sinir = self.ayar["yemek.dakika"] * 60
        self.isaretle("yemek", time.time() + (kalan - sinir if ayni and kalan > sinir + 300 else 3600))
        o.menuleri_kapat()

    # --- oyunun kendi ayarları ---
    def oyun_ayarlari(self):
        """Düello ve takas isteklerini oyunun ayarından kapatır; böylece savaşın ortasında pencere açılmaz."""
        o = self.oyun
        self.infinitee_don()
        o.bas("MORE", "SETTINGS", SOL_MENU)
        o.bas("SETTINGS", "AUDIO")
        for _ in range(4):
            o.tekerlek(920, 650, -8)
            if o.ara("TRADE REQUESTS", (500, 280, 1250, 900))[0]:
                break
        else:
            raise Takildi("düello ve takas ayarı bulunamadı")
        for ad in ("DUEL REQUESTS", "TRADE REQUESTS"):
            yer, _ = o.ara(ad, (500, 280, 1250, 900))
            if yer and o.yesil(1331, yer.orta[1] + 17):
                o.tikla_piksel(1331, yer.orta[1] + 17)
                self.yaz(f"{'Düello' if ad[0] == 'D' else 'Takas'} isteklerini oyunun ayarından kapattım.")
        o.menuleri_kapat()

    # --- ödüller ---
    def gunluk(self):
        """Ödülleri toplar. Görevler gün içinde dolduğu için 2 saatte bir ve gün dönünce tekrar bakar."""
        self.isaretle("gunluk", min(time.time() + 7200, (time.time() // 86400 + 1) * 86400 + 120))
        self.infinitee_don()
        for ad, is_ in (("giris", self.giris_odulu), ("gorev", lambda: self.hepsini_al("QUESTS")),
                        ("basarim", lambda: self.hepsini_al("ACHIEVEMENTS")), ("checkin", self.guild_checkin),
                        ("guild_gorev", self.guild_gorevleri), ("ucretsiz", self.ucretsiz_summon),
                        ("canta", self.cantalari_ac), ("kodlar", self.kodlari_gir)):
            if self.ayar[f"odul.{ad}"]:
                self.dene(is_)
        if self.ayar["guild_boss.acik"]:
            self.dene(self.guild_boss)

    def dene(self, is_):
        """Bir ödül takılırsa diğerleri yine de toplansın."""
        try:
            is_()
        except Takildi as e:
            self.yaz(f"Atladım: {e}.")
            self.oyun.resim_sakla()
        self.temizle()

    def oduller_ac(self, sekme):
        o = self.oyun
        o.bas("MORE", "SETTINGS", SOL_MENU)
        o.bas("REWARDS", ["DAILY", "ACHIEVEMENTS"], (300, 380, 560, 450))
        o.bas(sekme, bolge=(300, 160, 1560, 205))

    def giris_odulu(self):
        o = self.oyun
        self.oduller_ac("DAILY")
        for x, y in o.yesil_dugmeler((400, 560, 1450, 950)):
            o.tikla_piksel(x, y)
            self.yaz("Giriş ödülünü aldım.")

    def hepsini_al(self, sekme):
        o = self.oyun
        self.oduller_ac(sekme)
        yer, _ = o.ara("CLAIM ALL", (1100, 850, 1600, 1000))
        if yer and o.yesil(*yer.orta):
            o.tikla_piksel(*yer.orta)
            self.yaz("Günlük görev ödüllerini aldım." if sekme == "QUESTS" else "Başarım ödüllerini aldım.")

    def guild_ac(self, sekme, beklenen):
        o = self.oyun
        if not o.var(o.oku(), "C-RANK") and not o.bul(o.oku(), "OVERVIEW"):
            o.bas("GUILD", "OVERVIEW", SOL_MENU)
        for _ in range(4):  # SHOP yazısı para listesinde; buradaki sekme guild jetonuyla çalışıyor
            yer, _ = o.ara(sekme, (110, 265, 290, 830))
            if yer:
                o.tikla_piksel(*yer.orta, izin="SHOP")
                if o.gelene_kadar(beklenen, 2.5):
                    return
        raise Takildi(f"guild {sekme} açılamadı")

    def guild_checkin(self):
        o = self.oyun
        self.guild_ac("OVERVIEW", "DAILY CHECK-IN")
        if o.ara("CHECKED IN", (350, 560, 1010, 630))[0]:
            return
        o.bas("CHECK IN", "CHECKED IN", (350, 560, 1010, 630))
        self.yaz("Guild check-in yaptım.")

    def guild_gorevleri(self):
        o = self.oyun
        self.guild_ac("QUESTS", "MILESTONES")
        alinan = 0
        for x, bolge in ((600, (320, 440, 980, 980)), (1350, (1000, 440, 1740, 980))):
            for _ in range(20):  # her almadan sonra liste başa sarıyor
                o.tekerlek(x, 700, 15)
                for _ in range(8):
                    dugmeler = o.yesil_dugmeler(bolge, en=(90, 260))
                    if dugmeler:
                        break
                    o.tekerlek(x, 700, -3)
                if not dugmeler:
                    break
                o.tikla_piksel(*dugmeler[0])
                alinan += 1
        if alinan:
            self.yaz(f"{alinan} guild ödülü aldım.")

    def ucretsiz_summon(self):
        o = self.oyun
        self.summon_ac("STANDARD")
        if not o.ara("FREE X10", (1200, 460, 1520, 520))[0]:
            return
        kalan = self.garantiye_kalan()
        if self.ayar["odul.ucretsiz_pity"] and kalan < 500:
            self.yaz(f"Garantiye {kalan} kaldı, ücretsiz x10'u çekmedim.")
            return
        o.bas("FREE X10", bolge=(1200, 460, 1520, 520))
        self.summon_sonucu()
        self.yaz("Ücretsiz x10'u çektim.")

    def cantalari_ac(self):
        o = self.oyun
        o.bas("BAG", "INVENTORY", SOL_MENU)
        o.bas("EGGS BAGS", "LOOT BAG", (290, 130, 570, 175))
        for ad in ("WORLD BOSS", "GUILD LOOT"):
            for _ in range(30):
                yer, _ = o.ara(ad, (100, 280, 1000, 900))
                if not yer:
                    break
                o.tikla_piksel(yer.orta[0], yer.orta[1] - 60)
                if not o.tikla_yazi("OPEN 1", (1040, 800, 1400, 880)):
                    break
                self.yaz("Çanta açtım.")
                o.bekle(1.5)

    def kodlari_gir(self):
        o = self.oyun
        denenen = self.durum.get("kodlar", [])
        for kod in (k.strip() for k in self.ayar["odul.kodlar"].split(",")):
            if not kod or kod in denenen:
                continue
            self.oduller_ac("CODES")
            o.bas("ENTER CODE", bolge=(600, 480, 1250, 560))
            o.klavye(kod)
            o.bas("REDEEM", bolge=(750, 680, 1150, 760))
            o.bekle(0.5)
            sonuc = o.yazi((400, 780, 1450, 1050), 1)
            self.yaz(f"{kod} kodunu denedim: {sonuc or 'cevap okunamadı'}")
            denenen = denenen + [kod]
            self.isaretle("kodlar", denenen)
            o.menuleri_kapat()

    def guild_boss(self):
        o = self.oyun
        self.guild_ac("BOSS", "DAMAGE TODAY")
        yer, _ = o.ara("CLAIM THE BOSS LOOT", (550, 500, 1180, 620))
        if yer:
            o.tikla_piksel(*yer.orta)
            self.yaz("Guild boss ganimetini aldım.")
        if not o.sari(450, 721):  # hak bitince düğme gri
            return
        o.menuleri_kapat()
        self.takim_sec(self.ayar["guild_boss.takim"])
        for _ in range(3):
            self.guild_ac("BOSS", "DAMAGE TODAY")
            if not o.sari(450, 721):
                return
            o.tikla_piksel(586, 721)
            self.yaz("Guild boss'a girdim.")
            o.bekle(5)
            for _ in range(60):  # dövüş 60 saniye; sonuç ekranı henüz görülmedi
                k = o.oku()
                if o.bul(k, "PAUSE") or o.var(k, "DAMAGE TODAY"):
                    break
                if not o.tikla_yazi("BACK") and o.bul(k, "INFINITE"):
                    o.tikla_yazi("INFINITE")
                o.bekle(1.5)

    # --- summon ekranı ---
    def summon_ac(self, banner):
        o = self.oyun
        o.bas("SUMMON", "ALL FIGHTERS", (1600, 900, 1841, 1057))
        o.bas("STANDARD" if banner == "STANDARD" else "LIMITED", "FEATURED MYTHIC" if banner == "STANDARD" else "LIMITED SECRET BANNER", (310, 160, 1070, 195))

    def garantiye_kalan(self):
        s = sayilar(self.oyun.yazi((1260, 335, 1530, 375)))
        if len(s) != 2 or s[1] != 5000 or s[0] > 5000:
            raise Takildi("Mythic garantisi okunamadı")
        return s[1] - s[0]

    def summon_sonucu(self):
        """Çekiliş sonucu ekranını geçer."""
        o = self.oyun
        for _ in range(20):
            if o.gelene_kadar("ALL FIGHTERS", 1.5):
                return
            o.tikla_piksel(920, 1000)
        raise Takildi("summon sonucu kapanmadı")

    # --- takım ---
    def heroes_ac(self):
        self.oyun.bas("HEROES", "TEAM POWER", SOL_MENU)

    def kadro(self):
        if not KADRO_DOSYASI.exists():  # ilk kurulum, Index henüz okunmadı
            return []
        return json.loads(KADRO_DOSYASI.read_text(encoding="utf-8"))["kahramanlar"]

    def kahraman_ara(self, ad):
        """Heroes > Team listesini tek kahramana indirir; kartı (310, 628)'de olur."""
        o = self.oyun
        o.tikla_piksel(294, 496)
        o.klavye(ad)
        o.bekle(0.8)

    def takimdakiler(self):
        o = self.oyun
        return [sade(o.yazi((SLOT[i] - 112, 408, SLOT[i] + 112, 442))) for i in range(4)]

    def takim_kur(self, no, uyeler):
        """Takımı kurar (aktif yapmaz). uyeler sol arkadan sol öne dört oyundaki ad."""
        o = self.oyun
        self.heroes_ac()
        o.tikla_nokta(367 + 49 * (int(no) - 1), 169)
        for _ in range(3):
            eksik = [i for i, (var, ad) in enumerate(zip(self.takimdakiler(), uyeler)) if not benzer(var, ad)]
            if not eksik:
                break
            for i in eksik:
                self.kahraman_ara(uyeler[i])
                o.surukle(310, 620, SLOT[i], 333)
        else:
            raise Takildi(f"{no} numaralı takım kurulamadı")
        self.kahraman_ara("")
        o.menuleri_kapat()

    def gercek_adlar(self, uyeler):
        """takim.py'nin adlarını oyunda yazan adlara çevirir; arkadan öne: destek, dps, tank."""
        yazan = {takim.asil(a): a for a in self.kadro()}
        sira = {"destek": 0, "dps": 1, "tank": 2}
        return [yazan[a] for a in sorted(uyeler, key=lambda a: sira.get(takim.KAHRAMAN.get(a, {}).get("rol"), 1))]

    def takim_gucu(self):
        return (sayilar(self.oyun.yazi((985, 185, 1120, 222))) or [0])[-1]

    def ana_takim(self):
        """Tier listesindeki en iyi takımı ana yere kurar; güç düşerse eskisine döner."""
        o = self.oyun
        self.isaretle("ana_takim", time.time() + 6 * 3600)
        self.infinitee_don()
        self.kadro_oku()
        no = self.ayar["takim.ana"]
        yeni = self.gercek_adlar(takim.takim_sec(self.kadro())[0])
        self.heroes_ac()
        o.tikla_nokta(367 + 49 * (int(no) - 1), 169)
        eski, guc = [o.yazi((x - 112, 408, x + 112, 442)) for x in SLOT], self.takim_gucu()
        o.menuleri_kapat()
        if all(any(benzer(e, y) for e in eski) for y in yeni):
            self.yaz("Ana takım zaten tier listesine göre en iyisi.")
        else:
            self.takim_kur(no, yeni)
            self.heroes_ac()
            o.tikla_nokta(367 + 49 * (int(no) - 1), 169)
            yeni_guc = self.takim_gucu()
            o.menuleri_kapat()
            if yeni_guc < guc:
                self.yaz(f"Yeni takım daha zayıf ({yeni_guc:,} < {guc:,}), eskisine dönüyorum.")
                self.takim_kur(no, [min(self.kadro(), key=lambda a: -SequenceMatcher(None, sade(a), sade(e)).ratio())
                                    for e in eski])
            else:
                self.yaz(f"Ana takımı kurdum: {', '.join(yeni)}.")
        self.takim_sec(no)

    def kadro_oku(self):
        """Heroes > Index'ten sahip olunanları okur. Yeni kahramanları ve uyanınca değişen adları yazar."""
        o = self.oyun
        self.heroes_ac()
        o.bas("INDEX", "FIGHTER INDEX", (1130, 100, 1340, 160))
        bilinen = {sade(a): a for a in [*(a.title().replace("'S", "'s") for a in takim._ASIL), *takim.KAHRAMAN, *self.kadro()]}
        o.tekerlek(900, 700, 40)
        sahip, onceki = {}, None
        for _ in range(45):
            satirlar = o.satirlar(o.oku())
            gorunen = []
            for s in satirlar:
                if sade(s.metin) not in ("OWNED", "AWAKENED", "SECRETOWNED"):
                    continue
                ust = sorted((x for x in satirlar if -60 < x.x - s.x < 90 and 60 < s.y - x.y < 190), key=lambda x: x.y)
                metin = [sade(x.metin) for x in ust]
                for aday in metin + [a + b for a, b in zip(metin, metin[1:])]:
                    if aday in bilinen:
                        gorunen.append(bilinen[aday])
                        break
            if gorunen and gorunen == onceki:
                break
            onceki = gorunen
            sahip.update({takim.asil(a): a for a in gorunen})
            o.tekerlek(900, 700, -3)
        o.menuleri_kapat()
        eski = {takim.asil(a): a for a in self.kadro()}
        if len(sahip) < len(eski) // 2:
            raise Takildi(f"Index tam okunamadı ({len(sahip)} kahraman)")
        self.kadro_yaz([*{**eski, **sahip}.values()])
        yeni = [a for k, a in sahip.items() if k not in eski]
        self.yaz(f"Kadroyu okudum, {len(sahip)} kahraman" + (f", yeni: {', '.join(yeni)}." if yeni else "."))

    def kadro_yaz(self, adlar):
        KADRO_DOSYASI.write_text(json.dumps({"okundu": time.strftime("%d.%m.%Y %H:%M"), "kahramanlar": adlar},
                                            ensure_ascii=False, indent=2), encoding="utf-8")

    # --- kopyadan +1 ---
    def bekleyen_kartlar(self):
        """(TEAM sekmesinde kırmızı nokta var mı, ekranda noktası olan APPLY +1 bekleyen kartlar)."""
        a = np.asarray(self.oyun.kare().convert("RGB"), dtype=int)
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        maske = ((r > 190) & (g < 100) & (b < 130)).astype(np.uint8)
        maske = cv2.morphologyEx(maske, cv2.MORPH_OPEN, np.ones((11, 11), np.uint8))  # kırmızı kart çerçeveleri gitsin
        kartlar = []
        for x, y in cv2.connectedComponentsWithStats(maske)[3][1:]:
            sutun = round((x - 315) / 115)
            if 0 <= sutun < 8 and abs(x - 315 - 115 * sutun) < 14 and 555 < y < 940:
                kartlar.append((263 + 115 * sutun, int(y) + 55))
        return maske[90:125, 462:512].any(), kartlar

    def arti_dugmesi(self):
        """Kahraman sayfasındaki kırmızı APPLY +1 düğmesi duruyor mu? Yazısı okunmuyor, rengine bakılır."""
        r, g, b = np.asarray(self.oyun.kare().crop((368, 242, 518, 278)).convert("RGB"), dtype=int).T
        return ((r > 130) & (g < 80) & (b < 100)).mean() > 0.4

    def artibir(self):
        """Kopyası birikmiş kahramanlara APPLY +1 basar; gem harcamaz, kopyayı kullanır."""
        o = self.oyun
        self.isaretle("artibir", time.time() + 2 * 3600)
        self.infinitee_don()
        self.heroes_ac()
        o.tekerlek(660, 800, 40)
        toplam = 0
        for _ in range(60):
            bekleyen, kartlar = self.bekleyen_kartlar()
            if not bekleyen:
                break
            if not kartlar:
                o.tekerlek(660, 800, -2)
                continue
            o.tikla_piksel(*kartlar[0])
            if not o.var(o.oku(), "STATS HELP"):
                o.bas("UPGRADE", "STATS HELP", (1400, 530, 1630, 580))
            basilan = 0
            while basilan < 10 and self.arti_dugmesi():
                o.tikla_piksel(440, 262)
                basilan += 1
            ad = o.yazi((600, 65, 1240, 115)).title()
            o.tikla_piksel(1608, 108)  # kahraman sayfasının X'i, listeye döner
            if not basilan:
                raise Takildi(f"{ad} sayfasında APPLY +1 bulunamadı")
            self.yaz(f"{ad}: {basilan} kez +1 bastım.")
            toplam += basilan
        if not toplam:
            self.yaz("+1 bekleyen kahraman yok.")
        o.menuleri_kapat()

    # --- kahraman geliştirme ---
    def kahraman(self):
        self.isaretle("kahraman", time.time() + 6 * 3600)
        self.infinitee_don()
        kim, o = self.ayar["kahraman.kim"], self.oyun
        if kim == "Sadece takım":
            self.heroes_ac()
            adlar = [o.yazi((x - 112, 408, x + 112, 442)).title() for x in SLOT]
            o.menuleri_kapat()
        elif kim == "Herkes":
            adlar = self.kadro()
        else:
            adlar = [a for a in self.kadro() if takim.KAHRAMAN.get(takim.asil(a), {}).get("nadir") == "Mythic"
                     and takim.asil(a) != a]
        for ad in adlar:
            self.dene(lambda: self.gelistir(ad))
        if self.ayar["harcama.crest"]:
            self.dene(self.crest)

    def seviye(self):
        s = sayilar(self.oyun.yazi((230, 665, 360, 698)).replace("/", " / "))
        if len(s) != 2 or s[1] not in (60, 80) or not 1 <= s[0] <= s[1]:
            raise Takildi(f"kahraman seviyesi okunamadı {s}")
        return s

    def gelistir(self, ad):
        o = self.oyun
        self.heroes_ac()
        self.kahraman_ara(ad)
        o.tikla_piksel(310, 628)
        if not o.var(o.oku(), "STATS HELP"):  # seçili karta basınca ayrıntı doğrudan açılıyor
            o.bas("UPGRADE", "STATS HELP", (1400, 530, 1630, 580))
        if not benzer(o.yazi((600, 65, 1240, 115)), ad):
            raise Takildi(f"{ad} listede bulunamadı")
        for _ in range(2):  # uyanınca tavan 60'tan 80'e çıkıyor
            simdi, tavan = self.seviye()
            hedef = min(int(self.ayar["kahraman.hedef"]), tavan)
            if simdi < hedef:
                self.seviye_atlat(ad, hedef)
                simdi = self.seviye()[0]
            if not (tavan == simdi == 60 and self.ayar["kahraman.uyandir"] and self.uyandir(ad)):
                break
        o.menuleri_kapat()

    def seviye_atlat(self, ad, hedef):
        o = self.oyun
        o.bas("LEVEL UP", "SMALL XP SCROLL", (590, 645, 760, 685))
        durgun = onceki = 0
        while durgun < 3:
            s = sayilar(o.yazi((505, 303, 740, 340)).upper().replace("LV", ""))
            simdi = s[0] if s else 0
            if simdi >= hedef:
                break
            durgun = durgun + 1 if simdi == onceki else 0
            onceki = simdi
            for tur, y in (("large", 684), ("medium", 552), ("small", 420)):
                var = (sayilar(o.yazi((760, y + 6, 975, y + 38), 3).upper().replace("HAVE", "")) or [0])[-1]
                if self.ayar[f"kahraman.{tur}"] and var > (self.ayar["kahraman.large_kalsin"] if tur == "large" else 10):
                    o.tikla_piksel(1227, y)
                    break
            else:
                self.yaz("Kullanabileceğim XP scroll kalmadı.")
                break
        else:
            self.yaz(f"{ad} {onceki}. seviyede takıldı.")
        self.yaz(f"{ad} {simdi}. seviye.")
        o.tikla_piksel(1331, 250)  # pencerenin X'i
        o.bekle(0.5)

    def uyandir(self, ad):
        o = self.oyun
        sart = o.yazi((1130, 920, 1640, 952)).upper()
        gem = max(sayilar(sart.split("+")[-1]), default=0) if "GEM" in sart else 0
        if gem > self.ayar["kahraman.uyandir_gem"]:
            self.yaz(f"{ad} uyandırması {gem:,} gem istiyor, sınırının üstünde.")
            return False
        if o.ara("CRAFT", (1450, 830, 1640, 910))[0]:
            if not self.ayar["kahraman.madalya"]:
                return False
            o.bas("CRAFT", "AWAKENING MEDAL", (1450, 830, 1640, 910))
            o.bas("CRAFT 650 ORE", "STATS HELP", (650, 680, 1200, 760))
        o.bas("AWAKEN", "AWAKENING...", (1180, 830, 1640, 905))
        if not o.gelene_kadar("STATS HELP", 25):
            raise Takildi(f"{ad} uyandırması bitmedi")
        yeni = takim.asil(ad)
        self.kadro_yaz([yeni if a == ad else a for a in self.kadro()])
        self.yaz(f"{ad} uyandı.")
        return True

    def crest(self):
        """Takımın crest'lerini oyunun Auto'suyla hedef kademeye kadar çevirir."""
        o = self.oyun
        kademeler = ["COMMON", "EPIC", "LEGENDARY", "MYTHIC", "SECRET"]
        hedef = self.ayar["crest.dur"].upper()
        for i in range(4):
            o.menuleri_kapat()
            self.heroes_ac()
            o.bas("UPGRADE", "KITCHEN", (850, 100, 1030, 170))
            o.bas("CRESTS", "ALL CRESTS", (480, 540, 710, 600))
            o.bas("EQUIPPED TEAM")
            o.tikla_piksel(330 + 196 * i, 560)
            yazi = o.yazi((1250, 230, 1640, 470)).upper()
            var = next((k for k in kademeler if k + " CREST" in yazi), None)
            if var and kademeler.index(var) >= kademeler.index(hedef):
                continue
            jeton = (sayilar(o.yazi((1050, 215, 1230, 255))) or [0])[-1]
            if jeton <= self.ayar["harcama.min_crest"]:
                self.yaz("Crest token sınırına geldim.")
                break
            o.bas("AUTO", "AUTO ROLL", (1400, 560, 1640, 640))
            o.bas("SECRET" if hedef == "SECRET" else f"{hedef} OR BETTER")
            o.bas("START")
            if o.gelene_kadar("SECRET PITY", 2):
                if self.ayar["crest.pity"]:
                    o.bas("CANCEL")
                    self.yaz("Crest çevirme Secret garantisini yakabilir, başlatmadım.")
                    break
                o.bas("START")
            for _ in range(120):
                jeton = (sayilar(o.yazi((1050, 215, 1230, 255))) or [jeton])[-1]
                if o.bul(o.oku(), "REROLL CREST") or jeton <= self.ayar["harcama.min_crest"]:
                    break
                o.bekle(2)
            self.yaz("Takımın bir crest'ini çevirdim.")
        o.menuleri_kapat()

    # --- eşya ---
    def esya(self):
        self.isaretle("esya", time.time() + 3 * 3600)
        if self.ayar["pet.yumurta"]:
            self.dene(self.yumurtalari_ac)
        if self.ayar["pet.birlestir"]:
            self.dene(self.petleri_birlestir)

    # --- harcama ---
    def harcama(self):
        self.isaretle("harcama", time.time() + 2 * 3600)
        self.infinitee_don()
        if self.ayar["harcama.guild"] != "Hiçbir şey":
            self.dene(self.guild_dukkani)
        if self.ayar["harcama.gunluk_gem"]:
            self.dene(self.summon)

    def gem(self):
        """Savaş ekranındaki mavi gem; iki okuma aynı büyüklükte değilse hata verir."""
        a, b = ((sayilar(self.oyun.yazi((1525, 38, 1695, 76))) or [0])[-1] for _ in range(2))
        if not a or abs(a - b) > 5000:
            raise Takildi("gem sayısı okunamadı")
        return min(a, b)

    def summon(self):
        o, gun = self.oyun, time.time() // 86400
        bedel = 1000 if self.ayar["harcama.banner"] == "Standard" else 10000  # x10
        harcanan = self.durum.get("summon", [gun, 0])
        harcanan = harcanan[1] if harcanan[0] == gun else 0
        gem = self.gem()
        self.summon_ac(self.ayar["harcama.banner"].upper())
        cekilen = 0
        while harcanan + bedel <= self.ayar["harcama.gunluk_gem"] and gem - bedel >= self.ayar["harcama.min_gem"]:
            if self.ayar["harcama.pity_dur"] and self.garantiye_kalan() <= 10:
                self.yaz("Garanti Mythic'e az kaldı, son çekilişi sana bıraktım.")
                break
            o.tikla_piksel(767, 871)
            self.summon_sonucu()
            harcanan, gem, cekilen = harcanan + bedel, gem - bedel, cekilen + 10
            self.isaretle("summon", [gun, harcanan])
        if cekilen:
            self.yaz(f"{cekilen} summon çektim, bugün toplam {harcanan:,} gem.")

    def guild_dukkani(self):
        o, ad = self.oyun, self.ayar["harcama.guild"].upper()
        self.guild_ac("SHOP", "YOUR GUILD TOKENS")
        ad = "25 CREST TOKENS" if "CREST" in ad else ad
        o.tekerlek(900, 700, 15)
        for _ in range(5):
            yer, _ = o.ara(ad, (330, 400, 1740, 980))
            if yer:
                break
            o.tekerlek(900, 700, -3)
        else:
            raise Takildi(f"{ad} guild dükkânında bulunamadı")
        dugme = next((n for n in o.yesil_dugmeler((330, yer.y, 1740, 1000), en=(200, 480))
                      if abs(n[0] - yer.x) < 260 and n[1] - yer.y < 200), None)
        jeton = (sayilar(o.yazi((320, 385, 700, 430))) or [0])[-1]
        bedel = (sayilar(o.yazi((dugme[0] - 150, dugme[1] - 18, dugme[0] + 150, dugme[1] + 18))) or [0])[0] if dugme else 0
        if bedel and jeton >= bedel:
            o.tikla_piksel(*dugme, izin="SHOP")
            self.yaz(f"Guild dükkânından {ad.title()} aldım ({bedel} token).")

    # --- elemental rush ---
    def elemental(self):
        gun = time.time() // 86400
        kayit = self.durum.get("elemental_gun", [gun, []])
        biten = kayit[1] if kayit[0] == gun else []
        for kod, (boss, element) in ELEMENTAL.items():
            secim = self.ayar[f"elemental.{kod}"]
            if secim == "Kapalı" or kod in biten:
                continue
            biten = biten + [kod]
            self.isaretle("elemental_gun", [gun, biten])
            self.infinitee_don()
            if secim == "Otomatik":
                uyeler = takim.element_takimi(self.kadro(), element)
                if not uyeler:
                    self.yaz(f"{boss.title()}: yeterli {element} kahramanı yok.")
                    continue
                secim = self.ayar["takim.elemental"]
                self.takim_kur(secim, self.gercek_adlar(uyeler))
            self.dene(lambda: self.elemental_dovus(boss, int(secim)))
            return  # sıradaki boss'tan önce World Boss gibi saatli işlere bakılsın
        self.isaretle("elemental", (gun + 1) * 86400 + 300)

    def dovuse_gir(self, yer, beklenen):
        """Büyük FIGHT! yazısı okunmuyor, düğmeye yerinden basılır."""
        for _ in range(4):
            self.oyun.tikla_piksel(*yer)
            if self.oyun.gelene_kadar(beklenen, 4):
                return
        raise Takildi("dövüş başlamadı")

    def savastan_cik(self, birak):
        """Sonuç ekranındaki INFINITE'e basar; konuşma kutusu örtüyorsa dövüş başlayınca bırakır."""
        o = self.oyun
        for _ in range(30):
            k = o.oku()
            if o.bul(k, "PAUSE"):
                return
            if not o.tikla_yazi("INFINITE", (1000, 600, 1450, 860)):
                o.tikla_yazi(birak, (700, 200, 1150, 290))
            o.bekle(1.5)
        raise Takildi("savaştan çıkılamadı")

    def elemental_dovus(self, boss, no):
        o = self.oyun
        self.play_ac()
        o.bas("VIEW BOSSES", "EDIT TEAM", (1290, 790, 1660, 880))
        o.bas(boss, bolge=(230, 150, 470, 480))
        o.tikla_piksel(945 + 75 * (no - 1), 601)
        hak = sayilar(o.yazi((1180, 818, 1560, 854)))
        if hak and hak[0] == 0 and not self.ayar["elemental.anahtar"]:
            self.yaz(f"{boss.title()}: bugünkü haklar bitmiş.")
            return
        self.dovuse_gir((1364, 891), "GIVE UP")
        kazanma = kayip = 0
        while kazanma < 3 and kayip < max(1, self.ayar["genel.kayip"]):
            for _ in range(240):
                k = o.oku()
                if o.bul(k, "BOSSES") and o.bul(k, "INFINITE"):
                    break
                o.bekle(1.5)
            else:
                raise Takildi(f"{boss.title()} dövüşü bitmedi")
            if not o.var(k, "DEFEATED"):
                kazanma += 1
            else:
                kayip += 1
                r, g, b = np.asarray(o.kare().crop((552, 408, 1291, 414)).convert("RGB"), dtype=int).T
                can = round(((r > 170) & (g < 110)).mean() * 100)  # kırmızı can çubuğu
                if can > 50:
                    self.yaz(f"{boss.title()} bu takımla geçilmiyor, canının %{can}'i kaldı. Yarın yine denerim.")
                    break
            if kazanma >= 3 or not (o.tikla_yazi("TRY AGAIN") or o.tikla_yazi("FIGHT AGAIN")):
                break
            o.bekle(4)
        if kazanma:
            self.yaz(f"{boss.title()}: {kazanma} galibiyet.")
        self.savastan_cik("GIVE UP")

    # --- hikâye ---
    def hikaye(self):
        o = self.oyun
        self.isaretle("hikaye", time.time() + 12 * 3600)
        self.infinitee_don()
        self.takim_sec(self.ayar["hikaye.takim"])
        self.play_ac()
        o.bas("CONTINUE", "STORY MODE", (1400, 290, 1640, 370))
        self.dovuse_gir((1480, 782), "LEAVE STAGE")
        gecilen = kayip = tekrar = 0
        onceki, bitis = None, time.time() + 1800
        while True:
            k = o.oku()
            simdi = "gecti" if o.var(k, "STAGE CLEAR") else "kaldi" if o.var(k, "DEFEATED") else None
            if simdi:
                if simdi != onceki:
                    gecilen, kayip = gecilen + (simdi == "gecti"), 0 if simdi == "gecti" else kayip + 1
                    tekrar += simdi == "gecti" and tekrar > 0
                    onceki = simdi
                if time.time() > bitis or tekrar > 20:
                    break
                if kayip >= max(1, self.ayar["genel.kayip"]):
                    if self.ayar["hikaye.takilinca"] == "Bırak" or tekrar:
                        break
                    kayip, tekrar, onceki = 0, 1, None
                    o.bas("STORY MAP", "STORY MODE")
                    secili = next((i for i in range(5) if o.ara("NEXT", (330 + 305 * i - 60, 570, 330 + 305 * i + 60, 600))[0]), 1)
                    o.tikla_piksel(260 + 305 * max(0, secili - 1), 630)
                    self.dovuse_gir((1480, 782), "LEAVE STAGE")
                elif simdi == "gecti" and not tekrar:
                    o.tikla_yazi("NEXT STAGE")
                # kaybedince ve tekrarda Auto Repeat 5 sn sonra kendisi başlatıyor
            elif not simdi:
                onceki = None
                if time.time() > bitis + 300:
                    raise Takildi("hikâye bölümü bitmedi")
            o.bekle(0.7)
        self.savastan_cik("LEAVE STAGE")
        self.yaz(f"Hikâyede {gecilen} bölüm geçtim" + (", sıradakine gücüm yetmedi." if kayip or tekrar else "."))

    # --- pet ---
    def petler_ac(self, sekme):
        o = self.oyun
        o.bas("PETS", "SKINS", SOL_MENU)
        o.bas(sekme, "PET STORAGE" if sekme == "PETS" else "EGGS OPENED", (560, 145, 1060, 190))

    def yumurtalari_ac(self, adlar=("BEAST EGG", "PET EGG"), tur=20):
        """Çantadaki yumurtaları açar; pet deposunda yer kalmazsa durur."""
        o = self.oyun
        self.infinitee_don()
        for ad in adlar:
            for _ in range(tur):
                self.petler_ac("EGGS")
                for _ in range(3):  # ok ile doğru yumurtaya geç
                    if sade(ad) in sade(o.yazi((290, 345, 560, 390))):
                        break
                    o.tikla_piksel(586, 289)
                else:
                    break
                var = (sayilar(o.yazi((250, 412, 600, 445))) or [0])[0]
                yer = (sayilar(o.yazi((250, 915, 600, 948))) or [0])[0]
                adet = 10 if min(var, yer - 5) >= 10 else 1
                if var < 1 or yer <= 5:
                    if var:
                        self.yaz("Pet deposu dolu, yumurta açmıyorum.")
                    break
                o.tikla_piksel(*((529, 694) if adet == 10 else (316, 694)))
                self.yaz(f"{adet} {ad.title()} açtım.")
                for _ in range(40):  # sonuç ekranı tıklamadan kapanmıyor
                    if o.gelene_kadar("EGGS OPENED", 1):
                        break
                    o.tikla_piksel(920, 1020)
                o.menuleri_kapat()
        o.menuleri_kapat()

    def petleri_birlestir(self):
        """En nadir petlerin en iyisine zayıf kopyalarını yedirir. Kilitli, parlak veya yıldızlı peti yedirmez."""
        o = self.oyun
        self.infinitee_don()
        self.petler_ac("PETS")
        o.tekerlek(900, 330, 12)
        bakilan = set()
        for i in range(18):
            kart = 266 + 155 * (i % 9), 337 + 157 * (i // 9)
            o.tikla_piksel(*kart)
            ad = sade(o.yazi((660, 582, 975, 616)))
            if not ad or ad in bakilan:
                continue
            bakilan.add(ad)
            for _ in range(5):
                if not o.ara("FUSE +1 STAR", (1150, 640, 1420, 700))[0]:
                    break
                # Tek kopya kaldıysa oyun sormadan onu yediriyor; o kopya listede yanındaki kart.
                if 2 in sayilar(o.yazi((650, 718, 960, 752)))[:1]:
                    if i % 9 == 8 or not self.yem_olur(o.kare(), kart[0] + 155, kart[1]):
                        break
                    o.tikla_yazi("FUSE +1 STAR", (1150, 640, 1420, 700))
                    self.yaz("Bir pete yıldız ekledim.")
                    o.bekle(1.5)
                    break
                o.tikla_yazi("FUSE +1 STAR", (1150, 640, 1420, 700))
                if not o.gelene_kadar("PICK THE COPY TO FEED", 3):
                    break
                k = o.kare()
                yemlik = None if o.var(o.oku(k), "5 STARS") else next(
                    (n for n in ((508 + 196 * (j % 5), 430 + 241 * (j // 5)) for j in range(10)) if self.yem_olur(k, *n)), None)
                if not yemlik:
                    o.menuleri_kapat()
                    self.petler_ac("PETS")
                    break
                o.tikla_piksel(*yemlik)
                self.yaz("Bir pete yıldız ekledim.")
        o.menuleri_kapat()

    def yem_olur(self, kare, x, y):
        """Kartta pet var mı; kilit (sağ üst), SHINY yazısı ve yıldız (alt) yok mu?"""
        def oran(x0, y0, x1, y1, kosul):
            r, g, b = np.asarray(kare.crop((x + x0, y + y0, x + x1, y + y1)).convert("RGB"), dtype=int).T
            return kosul(r, g, b).mean()

        def sari(r, g, b):
            return (r > 200) & (g > 130) & (b < 120)
        shiny = any(s.metin.upper().startswith("SH") for s in self.oyun.oku(kare.crop((x - 70, y - 70, x + 75, y + 145)), 2))
        return (oran(-50, -45, 50, 50, lambda r, g, b: (r + g + b) < 130) > 0.2 and not shiny
                and oran(44, -53, 55, -38, sari) < 0.2 and oran(-30, 54, 30, 62, sari) < 0.06)
