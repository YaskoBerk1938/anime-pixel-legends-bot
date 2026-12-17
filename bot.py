"""Raid Botu - yasko tarafından yapıldı.

Bot motoru: hangi görevin sırası geldiyse onu yapar, boşta kalınca farm yapar.

Ekran davranışları OYUN_NOTLARI.md'de. Orada "görülmedi" yazan hiçbir ekran için kod yok.
"""
import json
import os
import re
import subprocess
import time
import traceback
import urllib.request
from datetime import datetime
from pathlib import Path

import numpy as np

from auction import Auction
from gorevler import Gorevler
from oyun import Durdur, Oyun, Takildi, sade

DURUM_DOSYASI = Path(__file__).with_name("durum.json")
HATA_DOSYASI = Path(__file__).with_name("hata.log")
RAIDLER = {"arsenal": "ARSENAL HORROR", "golem": "SIEGE GOLEM", "devils": "TWIN DEVILS"}
ZORLUKLAR = ["NORMAL", "NIGHTMARE", "ABYSS"]
# Bir World Boss dövüşü Dragon Bun'la ~3,9M, yemeksiz ~3,2M hasar
WB_DOVUS = {"500K": 1, "5M": 2, "25M": 9, "100M": 30, "250M": 75}
RAID_TUR = 20  # birden fazla boss seçiliyse kaç raidde bir değişsin
SOL_MENU = (0, 150, 170, 960)
OYUN_ADRESI = "roblox://experiences/start?placeId=127888232241302"
# Vakti gelince farm'ı bölen menü görevleri, bu sırayla
MENU_GOREVLERI = ("yemek", "auction", "artibir", "gunluk", "kahraman", "esya", "harcama", "elemental", "hikaye")


class Bot(Gorevler, Auction):
    def __init__(self, ayar, yaz, dur):
        self.ayar, self.yaz = ayar, yaz
        self.oyun = Oyun(yaz, dur)
        self.raid_kayip = 0
        self.raid_kapali = False
        self.kazanma = 0
        try:
            self.durum = json.loads(DURUM_DOSYASI.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            self.durum = {}

    def isaretle(self, ad, deger):
        self.durum[ad] = deger
        DURUM_DOSYASI.write_text(json.dumps(self.durum, indent=2), encoding="utf-8")

    def bildir(self, metin, tur):
        adres = self.ayar["bildirim.webhook"]
        if not adres.startswith("https://") or not self.ayar[f"bildirim.{tur}"]:
            return
        istek = urllib.request.Request(adres, json.dumps({"content": metin}).encode(),
                                       {"Content-Type": "application/json", "User-Agent": "RaidBotu"})
        try:
            urllib.request.urlopen(istek, timeout=10)
        except OSError as e:
            self.yaz(f"Discord bildirimi gitmedi: {e}")

    # --- ana döngü ---
    def calis(self, tek=None):
        """tek: yalnızca bu görevi yapıp durur (Auction sayfasındaki eşya okuma)."""
        takilma = 0
        hazir = False
        try:
            while True:
                try:
                    if tek:
                        getattr(self, tek)()
                        return
                    if not hazir:
                        self.hazirlan()
                        hazir = True
                    self.sirada()()
                    takilma = 0
                except Takildi as e:
                    takilma += 1
                    self.oyun.resim_sakla()
                    self.yaz(f"Takıldım: {e}. Baştan deniyorum ({takilma}/5).")
                    if takilma == 5:
                        self.bildir(f"Raid botu durdu: {e}", "takilma")
                        self.yaz("5 kez üst üste takıldım, durdum.")
                        return
                    self.oyun.bekle(5)
                    if self.ayar["guvenlik.donma"] and self.dondu_mu():
                        self.yeniden_ac()
                    self.temizle()
        except Durdur:
            self.yaz("Durduruldu.")
        except Exception as e:
            HATA_DOSYASI.write_text(traceback.format_exc(), encoding="utf-8")
            self.yaz(f"Beklenmeyen hata, durdum: {e}")
            self.bildir(f"Raid botu hata verip durdu: {e}", "takilma")

    def hazirlan(self):
        """Başlarken bir kez: oyunun istek ayarları ve ana takım."""
        if self.ayar["guvenlik.istek"] and not self.durum.get("istek_kapali"):
            self.oyun_ayarlari()
            self.isaretle("istek_kapali", True)
        if self.ayar["takim.oto"] and time.time() >= self.durum.get("ana_takim", 0):
            self.dene(self.ana_takim)

    def dondu_mu(self):
        """Oyun kapalıysa veya ekran 20 saniye hiç değişmediyse True."""
        try:
            once = np.asarray(self.oyun.kare().convert("L"), dtype=int)
            for _ in range(4):
                self.oyun.bekle(5)
                if np.abs(np.asarray(self.oyun.kare().convert("L"), dtype=int) - once).mean() > 0.2:
                    return False
            return True
        except Takildi:
            return True

    def yeniden_ac(self):
        self.yaz("Oyun donmuş veya kapanmış, yeniden açıyorum.")
        subprocess.run(["taskkill", "/f", "/im", "RobloxPlayerBeta.exe"], capture_output=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
        self.oyun.bekle(5)
        os.startfile(OYUN_ADRESI)
        bitis = time.time() + 240
        while time.time() < bitis:
            self.oyun.bekle(5)
            try:
                if self.oyun.bul(self.oyun.oku(), "SUMMON"):
                    self.oyun.bekle(5)
                    return
            except Takildi:
                pass  # pencere henüz açılmadı
        raise Takildi("oyun yeniden açılamadı")

    def acik(self, gorev):
        return self.ayar[f"gorev.{gorev}"]

    def ozel_gorev(self):
        """Saati gelmiş, farm'ı bölmeye değen görev."""
        if self.acik("world_boss") and time.time() % 21600 < 600 and self.durum.get("wb") != time.time() // 21600:
            return self.world_boss
        if self.acik("boss_rush") and time.time() >= self.durum.get("rush_hazir", 0):
            return self.boss_rush
        for gorev in MENU_GOREVLERI:
            vakti = self.auction_vakti() if gorev == "auction" else time.time() >= self.durum.get(gorev, 0)
            if self.acik(gorev) and vakti:
                return getattr(self, gorev)
        return None

    def raid_zamani(self):
        if self.raid_kapali or not any(self.ayar[f"raid.{k}"] for k in RAIDLER):
            return False
        if self.acik("infinite") and self.ayar["farm.bosta"] == "Raid":
            return True
        bas, bit = self.ayar["raid.baslangic"], self.ayar["raid.bitis"]
        simdi = f"{datetime.now():%H:%M}"
        return self.acik("raid") and (bas <= simdi < bit if bas < bit else simdi >= bas or simdi < bit)

    def sirada(self):
        return self.ozel_gorev() or (self.raid if self.raid_zamani() else self.infinite)

    # --- gezinme ---
    def temizle(self):
        """Açık menüyü kapatır. Raid kaybı penceresine dokunmaz, kendi kapanmasını bekler."""
        for _ in range(12):
            k = self.oyun.oku()
            if self.oyun.var(k, "TEAM FELL"):
                self.oyun.bekle(2)
            elif self.oyun.var(k, "DISCONNECTED") or self.oyun.var(k, "RECONNECT"):
                self.yeniden_baglan()
            elif self.oyun.bul(k, "RETURN TO BATTLE"):
                self.oyun.tikla_yazi("RETURN TO BATTLE")
                self.oyun.bekle(1.5)
            else:
                self.oyun.menuleri_kapat()
                return

    def yeniden_baglan(self):
        if not self.ayar["guvenlik.kopma"]:
            raise Takildi("bağlantı koptu")
        self.yaz("Bağlantı koptu, yeniden bağlanıyorum.")
        self.oyun.tikla_yazi("RECONNECT")
        if not self.oyun.gelene_kadar(["SUMMON"], 90):
            self.yeniden_ac()

    def play_ac(self):
        self.oyun.bas("PLAY", "COMING SOON", SOL_MENU)

    def raidden_cik(self):
        """Ödül kaybetmeden çıkar: raid bitene kadar bekler, sonuç penceresinde LEAVE'e basar."""
        o = self.oyun
        for _ in range(120):
            k = o.oku()
            if o.var(k, "RAID CLEARED") or o.var(k, "RAID FAILED"):
                if o.tikla_yazi("LEAVE"):
                    o.bekle(2)
            elif not o.bul(k, "LEAVE RAID") and not o.var(k, "TEAM FELL") and o.bul(k, "PAUSE"):
                return
            o.bekle(0.7)
        raise Takildi("raidden çıkılamadı")

    def infinitee_don(self):
        """Nerede olursa olsun Infinite savaş ekranına gelir."""
        self.temizle()
        o = self.oyun
        k = o.oku()
        if o.bul(k, "LEAVE RAID") or o.var(k, "RAID CLEARED") or o.var(k, "RAID FAILED"):
            self.raidden_cik()
        elif not o.bul(k, "PAUSE"):
            self.play_ac()
            o.bas("PLAY INFINITE", "PAUSE")

    def takim_sec(self, no):
        if no == "Değiştirme":
            return
        o = self.oyun
        sekme = 367 + 49 * (int(no) - 1), 169

        def aktif():  # aktif takımın numarası sarı
            x, y = o.nokta(*sekme)
            r, g, b = np.asarray(o.kare().crop((x - 24, y - 16, x + 24, y + 16)).convert("RGB"), dtype=int).T
            return ((r > 180) & (g > 130) & (b < 110)).mean() > 0.4
        o.bas("HEROES", "TEAM POWER", SOL_MENU)
        for _ in range(4):
            if aktif():
                break
            o.tikla_nokta(*sekme)
            o.tikla_nokta(248, 169)  # SET ACTIVE
        else:
            raise Takildi(f"{no} numaralı takım seçilemedi")
        o.menuleri_kapat()

    # --- görevler ---
    def infinite(self):
        o = self.oyun
        self.infinitee_don()
        self.takim_sec(self.ayar["infinite.takim"])
        self.yaz("Infinite'te farm yapıyorum.")
        son_hareket = time.time()
        while not self.ozel_gorev() and not self.raid_zamani():
            k = o.oku()
            if o.var(k, "DISCONNECTED"):
                self.yeniden_baglan()
                return
            if time.time() - son_hareket > 300:  # 20 dakika hareketsizlikte Roblox atıyor
                o.git(*o.nokta(700, 350))
                son_hareket = time.time()
            o.bekle(5)

    def raid_ac(self, boss):
        o = self.oyun
        self.infinitee_don()
        self.takim_sec(self.ayar["raid.takim"])
        self.play_ac()
        o.bas("VIEW BOSSES", "YOUR TEAM POWER", (550, 780, 900, 880))
        o.bas(RAIDLER[boss], "BOSS INFO", (80, 120, 840, 185))
        hedef = self.ayar["raid.zorluk"].upper()
        for _ in range(4):
            k = o.oku()
            simdi = next((z for z in ZORLUKLAR if o.bul(k, z, (950, 170, 1300, 240))), None)
            if simdi == hedef:
                break
            if simdi is None:
                o.bekle(1)
                continue
            # sağ ve sol ok
            o.tikla_nokta(1257 if ZORLUKLAR.index(hedef) > ZORLUKLAR.index(simdi) else 682, 303)
        else:
            raise Takildi(f"zorluk {hedef} seçilemedi")
        for _ in range(4):
            dugme, _ = o.ara("AUTO RAID: ON", (650, 850, 1200, 940))  # OFF da buna benzer, sonuna bak
            if dugme and sade(dugme.metin).endswith("ON"):
                break
            if dugme and "OF" in sade(dugme.metin)[-4:]:
                o.tikla_yazi(dugme.metin)
            o.bekle(1)
        else:
            raise Takildi("Auto Raid açılamadı")
        o.bas("PLAY SOLO", "LEAVE RAID")

    def raid(self):
        o = self.oyun
        secili = [k for k in RAIDLER if self.ayar[f"raid.{k}"]]
        sira = self.durum.get("raid_sira", 0) % len(secili)
        self.raid_ac(secili[sira])
        self.yaz(f"{RAIDLER[secili[sira]].title()} {self.ayar['raid.zorluk']} başladı.")
        tur, onceki, son_hareket, son_olay = 0, None, time.time(), time.time()
        while True:
            k = o.oku()
            simdi = ("kazandi" if o.var(k, "RAID CLEARED") else "kaybetti" if o.var(k, "RAID FAILED") else None)
            if simdi and simdi != onceki:
                tur, son_olay = tur + 1, time.time()
                if simdi == "kazandi":
                    self.raid_kayip, self.kazanma = 0, self.kazanma + 1
                    if self.kazanma % 10 == 0:
                        self.yaz(f"{self.kazanma} raid kazandım.")
                else:
                    self.raid_kayip += 1
                    self.yaz(f"Raid kaybedildi ({self.raid_kayip}/{self.ayar['genel.kayip']}).")
                if self.raid_kayip >= max(1, self.ayar["genel.kayip"]):
                    self.yaz("Üst üste çok kaybettim, raidi bırakıp Infinite'e geçiyorum.")
                    self.raid_kapali = True
                degistir = len(secili) > 1 and tur >= RAID_TUR
                if degistir:
                    self.isaretle("raid_sira", sira + 1)
                if degistir or self.ozel_gorev() or not self.raid_zamani():
                    self.raidden_cik()
                    return
            onceki = simdi
            if o.var(k, "DISCONNECTED"):
                self.yeniden_baglan()
                return
            if o.bul(k, "PAUSE"):
                raise Takildi("raid bitip Infinite'e döndü")
            if time.time() - son_olay > 240:
                raise Takildi("4 dakikadır raid bitmedi")
            if time.time() - son_hareket > 300:
                o.git(*o.nokta(700, 350))
                son_hareket = time.time()
            o.bekle(1)

    def boss_rush(self):
        o = self.oyun
        self.infinitee_don()
        self.takim_sec(self.ayar["boss_rush.takim"])
        self.play_ac()
        o.bas("START A RUSH", "RECOMMENDED POWER")
        dugme = (1250, 690, 1700, 850)
        yer, kelimeler = o.ara("RESTING", dugme)
        if yer:  # altında kalan süre yazıyor: 41:42
            sure = " ".join(s.metin for s in o.satirlar(kelimeler)
                            if dugme[0] < s.orta[0] < dugme[2] and yer.orta[1] + 15 < s.orta[1] < dugme[3])
            sure = re.search(r"([0-9]{1,2}) ?[:.]", sure.upper().replace("O", "0"))
            dk = int(sure[1]) + 1 if sure else 10
            self.isaretle("rush_hazir", time.time() + dk * 60)
            self.yaz(f"Boss Rush dinleniyor, {dk} dakika sonra bakacağım.")
            o.menuleri_kapat()
            return
        o.bas("START RUSH", "GIVE UP")
        self.yaz("Boss Rush başladı.")
        self.isaretle("rush_hazir", time.time() + 3610)
        son = int(self.ayar["boss_rush.son"])
        bitis = time.time() + 900
        while time.time() < bitis:
            k = o.oku()
            if o.var(k, "RUSH CLEARED"):
                self.yaz("Boss Rush 10/10 bitti.")
                o.gelene_kadar("PAUSE", 20)  # X'i Players düğmesinin altında kalıyor; pencere 10 sn'de kendisi kapanıyor
                return
            if o.var(k, "BEAST DEFEATED"):
                if son < 10 and o.var(k, f"BEAST {son}"):
                    o.bas("QUIT & BANK")
                    self.yaz(f"{son}. bosstan sonra ödülü aldım.")
                    return
                if not o.var(k, "AUTO CONTINUE"):
                    o.tikla_yazi("CONTINUE!")
            elif o.bul(k, "PAUSE"):
                self.yaz("Boss Rush bitti.")  # kaybetme ekranı görülmedi; oyun Infinite'e dönüyor
                return
            o.bekle(1)
        raise Takildi("Boss Rush 15 dakikada bitmedi")

    def world_boss(self):
        o = self.oyun
        yuva = time.time() // 21600
        if self.acik("yemek") and self.ayar["yemek.boss"] != "Değiştirme":
            self.dene(lambda: self.yemek(self.ayar["yemek.boss"]))
        self.infinitee_don()
        self.takim_sec(self.ayar["world_boss.takim"])
        hedef = WB_DOVUS.get(self.ayar["world_boss.hedef"].split()[0], 999)
        for _ in range(4):  # üstteki kırmızı şerit; yazısı okunmayacak kadar küçük
            o.tikla_nokta(270, 127)
            if o.gelene_kadar("FIGHT", 2.5):
                break
        else:
            raise Takildi("World Boss penceresi açılmadı")
        o.bas("FIGHT")
        self.yaz("World Boss'a girdim.")
        dovus, bitis = 0, time.time() + 3600
        while time.time() < bitis:
            k = o.oku()
            if o.bul(k, "FIGHT AGAIN"):
                dovus += 1
                if dovus >= hedef:
                    o.bas("BACK")
                    break
                o.tikla_yazi("FIGHT AGAIN")
                o.bekle(3)
            elif o.bul(k, "PAUSE"):  # boss öldü, oyun Infinite'e döndü
                break
            o.bekle(1)
        self.isaretle("wb", yuva)
        self.yaz(f"World Boss bitti, {dovus} dövüş.")
