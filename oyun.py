"""Raid Botu - yasko tarafından yapıldı.

Oyun penceresi: ekranı okur, yazıyı bulur, güvenli tıklar.

Butonlar koordinatla değil üzerlerindeki yazıyla bulunur. Robux isteyen hiçbir butona basılmaz.
"""
import asyncio
import ctypes
import re
import time
from ctypes import wintypes
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

import cv2
import numpy as np
from PIL import ImageGrab
from winrt.windows.globalization import Language
from winrt.windows.graphics.imaging import BitmapPixelFormat, SoftwareBitmap
from winrt.windows.media.ocr import OcrEngine
from winrt.windows.storage.streams import DataWriter

u = ctypes.WinDLL("user32", use_last_error=True)
u.SetProcessDPIAware()
u.WindowFromPoint.argtypes, u.WindowFromPoint.restype = [wintypes.POINT], wintypes.HWND
u.GetAncestor.argtypes, u.GetAncestor.restype = [wintypes.HWND, wintypes.UINT], wintypes.HWND

# Bu yazıların bulunduğu butona asla basılmaz (gerçek para).
YASAK = ("REVIVE", "ROBUX", "R$", "PAID", "RESET ATTEMPTS", "BUY", "PURCHASE", "INSTANT CREST", "SHOP")


BOYUT = (1841, 1057)  # oyunun iç alanı, 1920x1080 ekranda ölçüldü


class Durdur(Exception):
    """Kullanıcı botu durdurdu."""


class Takildi(Exception):
    """Beklenen ekran gelmedi."""


@dataclass
class Yazi:
    metin: str
    x: int
    y: int
    g: int
    h: int

    @property
    def orta(self):
        return self.x + self.g // 2, self.y + self.h // 2


def sade(metin):
    """Okuyucu O/0/Q ve I/1/L'yi karıştırıyor, boşlukları da bölüyor; hepsini eşitler."""
    metin = metin.upper().replace("0", "O").replace("Q", "O").replace("1", "I").replace("L", "I").replace("|", "I")
    return re.sub(r"[^A-Z2-9]", "", metin)


def sayilar(metin):
    """Yazıdaki sayılar. Okuyucu 0'ı O, 1'i I/L, 8'i S okuyor, binlik virgülünden sonra boşluk koyuyor."""
    metin = metin.upper().translate(str.maketrans("OQILS", "00118"))
    return [int(re.sub(r"\D", "", s)) for s in re.findall(r"\d{1,3}(?:[.,] ?\d{3})+|\d+", metin)]


class _MouseInput(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.c_size_t)]


class _Input(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("mi", _MouseInput)]


def _fare(bayrak, x=0, y=0, veri=0):
    if bayrak & 0x8000:
        x = round(x * 65535 / (u.GetSystemMetrics(0) - 1))
        y = round(y * 65535 / (u.GetSystemMetrics(1) - 1))
    girdi = _Input(0, _MouseInput(x, y, veri & 0xFFFFFFFF, bayrak, 0, 0))
    u.SendInput(1, ctypes.byref(girdi), ctypes.sizeof(girdi))


class _SonGirdi(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def bosta_sn():
    g = _SonGirdi(ctypes.sizeof(_SonGirdi))
    u.GetLastInputInfo(ctypes.byref(g))
    return ((ctypes.windll.kernel32.GetTickCount() - g.dwTime) & 0xFFFFFFFF) / 1000


class Oyun:
    def __init__(self, yaz=print, dur=lambda: False):
        self.yaz, self.dur = yaz, dur
        self.okuyucu = OcrEngine.try_create_from_language(Language("en-US"))
        self.son_fare = None
        self.basladi = False

    # --- pencere ---
    def pencere(self):
        h = u.FindWindowW("WINDOWSCLIENT", "Roblox") or u.FindWindowW(None, "Roblox")
        if not h:
            raise Takildi("Roblox açık değil")
        return h

    def alan(self):
        h, r, p = self.pencere(), wintypes.RECT(), wintypes.POINT(0, 0)
        u.GetClientRect(h, ctypes.byref(r))
        u.ClientToScreen(h, ctypes.byref(p))
        return p.x, p.y, r.right, r.bottom

    def one_al(self):
        h = self.pencere()
        if u.GetForegroundWindow() == h:
            self.basladi = True
            return
        if self.basladi:  # kullanıcı başka pencereye geçmiş: 1 dakika boşta kalınca geri al
            self.yaz("Başka pencere açtın. 1 dakika boşta kalınca devam ederim.")
            while bosta_sn() < 60 and u.GetForegroundWindow() != h:
                self.bekle(1)
            self.son_fare = None
        if u.IsIconic(h):
            u.ShowWindow(h, 9)
        u.keybd_event(0x12, 0, 0, 0)  # Alt: Windows başka türlü odağı vermiyor
        u.SetForegroundWindow(h)
        u.keybd_event(0x12, 0, 2, 0)
        self.bekle(0.5)
        if u.GetForegroundWindow() != h:
            raise Takildi("Roblox öne alınamadı")

    def ustundeki(self):
        """Oyunun menü alanını kapatan başka pencerenin adı; yoksa None."""
        h = self.pencere()
        px, py, g, y = self.alan()
        for i in range(1, 9):
            for j in range(1, 8):
                w = u.WindowFromPoint(wintypes.POINT(px + g * (i + 1) // 11, py + y * j // 8))
                kok = u.GetAncestor(w, 2)
                if kok and kok != h:
                    ad = ctypes.create_unicode_buffer(80)
                    u.GetWindowTextW(kok, ad, 80)
                    return ad.value or "adsız"
        return None

    def ustu_bosalsin(self):
        """Üstte pencere varken okunan ekran yanlış karar verdirir; kalkana kadar bekler."""
        ad = self.ustundeki()
        if not ad:
            return
        self.yaz(f"'{ad[:40]}' penceresi oyunun üstünde. Çekilince devam ederim.")
        while self.ustundeki():
            self.bekle(1)
            self.one_al()

    def boyut_kontrol(self):
        """Basılacak yerler BOYUT'a göre ölçüldü, başka boyutta yanlış düğmeye basılır. Pencereyi o boyuta getirir."""
        if self.alan()[2:] == BOYUT:
            return
        h = self.pencere()
        u.ShowWindow(h, 3)  # ekranı kaplat
        self.bekle(1)
        if self.alan()[2:] != BOYUT:
            u.ShowWindow(h, 9)
            self.bekle(0.5)
            r = wintypes.RECT()
            u.GetWindowRect(h, ctypes.byref(r))
            x, y, g, b = self.alan()  # oyun alanı ekranın sol üstüne gelsin, başlık çubuğu dışarıda kalsın
            u.SetWindowPos(h, 0, r.left - x, r.top - y, r.right - r.left - g + BOYUT[0],
                           r.bottom - r.top - b + BOYUT[1], 0x0014)
            self.bekle(1)
        g, b = self.alan()[2:]
        if (g, b) != BOYUT:
            raise Takildi(f"oyun penceresi {g}x{b}, {BOYUT[0]}x{BOYUT[1]} yapılamadı (README'deki Ekran bölümüne bak)")

    def bekle(self, sn):
        bitis = time.time() + sn
        while True:
            if self.dur():
                raise Durdur
            kalan = bitis - time.time()
            if kalan <= 0:
                return
            time.sleep(min(kalan, 0.1))

    def resim_sakla(self):
        """Takıldığı andaki ekran; sonradan bakıp düzeltmek için. Yalnızca oyun penceresi, üstüne yazar."""
        try:
            self.kare().convert("RGB").save(Path(__file__).with_name("son_takilma.jpg"), quality=80)
        except Takildi:
            pass

    # --- okuma ---
    def kare(self):
        self.one_al()
        self.ustu_bosalsin()
        self.boyut_kontrol()
        x, y, g, h = self.alan()
        return ImageGrab.grab((x, y, x + g, y + h))

    def oku(self, kare=None, olcek=1.0):
        """Ekrandaki kelimeleri döndürür."""
        kare = kare or self.kare()
        if olcek != 1:
            kare = kare.resize((int(kare.width * olcek), int(kare.height * olcek)))
        a = np.asarray(kare.convert("RGBA"))[:, :, [2, 1, 0, 3]]
        yazici = DataWriter()
        yazici.write_bytes(a.tobytes())
        bmp = SoftwareBitmap.create_copy_from_buffer(
            yazici.detach_buffer(), BitmapPixelFormat.BGRA8, kare.width, kare.height)

        async def tani():
            return await self.okuyucu.recognize_async(bmp)
        kelimeler = []
        for satir in asyncio.run(tani()).lines:
            for k in satir.words:
                r = k.bounding_rect
                kelimeler.append(Yazi(k.text, *(int(v / olcek) for v in (r.x, r.y, r.width, r.height))))
        return kelimeler

    def ara(self, aranan, bolge=None, kare=None):
        """Yazıyı arar; okunmazsa aynı kareyi küçültüp büyüterek tekrar dener. (yer, kelimeler)"""
        kare = kare or self.kare()
        for olcek in (1, 0.7, 1.4, 0.5):
            kelimeler = self.oku(kare, olcek)
            yer = self.bul(kelimeler, aranan, bolge)
            if yer:
                return yer, kelimeler
        return None, kelimeler

    @staticmethod
    def satirlar(kelimeler):
        """Yan yana duran kelimeleri tek yazı yapar."""
        sonuc = []
        for k in sorted(kelimeler, key=lambda k: k.x):
            for s in sonuc:
                if abs(s.orta[1] - k.orta[1]) < 12 and -5 <= k.x - (s.x + s.g) < 60:
                    ust, alt = min(s.y, k.y), max(s.y + s.h, k.y + k.h)
                    s.metin += " " + k.metin
                    s.g, s.y, s.h = k.x + k.g - s.x, ust, alt - ust
                    break
            else:
                sonuc.append(Yazi(k.metin, k.x, k.y, k.g, k.h))
        return sonuc

    @classmethod
    def bul(cls, kelimeler, aranan, bolge=None):
        """aranan yazının ekrandaki yeri; bolge = (x0, y0, x1, y1) piksel."""
        hedef, en_iyi = sade(aranan), (0.84, None)
        for s in cls.satirlar(kelimeler):
            if bolge and not (bolge[0] <= s.orta[0] <= bolge[2] and bolge[1] <= s.orta[1] <= bolge[3]):
                continue
            metin = sade(s.metin)
            if hedef in metin and len(metin) <= len(hedef) * 1.5 + 2:
                oran = 1 - (len(metin) - len(hedef)) / 100
            else:
                oran = SequenceMatcher(None, hedef, metin).ratio()
            if oran > en_iyi[0]:
                en_iyi = (oran, s)
        return en_iyi[1]

    @classmethod
    def var(cls, kelimeler, aranan):
        """Yazı ekranda herhangi bir yerde, daha uzun bir satırın içinde de olabilir."""
        hedef = sade(aranan)
        return any(hedef in sade(s.metin) for s in cls.satirlar(kelimeler)) or cls.bul(kelimeler, aranan) is not None

    # --- fare ---
    def _konum(self):
        p = wintypes.POINT()
        u.GetCursorPos(ctypes.byref(p))
        return p.x, p.y

    def _kullanici_oynatti(self):
        x, y = self._konum()
        return self.son_fare and abs(x - self.son_fare[0]) + abs(y - self.son_fare[1]) > 6

    def kullaniciyi_bekle(self):
        """Fareyi bot değil kullanıcı oynattıysa, 8 saniye hareketsiz kalana kadar bekler."""
        if not self._kullanici_oynatti():
            return
        self.yaz("Fareyi sen kullanıyorsun, bekliyorum.")
        yer, zaman = self._konum(), time.time()
        while time.time() - zaman < 8:
            self.bekle(0.3)
            if self._konum() != yer:
                yer, zaman = self._konum(), time.time()
        self.son_fare = None

    def git(self, x, y):
        """Pencere içi noktaya iki adımda yaklaşır; oyun ani sıçramada tıkı kaçırıyor."""
        self.kullaniciyi_bekle()
        self.one_al()
        px, py, _, _ = self.alan()
        for dx, dy, ara in ((-12, -8, 0.15), (-2, -1, 0.1), (0, 0, 0.35)):
            hedef = px + x + dx, py + y + dy
            _fare(0x8001 | 0x4000, *hedef)
            self.son_fare = hedef
            self.bekle(ara)
            if self._kullanici_oynatti():
                return self.git(x, y)

    def yazi(self, bolge, olcek=2):
        """Küçük bir alanı büyüterek okur; sayılar için daha güvenilir."""
        satirlar = self.satirlar(self.oku(self.kare().crop(bolge), olcek))
        return " ".join(s.metin for s in sorted(satirlar, key=lambda s: (s.y // 15, s.x)))

    def tikla_yazi(self, aranan, bolge=None):
        """Yazıyı bulur, üstüne gider, yazı hâlâ oradaysa basar. Bastıysa True."""
        y, _ = self.ara(aranan, bolge)
        if not y:
            return False
        self.git(*y.orta)
        kare = self.kare()
        simdi, kelimeler = self.ara(aranan, bolge, kare)
        if not simdi or abs(simdi.orta[0] - y.orta[0]) + abs(simdi.orta[1] - y.orta[1]) > 30:
            return False
        if self.para_butonu(kelimeler, simdi):
            self.yaz(f"'{aranan}' para butonuna denk geliyor, basmadım.")
            return False
        # Okuma ~0,2 sn sürüyor; bu arada üstüne pencere açıldıysa basma.
        kutu = (simdi.x, simdi.y, simdi.x + simdi.g, simdi.y + simdi.h)
        once = np.asarray(kare.crop(kutu), dtype=int)
        sonra = np.asarray(self.kare().crop(kutu), dtype=int)
        if np.abs(once - sonra).mean() > 25 or self._kullanici_oynatti():
            return False
        _fare(0x0002)
        time.sleep(0.07)
        _fare(0x0004)
        return True

    @staticmethod
    def carpi(kare):
        """Açık menünün sağ üstündeki kırmızı X düğmesi; arkada kalıp kararmış olanları saymaz."""
        a = np.asarray(kare.convert("RGB"), dtype=int)
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        maske = ((r > 180) & (g < 85) & (b < 100)).astype(np.uint8)
        maske[:, :kare.width // 2] = 0
        maske[kare.height * 3 // 10:] = 0
        maske = cv2.morphologyEx(maske, cv2.MORPH_OPEN, np.ones((11, 11), np.uint8))  # ince kırmızı çerçeve X'e yapışmasın
        _, _, kutular, _ = cv2.connectedComponentsWithStats(maske)
        birim = kare.height / 1057
        for x, y, g, h, alan in kutular[1:]:
            if 55 * birim < g < 95 * birim and 50 * birim < h < 95 * birim and alan > g * h * 0.5:
                return x + g // 2, y + h // 2
        return None

    def menuleri_kapat(self):
        for _ in range(8):
            kare = self.kare()
            yer = self.carpi(kare)
            if not yer or self.var(self.oku(kare), "TEAM FELL"):
                return
            self.git(*yer)
            if self.carpi(self.kare()):
                _fare(0x0002)
                time.sleep(0.07)
                _fare(0x0004)
            self.bekle(1)
        raise Takildi("menü kapanmadı")

    def nokta(self, x, y):
        """OYUN_NOTLARI.md'deki 1456x819 koordinatını pencere içi piksele çevirir."""
        _, _, g, h = self.alan()
        return round(x * 1.3187 / 1841 * g), round((y * 1.3187 - 23) / 1057 * h)

    def tikla_nokta(self, x, y):
        """Üzerinde yazı olmayan düğmeler (ok, X, takım numarası) için."""
        return self.tikla_piksel(*self.nokta(x, y))

    def tikla_piksel(self, x, y, izin=None):
        self.git(x, y)
        if self.para_butonu(self.oku(), Yazi("", x - 10, y - 10, 20, 20), izin) or self._kullanici_oynatti():
            return False
        _fare(0x0002)
        time.sleep(0.07)
        _fare(0x0004)
        self.bekle(1.2)
        return True

    @staticmethod
    def tik():
        """Farenin durduğu yere basar; düğmenin doğru olduğunu çağıran kontrol eder."""
        _fare(0x0002)
        time.sleep(0.07)
        _fare(0x0004)

    def tekerlek(self, x, y, adim):
        """Fareyi listenin üstüne götürüp kaydırır; adim eksiyse aşağı."""
        self.git(x, y)
        for _ in range(abs(adim)):
            _fare(0x0800, veri=120 if adim > 0 else -120)
            self.bekle(0.12)
        self.bekle(0.8)

    def yesil(self, x, y):
        """Noktadaki düğme yeşil (basılabilir) mi?"""
        r, g, b = self._renkler(x, y)
        return ((g > r * 1.4) & (g > b * 1.2) & (g > 110)).mean() > 0.35

    def sari(self, x, y):
        r, g, b = self._renkler(x, y)
        return ((r > 180) & (g > 120) & (b < 110)).mean() > 0.35

    def _renkler(self, x, y):
        return np.asarray(self.kare().crop((x - 55, y - 18, x + 55, y + 18)).convert("RGB"), dtype=int).T

    def surukle(self, x0, y0, x1, y1):
        self.git(x0, y0)
        self.bekle(0.5)  # beklemeden sürüklenirse takım slotları karışıyor
        _fare(0x0002)
        try:
            px, py, _, _ = self.alan()
            for i in range(1, 13):
                hedef = px + x0 + (x1 - x0) * i // 12, py + y0 + (y1 - y0) * i // 12
                _fare(0x8001 | 0x4000, *hedef)
                self.son_fare = hedef
                self.bekle(0.04)
            self.bekle(0.3)
        finally:
            _fare(0x0004)
        self.bekle(1.2)

    def klavye(self, metin):
        """Seçili yazı kutusunu boşaltıp metni yazar."""
        for tarama, bayrak in [(0x0E, 0x8)] * 35 + [(0x53, 0x9)] * 35:  # Backspace, Delete; Roblox tarama kodu istiyor
            for birak in (0, 0x2):
                girdi = _Input(1, _MouseInput(tarama << 16, bayrak | birak, 0, 0, 0, 0))
                u.SendInput(1, ctypes.byref(girdi), ctypes.sizeof(girdi))
                time.sleep(0.008)
        for harf in metin:
            for bayrak in (0x0004, 0x0006):  # unicode bas, bırak
                girdi = _Input(1, _MouseInput(ord(harf) << 16, bayrak, 0, 0, 0, 0))
                u.SendInput(1, ctypes.byref(girdi), ctypes.sizeof(girdi))
            self.bekle(0.05)

    def yesil_dugmeler(self, bolge, en=(90, 420), boy=(32, 80)):
        """Bölgedeki yeşil düğmelerin ortaları, yukarıdan aşağı. İlerleme çubukları ince olduğu için girmez."""
        a = np.asarray(self.kare().crop(bolge).convert("RGB"), dtype=int)
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        maske = ((g > r * 1.4) & (g > b * 1.2) & (g > 110)).astype(np.uint8)
        _, _, kutular, _ = cv2.connectedComponentsWithStats(maske)
        return sorted(((bolge[0] + x + w // 2, bolge[1] + y + h // 2) for x, y, w, h, alan in kutular[1:]
                       if en[0] < w < en[1] and boy[0] < h < boy[1] and alan > w * h * 0.5), key=lambda n: n[1])

    @classmethod
    def para_butonu(cls, kelimeler, yer, izin=None):
        """Basılacak yazının kendisi veya aynı butondaki komşusu para istiyorsa True."""
        for s in cls.satirlar(kelimeler):
            yakin = abs(s.orta[1] - yer.orta[1]) < 30 and s.x < yer.x + yer.g + 60 and s.x + s.g > yer.x - 60
            if yakin and any(y in s.metin.upper() for y in YASAK if y != izin):
                return True
        return False

    def bas(self, aranan, beklenen=None, bolge=None, deneme=4):
        """Yazıya basar, beklenen yazılardan biri gelene kadar en çok `deneme` kez tekrarlar."""
        for _ in range(deneme):
            basti = self.tikla_yazi(aranan, bolge)
            self.bekle(1.2 if basti else 0.8)
            if basti and beklenen is None:
                return
            if beklenen and self.gelene_kadar(beklenen, 2.5):
                return
        raise Takildi(f"'{aranan}' çalışmadı")

    def gelene_kadar(self, yazilar, sn):
        """Yazılardan biri görünene kadar bekler, görüneni döndürür; gelmezse None."""
        yazilar = [yazilar] if isinstance(yazilar, str) else yazilar
        bitis = time.time() + sn
        while True:
            kelimeler = self.oku()
            for y in yazilar:
                if self.var(kelimeler, y):
                    return y
            if time.time() > bitis:
                return None
            self.bekle(0.4)
