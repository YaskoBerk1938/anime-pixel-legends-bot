"""Raid Botu - yasko tarafından yapıldı.

Roblox raid/gacha botunun arayüzü. Ayarlar ayarlar.json dosyasına kaydedilir, bot bot.py'de çalışır."""
import ctypes
import json
import queue
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

import customtkinter as ctk
from PIL import Image

import takim
from auction import ESYA_DOSYASI, ESYA_KLASORU, SURELER
from bot import DURUM_DOSYASI, Bot

AYAR_DOSYASI = Path(__file__).with_name("ayarlar.json")
KADRO_DOSYASI = Path(__file__).with_name("kadro.json")

ZEMIN, PANEL, SATIR = "#17132B", "#211B3D", "#2C2450"
ALTIN, ALTIN_KOYU = "#E3B23C", "#C2942A"
YAZI, SOLUK = "#F3F0FF", "#A9A1CC"
YESIL, KIRMIZI = "#4FBF67", "#D9475A"

# anahtar, ad, açıklama
GOREVLER = [
    ("infinite", "Boş zamanda farm", "Raid veya Infinite, Farm sayfasından seç"),
    ("boss_rush", "Boss Rush", "Saatte bir, Beast Egg için"),
    ("world_boss", "World Boss", "03, 09, 15 ve 21'de, ilk dakikada girer"),
    ("gunluk", "Günlük ödüller", "Görevler, check-in, guild boss"),
    ("yemek", "Yemek", "Süre azalınca yer, biterse pişirir"),
    ("elemental", "Elemental Rush", "Boss başına günde 3 galibiyet"),
    ("raid", "Saatli raid", "Boş zamanda Infinite seçiliyse"),
    ("hikaye", "Hikâye", "Sıradaki bölümü geçmeye çalışır"),
    ("artibir", "Karakterlere +1 bas", "Kopyası birikenlerde APPLY +1"),
    ("kahraman", "Kahraman geliştirme", "Seviye, uyandırma, crest"),
    ("esya", "Eşya ve pet", "Yumurta açma, birleştirme"),
    ("auction", "Auction satışı", "Auction sayfasında seçtiklerini satar"),
    ("harcama", "Harcama", "Summon ve guild dükkânı, sınırına kadar"),
]
YEMEKLER = ["Taiyaki", "Cosmic Parfait", "Dragon Bun", "Fire Curry", "Celestial Shaved Ice",
            "Meat on Bone", "Deluxe Sushi", "Ramen", "Dango", "Onigiri"]
ELEMENTAL = [("puck", "Puck", "Nature"), ("ifrit", "Ifrit", "Water"), ("adam", "Adam", "Dark"),
             ("guanyin", "Guanyin", "Fire"), ("statue", "Statue of God", "Light")]
RAIDLER = [("arsenal", "Arsenal Horror"), ("golem", "Siege Golem"), ("devils", "Twin Devils")]
SAATLER = [f"{s:02d}:00" for s in range(24)]
TAKIMLAR = ["Değiştirme", "1", "2", "3", "4"]

VARSAYILAN = {
    **{f"gorev.{k}": k in ("infinite", "boss_rush", "world_boss", "gunluk", "yemek", "artibir") for k, _, _ in GOREVLER},
    "takim.oto": True, "takim.ana": "2", "takim.elemental": "4",
    "farm.bosta": "Raid",
    "infinite.takim": "Değiştirme",
    "boss_rush.takim": "Değiştirme", "boss_rush.son": "10",
    "world_boss.takim": "Değiştirme", "world_boss.hedef": "25M (3 çanta)",
    "guild_boss.takim": "Değiştirme", "guild_boss.acik": True,
    "genel.kayip": 3,
    **{f"raid.{k}": k == "devils" for k, _ in RAIDLER},
    "raid.zorluk": "Nightmare", "raid.takim": "Değiştirme",
    "raid.baslangic": "00:00", "raid.bitis": "06:00",
    **{f"elemental.{k}": "Otomatik" for k, _, _ in ELEMENTAL}, "elemental.anahtar": False,
    "yemek.farm": "Taiyaki", "yemek.boss": "Değiştirme", "yemek.dakika": 30, "yemek.pisir": True,
    "harcama.banner": "Standard", "harcama.gunluk_gem": 0, "harcama.min_gem": 50000,
    "harcama.pity_dur": True, "harcama.crest": False, "harcama.min_crest": 100,
    "harcama.guild": "Hiçbir şey",
    "hikaye.takim": "Değiştirme", "hikaye.takilinca": "Bırak",
    "kahraman.kim": "Sadece takım", "kahraman.hedef": "80",
    "kahraman.small": True, "kahraman.medium": True, "kahraman.large": True, "kahraman.large_kalsin": 1000,
    "kahraman.uyandir": False, "kahraman.uyandir_gem": 10000, "kahraman.madalya": False,
    "crest.dur": "Mythic", "crest.pity": True,
    "pet.yumurta": True, "pet.birlestir": False,
    "odul.giris": True, "odul.gorev": True, "odul.basarim": True, "odul.checkin": True,
    "odul.guild_gorev": True, "odul.ucretsiz": True, "odul.ucretsiz_pity": True, "odul.canta": False, "odul.kodlar": "",
    "guvenlik.tus": "F8", "guvenlik.donma": True, "guvenlik.kopma": True, "guvenlik.istek": True,
    "bildirim.webhook": "", "bildirim.takilma": True,
    "auction.liste": [], "auction.deneme": 0,
    "genel.ustte": False,
}


def ayarlari_yukle():
    try:
        kayitli = json.loads(AYAR_DOSYASI.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        kayitli = {}
    return {k: kayitli.get(k, v) for k, v in VARSAYILAN.items()}


def gunluk_sifirlamaya_kalan():
    """Oyun günü 00:00 UTC'de (Türkiye saatiyle 03:00) sıfırlanıyor."""
    simdi = datetime.now(timezone.utc)
    yarin = (simdi + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    dakika = int((yarin - simdi).total_seconds() // 60)
    return f"{dakika // 60} sa {dakika % 60} dk"


class Arayuz(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=ZEMIN)
        self.title("Raid Botu - yasko")
        self.geometry("1060x770")
        self.minsize(960, 750)
        self.ayar = ayarlari_yukle()
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sayfalar, self.menu = {}, {}
        self.kayitlar, self.dur_istendi, self.is_parcasi = queue.Queue(), threading.Event(), None
        yan = ctk.CTkFrame(self, width=180, corner_radius=0, fg_color=PANEL)
        yan.grid(row=0, column=0, sticky="ns")
        yan.grid_propagate(False)
        ctk.CTkLabel(yan, text="Raid Botu", font=self.yazi(22, True), text_color=ALTIN).grid(
            row=0, column=0, padx=20, pady=(24, 0), sticky="w")
        ctk.CTkLabel(yan, text="yasko tarafından yapıldı", font=self.yazi(12), text_color=SOLUK).grid(
            row=1, column=0, padx=20, pady=(0, 12), sticky="w")
        for i, (ad, kur) in enumerate([
                ("Panel", self.panel_sayfasi), ("Farm ve boss", self.farm_sayfasi),
                ("Raid ve hikâye", self.raid_sayfasi), ("Elemental Rush", self.elemental_sayfasi),
                ("Takım", self.takim_sayfasi), ("Kahramanlar", self.kahraman_sayfasi), ("Eşya ve pet", self.esya_sayfasi),
                ("Yemek", self.yemek_sayfasi), ("Harcama", self.harcama_sayfasi),
                ("Auction", self.auction_sayfasi),
                ("Ödüller", self.odul_sayfasi), ("Güvenlik", self.guvenlik_sayfasi)], 2):
            dugme = ctk.CTkButton(yan, text=ad, width=156, height=40, anchor="w", font=self.yazi(15),
                                  fg_color="transparent", hover_color=SATIR, text_color=YAZI,
                                  command=lambda a=ad: self.goster(a))
            dugme.grid(row=i, column=0, padx=12, pady=3)
            self.menu[ad] = dugme
            sayfa = ctk.CTkFrame(self, fg_color="transparent")
            kur(sayfa)
            self.sayfalar[ad] = sayfa
        yan.grid_rowconfigure(14, weight=1)
        self.anahtar(yan, "genel.ustte", "Hep üstte tut", self.ustte_uygula).grid(
            row=15, column=0, padx=20, pady=20, sticky="w")

        self.ustte_uygula()
        self.goster("Panel")
        self.sayaci_guncelle()

    # --- ortak parçalar ---
    @staticmethod
    def yazi(boyut, kalin=False):
        return ctk.CTkFont("Segoe UI", boyut, "bold" if kalin else "normal")

    def kaydet(self, anahtar, deger):
        self.ayar[anahtar] = deger
        AYAR_DOSYASI.write_text(json.dumps(self.ayar, ensure_ascii=False, indent=2), encoding="utf-8")

    def goster(self, ad):
        for a, sayfa in self.sayfalar.items():
            sayfa.grid_forget()
            self.menu[a].configure(fg_color=SATIR if a == ad else "transparent",
                                   text_color=ALTIN if a == ad else YAZI)
        self.sayfalar[ad].grid(row=0, column=1, sticky="nsew", padx=24, pady=20)

    def anahtar(self, ust, ayar, metin="", sonra=None):
        def degisti():
            self.kaydet(ayar, bool(s.get()))
            if sonra:
                sonra()
        s = ctk.CTkSwitch(ust, text=metin, font=self.yazi(14), text_color=YAZI, progress_color=YESIL,
                          width=46, command=degisti)
        if self.ayar[ayar]:
            s.select()
        return s

    def secim(self, ust, ayar, secenekler):
        m = ctk.CTkOptionMenu(ust, values=secenekler, width=190, height=32, font=self.yazi(14),
                              dropdown_font=self.yazi(13), fg_color=ZEMIN, button_color=ZEMIN,
                              button_hover_color=PANEL, text_color=YAZI,
                              command=lambda d: self.kaydet(ayar, d))
        m.set(self.ayar[ayar])
        return m

    def sayi(self, ust, ayar, en=190):
        e = ctk.CTkEntry(ust, width=en, height=32, font=self.yazi(14), fg_color=ZEMIN, border_color=SATIR,
                         text_color=YAZI, justify="right")
        e.insert(0, f"{self.ayar[ayar]}")

        def degisti(_):
            metin = e.get().replace(".", "").strip()
            gecerli = metin.isdecimal()
            e.configure(border_color=SATIR if gecerli else KIRMIZI)
            if gecerli:
                self.kaydet(ayar, int(metin))
        e.bind("<KeyRelease>", degisti)
        return e

    def metin(self, ust, ayar, ornek):
        e = ctk.CTkEntry(ust, width=380, height=32, font=self.yazi(14), fg_color=ZEMIN, border_color=SATIR,
                         text_color=YAZI, placeholder_text=ornek, placeholder_text_color=SOLUK)
        if self.ayar[ayar]:
            e.insert(0, self.ayar[ayar])
        e.bind("<KeyRelease>", lambda _: self.kaydet(ayar, e.get().strip()))
        return e

    def bolum(self, ust, baslik, aciklama=None):
        ctk.CTkLabel(ust, text=baslik, font=self.yazi(18, True), text_color=ALTIN).pack(anchor="w", pady=(4, 0))
        if aciklama:
            ctk.CTkLabel(ust, text=aciklama, font=self.yazi(13), text_color=SOLUK).pack(anchor="w")
        kutu = ctk.CTkFrame(ust, fg_color=PANEL, corner_radius=8)
        kutu.pack(fill="x", pady=(6, 14))
        return kutu

    def satir(self, kutu, ad, parca, ipucu=None):
        """parca: satırın sağına konacak denetimi üreten fonksiyon."""
        s = ctk.CTkFrame(kutu, fg_color="transparent")
        s.pack(fill="x", padx=16, pady=6)
        ctk.CTkLabel(s, text=ad, font=self.yazi(14), text_color=YAZI).pack(side="left")
        if ipucu:
            ctk.CTkLabel(s, text=ipucu, font=self.yazi(12), text_color=SOLUK).pack(side="left", padx=10)
        parca(s).pack(side="right")

    # --- sayfalar ---
    def panel_sayfasi(self, s):
        s.grid_columnconfigure(0, weight=3)
        s.grid_columnconfigure(1, weight=2)
        s.grid_rowconfigure(1, weight=1)

        ust = ctk.CTkFrame(s, fg_color=PANEL, corner_radius=8)
        ust.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 16))
        ust.grid_columnconfigure(0, weight=1)
        self.durum = ctk.CTkLabel(ust, text="Durduruldu", font=self.yazi(24, True), text_color=YAZI)
        self.durum.grid(row=0, column=0, sticky="w", padx=20, pady=(14, 0))
        self.sayac = ctk.CTkLabel(ust, text="", font=self.yazi(13), text_color=SOLUK)
        self.sayac.grid(row=1, column=0, sticky="w", padx=20, pady=(0, 14))
        self.dugme = ctk.CTkButton(ust, text="Başlat", width=150, height=46, font=self.yazi(17, True), fg_color=ALTIN,
                                   hover_color=ALTIN_KOYU, text_color=ZEMIN, command=self.baslat)
        self.dugme.grid(row=0, column=1, rowspan=2, padx=20)

        liste = ctk.CTkFrame(s, fg_color=PANEL, corner_radius=8)
        liste.grid(row=1, column=0, sticky="nsew", padx=(0, 16))
        ctk.CTkLabel(liste, text="Görevler", font=self.yazi(18, True), text_color=ALTIN).pack(
            anchor="w", padx=16, pady=(12, 4))
        for k, ad, aciklama in GOREVLER:
            r = ctk.CTkFrame(liste, fg_color="transparent")
            r.pack(fill="x", padx=16, pady=2)
            metin = ctk.CTkFrame(r, fg_color="transparent")
            metin.pack(side="left")
            ctk.CTkLabel(metin, text=ad, font=self.yazi(14, True), text_color=YAZI, height=20).pack(anchor="w")
            ctk.CTkLabel(metin, text=aciklama, font=self.yazi(12), text_color=SOLUK, height=18).pack(anchor="w")
            a = self.anahtar(r, f"gorev.{k}")
            a.pack(side="right")
            if k == "auction":
                self.auction_anahtari = a

        sag = ctk.CTkFrame(s, fg_color=PANEL, corner_radius=8)
        sag.grid(row=1, column=1, sticky="nsew")
        ctk.CTkLabel(sag, text="Kayıtlar", font=self.yazi(18, True), text_color=ALTIN).pack(
            anchor="w", padx=16, pady=(12, 4))
        self.gunluk = ctk.CTkTextbox(sag, fg_color=ZEMIN, text_color=YAZI, font=self.yazi(13), wrap="word",
                                     width=200, state="disabled")
        self.gunluk.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.yaz("Arayüz açıldı.")

    def farm_sayfasi(self, s):
        takim = lambda a: lambda u: self.secim(u, f"{a}.takim", TAKIMLAR)
        k = self.bolum(s, "Boş zamanda")
        self.satir(k, "Ne yapsın", lambda u: self.secim(u, "farm.bosta", ["Raid", "Infinite"]),
                   "Nightmare saatte ~143.000, Infinite ~115.000 gem")
        k = self.bolum(s, "Infinite")
        self.satir(k, "Takım", takim("infinite"))
        k = self.bolum(s, "Boss Rush")
        self.satir(k, "Takım", takim("boss_rush"))
        self.satir(k, "Kaçıncı bosstan sonra ödülü al", lambda u: self.secim(
            u, "boss_rush.son", [str(i) for i in range(1, 11)]), "Beast Egg için 10 gerekir")
        k = self.bolum(s, "World Boss")
        self.satir(k, "Takım", takim("world_boss"))
        self.satir(k, "Şu hasara kadar dövüş", lambda u: self.secim(u, "world_boss.hedef", [
            "500K (1 çanta)", "5M (2 çanta)", "25M (3 çanta)", "100M (4 çanta)", "250M (5 çanta)", "Boss ölene kadar"]),
            "Boss ~10 dakikada ölüyor, 25M ~2, 100M ~7 dk sürer")
        k = self.bolum(s, "Guild boss")
        self.satir(k, "Günlük 3 hakkı kullan", lambda u: self.anahtar(u, "guild_boss.acik"))
        self.satir(k, "Takım", takim("guild_boss"))

    def raid_sayfasi(self, s):
        k = self.bolum(s, "Raid", "Birden fazla boss seçersen sırayla döner.")
        for a, ad in RAIDLER:
            self.satir(k, ad, lambda u, a=a: self.anahtar(u, f"raid.{a}"))
        self.satir(k, "Zorluk", lambda u: self.secim(u, "raid.zorluk", ["Normal", "Nightmare", "Abyss"]),
                   "Testte Abyss'te 8 raidin 3'ü kazanıldı")
        self.satir(k, "Takım", lambda u: self.secim(u, "raid.takim", TAKIMLAR))
        self.satir(k, "Başlangıç", lambda u: self.secim(u, "raid.baslangic", SAATLER))
        self.satir(k, "Bitiş", lambda u: self.secim(u, "raid.bitis", SAATLER), "Sonra Infinite'e döner")
        k = self.bolum(s, "Hikâye")
        self.satir(k, "Takım", lambda u: self.secim(u, "hikaye.takim", TAKIMLAR))
        self.satir(k, "Bölümü geçemezse", lambda u: self.secim(u, "hikaye.takilinca", ["Bırak", "Önceki bölümü tekrarla"]))
        k = self.bolum(s, "Kaybedince")
        self.satir(k, "Üst üste kaç kayıpta vazgeçsin", lambda u: self.sayi(u, "genel.kayip"),
                   "Infinite dışındaki bütün savaşlar")

    def elemental_sayfasi(self, s):
        k = self.bolum(s, "Elemental Rush", "Otomatik seçiliyse takımı tier listesinden bot kurar.")
        for a, ad, element in ELEMENTAL:
            self.satir(k, ad, lambda u, a=a: self.secim(u, f"elemental.{a}", ["Kapalı", "Otomatik", "1", "2", "3", "4"]),
                       f"{element} takımı ister")
        self.satir(k, "Elemental Key kullan", lambda u: self.anahtar(u, "elemental.anahtar"),
                   "Günlük 3 hak bitince devam eder")

    def takim_sayfasi(self, s):
        k = self.bolum(s, "Otomatik takım", "Secret varsa en güçlü kahramanlar, yoksa en güçlü team-up kombosu.")
        self.satir(k, "Takımı tier listesine göre kur", lambda u: self.anahtar(u, "takim.oto"))
        self.satir(k, "Ana takımın yeri", lambda u: self.secim(u, "takim.ana", TAKIMLAR[1:]),
                   "Bu numaradaki takım değişebilir")
        self.satir(k, "Elemental takımının yeri", lambda u: self.secim(u, "takim.elemental", TAKIMLAR[1:]),
                   "Her boss için yeniden kurulur")
        try:
            kadro = json.loads(KADRO_DOSYASI.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return
        k = self.bolum(s, "Senin kadronla", f"{len(kadro['kahramanlar'])} kahraman, {kadro['okundu']} tarihinde okundu.")
        ana, kombolar = takim.takim_sec(kadro["kahramanlar"])
        satirlar = [("Ana takım", ana)] + [
            (f"{ad} ({element})", takim.element_takimi(kadro["kahramanlar"], element)) for _, ad, element in ELEMENTAL]
        if kombolar:
            satirlar.insert(1, ("Kombo", kombolar))
        for ad, uyeler in satirlar:
            self.satir(k, ad, lambda u, m=uyeler: ctk.CTkLabel(
                u, text=", ".join(m) or "Yeterli kahraman yok", font=self.yazi(13), text_color=SOLUK,
                wraplength=520, justify="right"))

    def kahraman_sayfasi(self, s):
        k = self.bolum(s, "Seviye atlatma")
        self.satir(k, "Kimler", lambda u: self.secim(u, "kahraman.kim", [
            "Sadece takım", "Uyanmamış Mythic'ler", "Herkes"]))
        self.satir(k, "Hedef seviye", lambda u: self.secim(u, "kahraman.hedef", ["60", "80"]), "Uyandırmak için 60 yeter")
        for a, ad in (("small", "Small"), ("medium", "Medium"), ("large", "Large")):
            self.satir(k, f"{ad} XP Scroll kullan", lambda u, a=a: self.anahtar(u, f"kahraman.{a}"))
        self.satir(k, "Kalsın (Large scroll)", lambda u: self.sayi(u, "kahraman.large_kalsin"))
        k = self.bolum(s, "Uyandırma")
        self.satir(k, "Hazır olanları uyandır", lambda u: self.anahtar(u, "kahraman.uyandir"))
        self.satir(k, "Kahraman başına en fazla gem", lambda u: self.sayi(u, "kahraman.uyandir_gem"))
        self.satir(k, "Mythic madalyası üret", lambda u: self.anahtar(u, "kahraman.madalya"), "Tanesi 650 ore")
        k = self.bolum(s, "Crest")
        self.satir(k, "Takımın crest'ini çevir", lambda u: self.anahtar(u, "harcama.crest"))
        self.satir(k, "Şu kademe gelince dur", lambda u: self.secim(u, "crest.dur", ["Legendary", "Mythic", "Secret"]))
        self.satir(k, "Secret garantisine yaklaşınca dur", lambda u: self.anahtar(u, "crest.pity"))
        self.satir(k, "Kalsın (token)", lambda u: self.sayi(u, "harcama.min_crest"))

    def esya_sayfasi(self, s):
        k = self.bolum(s, "Pet", "Pet satmaz, kilitli petlere dokunmaz.")
        self.satir(k, "Yumurtaları aç", lambda u: self.anahtar(u, "pet.yumurta"))
        self.satir(k, "Aynı petleri birleştir", lambda u: self.anahtar(u, "pet.birlestir"), "Yıldız yükseltir")

    def yemek_sayfasi(self, s):
        k = self.bolum(s, "Hangi yemek", "Aynı anda tek yemek aktif olur, 5 saate kadar birikir.")
        self.satir(k, "Farm yaparken", lambda u: self.secim(u, "yemek.farm", YEMEKLER))
        self.satir(k, "World Boss'ta", lambda u: self.secim(u, "yemek.boss", ["Değiştirme"] + YEMEKLER),
                   "Değişirse kalan süre yanar")
        k = self.bolum(s, "Yenileme")
        self.satir(k, "Kalan süre şunun altına inince ye (dakika)", lambda u: self.sayi(u, "yemek.dakika"))
        self.satir(k, "Çantada bitince pişir", lambda u: self.anahtar(u, "yemek.pisir"))

    def harcama_sayfasi(self, s):
        k = self.bolum(s, "Summon", "Panel'de Harcama kapalıysa bunların hiçbiri çalışmaz.")
        self.satir(k, "Banner", lambda u: self.secim(u, "harcama.banner", ["Standard", "Limited"]),
                   "Standard 100, Limited 1.000 gem")
        self.satir(k, "Günde en fazla gem", lambda u: self.sayi(u, "harcama.gunluk_gem"), "0 ise summon yapmaz")
        self.satir(k, "Hesapta her zaman kalsın", lambda u: self.sayi(u, "harcama.min_gem"))
        self.satir(k, "Garanti Mythic'e az kala dur", lambda u: self.anahtar(u, "harcama.pity_dur"),
                   "Son çekilişi sen yap")
        k = self.bolum(s, "Guild dükkânı")
        self.satir(k, "Token yetince al", lambda u: self.secim(u, "harcama.guild", [
            "Hiçbir şey", "Mythic Token", "Guild Loot Bag", "Pet Egg", "25 Crest Token", "Elemental Key"]))

    def auction_sayfasi(self, s):
        s.grid_columnconfigure(0, weight=1)
        s.grid_rowconfigure(1, weight=1)
        ust = ctk.CTkFrame(s, fg_color="transparent")
        ust.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(4, 8))
        ctk.CTkLabel(ust, text="Auction", font=self.yazi(18, True), text_color=ALTIN).pack(side="left")
        ctk.CTkLabel(ust, text="Fotoğrafa tıkla, fiyatını gir, satışa ekle.", font=self.yazi(13),
                     text_color=SOLUK).pack(side="left", padx=12)
        ctk.CTkButton(ust, text="Eşyaları oyundan oku", width=180, height=32, font=self.yazi(14), fg_color=SATIR,
                      hover_color=PANEL, text_color=YAZI,
                      command=lambda: self.is_parcasi or self.baslat("auction_tara")).pack(side="right")
        self.esya_kutusu = ctk.CTkScrollableFrame(s, fg_color=PANEL, corner_radius=8)
        self.esya_kutusu.grid(row=1, column=0, sticky="nsew", padx=(0, 16))

        sag = ctk.CTkFrame(s, width=330, fg_color="transparent")
        sag.grid(row=1, column=1, sticky="nsew")
        form = ctk.CTkFrame(sag, fg_color=PANEL, corner_radius=8)
        form.pack(fill="x")
        self.secili_esya = None
        self.secili_yazi = ctk.CTkLabel(form, text="Soldan bir eşya seç", font=self.yazi(15, True), text_color=YAZI)
        self.secili_yazi.pack(anchor="w", padx=16, pady=(12, 0))
        self.secili_bilgi = ctk.CTkLabel(form, text="", font=self.yazi(12), text_color=SOLUK, wraplength=290,
                                         justify="left")
        self.secili_bilgi.pack(anchor="w", padx=16)
        self.satis_alani = {}
        for ad, anahtar, ilk in (("Başlangıç fiyatı (gem)", "fiyat", ""), ("İlan başına adet", "adet", "1"),
                                 ("Kaç ilan satılsın", "kez", "1")):
            def kutu(u, anahtar=anahtar, ilk=ilk):
                e = ctk.CTkEntry(u, width=110, height=30, font=self.yazi(14), fg_color=ZEMIN, border_color=SATIR,
                                 text_color=YAZI, justify="right")
                e.insert(0, ilk)
                self.satis_alani[anahtar] = e
                return e
            self.satir(form, ad, kutu)

        def sure(u):
            m = ctk.CTkOptionMenu(u, values=list(SURELER), width=110, height=30, font=self.yazi(14), fg_color=ZEMIN,
                                  button_color=ZEMIN, button_hover_color=PANEL, text_color=YAZI)
            self.satis_alani["sure"] = m
            return m
        self.satir(form, "Süre", sure)
        ctk.CTkButton(form, text="Satışa ekle", height=36, font=self.yazi(15, True), fg_color=ALTIN,
                      hover_color=ALTIN_KOYU, text_color=ZEMIN, command=self.satisa_ekle).pack(
            fill="x", padx=16, pady=(6, 14))

        ctk.CTkLabel(sag, text="Satılacaklar", font=self.yazi(18, True), text_color=ALTIN).pack(
            anchor="w", pady=(12, 4))
        self.satis_kutusu = ctk.CTkScrollableFrame(sag, width=310, height=150, fg_color=PANEL, corner_radius=8)
        self.satis_kutusu.pack(fill="both", expand=True)
        alt = ctk.CTkFrame(sag, fg_color=PANEL, corner_radius=8)
        alt.pack(fill="x", pady=(8, 0))
        self.satir(alt, "Teklif gelmezse kaç kez koysun", lambda u: self.sayi(u, "auction.deneme", 60), "0: sınırsız")
        self.esyalari_goster()
        self.satislari_goster()

    @staticmethod
    def esya_resmi(dosya, boyut):
        try:
            resim = Image.open(ESYA_KLASORU / dosya)
        except FileNotFoundError:
            return None
        return ctk.CTkImage(resim, size=(boyut, boyut))

    def esyalari_goster(self):
        for p in self.esya_kutusu.winfo_children():
            p.destroy()
        self.esya_dugmeleri = {}
        try:
            esyalar = json.loads(ESYA_DOSYASI.read_text(encoding="utf-8"))
        except FileNotFoundError:
            esyalar = []
        if not esyalar:
            ctk.CTkLabel(self.esya_kutusu, text="Henüz eşya yok. Yukarıdan eşyaları oyundan oku.",
                         font=self.yazi(14), text_color=SOLUK).grid(padx=16, pady=16)
        for i, e in enumerate(esyalar):
            d = ctk.CTkButton(self.esya_kutusu, text=e["ad"], image=self.esya_resmi(e["resim"], 72), compound="top",
                              width=104, height=108, font=self.yazi(11), fg_color=SATIR, hover_color=ZEMIN,
                              text_color=YAZI, border_width=2, border_color=SATIR,
                              command=lambda e=e: self.esya_sec(e))
            d._text_label.configure(wraplength=96)
            d.grid(row=i // 4, column=i % 4, padx=4, pady=4, sticky="nsew")
            self.esya_dugmeleri[e["resim"]] = d

    def esya_sec(self, esya):
        self.secili_esya = esya
        for dosya, d in self.esya_dugmeleri.items():
            d.configure(border_color=ALTIN if dosya == esya["resim"] else SATIR)
        self.secili_yazi.configure(text=esya["ad"])
        self.secili_bilgi.configure(text=esya["bilgi"])
        for a in ("fiyat", "adet", "kez"):  # önceki eşyanın fiyatı buna geçmesin
            self.satis_alani[a].delete(0, "end")
            self.satis_alani[a].insert(0, "" if a == "fiyat" else "1")

    def satisa_ekle(self):
        if not self.secili_esya:
            return
        kayit = {**self.secili_esya, "id": f"{datetime.now():%Y%m%d%H%M%S%f}", "sure": self.satis_alani["sure"].get()}
        for a in ("fiyat", "adet", "kez"):
            metin = self.satis_alani[a].get().replace(".", "").strip()
            gecerli = metin.isdecimal() and int(metin) > 0 and (a != "adet" or metin == "1" or kayit["cok"])
            self.satis_alani[a].configure(border_color=SATIR if gecerli else KIRMIZI)
            if not gecerli:
                return
            kayit[a] = int(metin)
        self.kaydet("auction.liste", [*self.ayar["auction.liste"], kayit])
        self.kaydet("gorev.auction", True)
        self.auction_anahtari.select()
        self.satislari_goster()

    def satislari_goster(self):
        for p in self.satis_kutusu.winfo_children():
            p.destroy()
        try:
            durum = json.loads(DURUM_DOSYASI.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            durum = {}
        for k in self.ayar["auction.liste"]:
            satilan, donen = durum.get("auction_sayac", {}).get(k["id"], [0, 0])
            r = ctk.CTkFrame(self.satis_kutusu, fg_color=SATIR, corner_radius=6)
            r.pack(fill="x", pady=3)
            ctk.CTkLabel(r, text="", image=self.esya_resmi(k["resim"], 40)).pack(side="left", padx=8, pady=6)
            metin = ctk.CTkFrame(r, fg_color="transparent")
            metin.pack(side="left")
            ctk.CTkLabel(metin, text=k["ad"] + (f" x{k['adet']}" if k["adet"] > 1 else ""), font=self.yazi(13, True),
                         text_color=YAZI, height=18).pack(anchor="w")
            simdi = ("satıldı" if satilan >= k["kez"] else "şu an satışta" if durum.get("auction_aktif") == k["id"]
                     else "çantada bulunamadı" if durum.get("auction_yok", {}).get(k["id"], 0) >= 3
                     else f"{satilan}/{k['kez']} satıldı" + (f", {donen} kez döndü" if donen else ""))
            fiyat = f"{k['fiyat']:,}".replace(",", ".")
            ctk.CTkLabel(metin, text=f"{fiyat} gem, {k['sure']}, {simdi}", font=self.yazi(12),
                         text_color=YESIL if satilan >= k["kez"] else SOLUK, height=16).pack(anchor="w")
            ctk.CTkButton(r, text="Sil", width=40, height=26, font=self.yazi(12), fg_color=ZEMIN, hover_color=KIRMIZI,
                          text_color=YAZI, command=lambda i=k["id"]: self.satistan_sil(i)).pack(side="right", padx=8)

    def satistan_sil(self, kimlik):
        self.kaydet("auction.liste", [k for k in self.ayar["auction.liste"] if k["id"] != kimlik])
        self.satislari_goster()

    def odul_sayfasi(self, s):
        k = self.bolum(s, "Otomatik topla", "Panel'de Günlük ödüller açıkken çalışır.")
        for a, ad in (("giris", "Giriş ödülü"), ("gorev", "Günlük görevler"), ("basarim", "Başarımlar"),
                      ("checkin", "Guild check-in"), ("guild_gorev", "Guild görevleri ve hedefleri"),
                      ("ucretsiz", "Ücretsiz x10 summon")):
            self.satir(k, ad, lambda u, a=a: self.anahtar(u, f"odul.{a}"))
        self.satir(k, "Mythic garantisi yakınsa ücretsizi çekme", lambda u: self.anahtar(u, "odul.ucretsiz_pity"),
                   "Mythic çıkarsa sayaç sıfırlanır")
        self.satir(k, "World Boss ve guild çantalarını aç", lambda u: self.anahtar(u, "odul.canta"),
                   "Açılmamışı takaslanabilir")
        k = self.bolum(s, "Kodlar")
        self.satir(k, "Denenecek kodlar", lambda u: self.metin(u, "odul.kodlar", "KOD1, KOD2"))

    def guvenlik_sayfasi(self, s):
        k = self.bolum(s, "Kontrol", "Bot Robux isteyen hiçbir butona basmayacak.")
        self.satir(k, "Durdurma tuşu", lambda u: self.secim(u, "guvenlik.tus", ["F6", "F7", "F8", "F9", "F10"]))
        self.satir(k, "Oyun donarsa yeniden aç", lambda u: self.anahtar(u, "guvenlik.donma"))
        self.satir(k, "Bağlantı koparsa yeniden gir", lambda u: self.anahtar(u, "guvenlik.kopma"))
        self.satir(k, "Düello ve takas isteklerini reddet", lambda u: self.anahtar(u, "guvenlik.istek"))
        k = self.bolum(s, "Discord bildirimi")
        self.satir(k, "Webhook adresi", lambda u: self.metin(u, "bildirim.webhook", "Boşsa bildirim göndermez"))
        self.satir(k, "Bot takılınca", lambda u: self.anahtar(u, "bildirim.takilma"))

    # --- davranış ---
    def yaz(self, metin):
        self.gunluk.configure(state="normal")
        self.gunluk.insert("end", f"{datetime.now():%H:%M}  {metin}\n")
        self.gunluk.see("end")
        self.gunluk.configure(state="disabled")

    def baslat(self, tek=None):
        if self.is_parcasi:
            self.dur_istendi.set()
            return
        self.dur_istendi.clear()
        tus = 0x6F + int(self.ayar["guvenlik.tus"][1:])
        ctypes.windll.user32.GetAsyncKeyState(tus)  # önceki basışı unut
        dur = lambda: self.dur_istendi.is_set() or ctypes.windll.user32.GetAsyncKeyState(tus) != 0
        self.is_parcasi = threading.Thread(target=Bot(self.ayar, self.kayitlar.put, dur).calis, args=(tek,),
                                           daemon=True)
        self.is_parcasi.start()
        self.yaz(f"Başladı. Durdurmak için {self.ayar['guvenlik.tus']}.")
        self.durum.configure(text="Çalışıyor", text_color=YESIL)
        self.dugme.configure(text="Durdur")
        self.iconify()  # pencere oyunun üstünü kapatmasın
        self.botu_izle()

    def botu_izle(self):
        yeni = not self.kayitlar.empty()
        while not self.kayitlar.empty():
            self.yaz(self.kayitlar.get())
        if yeni:
            self.satislari_goster()
        if self.is_parcasi.is_alive():
            self.after(300, self.botu_izle)
            return
        self.is_parcasi = None
        self.durum.configure(text="Durduruldu", text_color=YAZI)
        self.dugme.configure(text="Başlat")
        self.esyalari_goster()
        self.deiconify()

    def ustte_uygula(self):
        self.attributes("-topmost", self.ayar["genel.ustte"])

    def sayaci_guncelle(self):
        self.sayac.configure(text=f"Günlük sıfırlamaya {gunluk_sifirlamaya_kalan()} var")
        self.after(20000, self.sayaci_guncelle)


if __name__ == "__main__":
    Arayuz().mainloop()
