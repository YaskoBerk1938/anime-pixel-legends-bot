# Raid Botu — Anime Pixel Legends

**yasko** tarafından yapıldı.

Roblox'taki Anime Pixel Legends için Windows botu. Ekranı okur, fareyle basar. Oyunun dosyalarına veya belleğine dokunmaz.

*English: a Windows bot for the Roblox game Anime Pixel Legends, made by yasko. It reads the screen with OCR and clicks with the mouse. The interface is in Turkish.*

![Panel](resim/panel.png)

## Neler yapıyor

Çalıştığı canlı oyunda görülenler:

- Raid ve Infinite farmı, Boss Rush, World Boss
- Yemek yeme ve pişirme
- Tier listesine göre takım kurma
- Kahraman seviyesi atlatma, kopyası birikenlere APPLY +1
- Yumurta açma
- Auction House: fotoğraftan eşya seçersin, satışa koyar, satılmazsa geri alıp yeniden koyar

Yazıldı ama baştan sona denenmedi, açarsan ilk seferinde başında dur:

- Elemental Rush, hikâye, guild boss
- Günlük ödüllerin bir kısmı, kod girme
- Uyandırma, crest çevirme, summon, guild dükkânı, pet birleştirme
- Oyun donunca veya bağlantı kopunca yeniden girme

## Kurulum

1. [Python 3.12](https://www.python.org/downloads/) kur.
2. Bu sayfada **Code > Download ZIP** ile indir, klasöre çıkar.
3. Klasörde PowerShell aç ve sırayla çalıştır:

   ```powershell
   py -3.12 -m venv .venv
   ```

   ```powershell
   .venv\Scripts\python -m pip install -r requirements.txt
   ```

4. `Baslat.bat` dosyasına çift tıkla.

Yazıları okuyabilmesi için Windows'ta **English (United States)** dil paketi kurulu olmalı.

## Ekran

1920x1080 çözünürlük ve %100 ölçekte yapıldı. Bot oyun penceresini 1841x1057 boyutuna kendisi getirir, getiremezse durur.
Görev çubuğun alttaysa otomatik gizlemeyi aç, yoksa oyunun altını kapatır.

## Kullanım

- Oyunu aç, botta istediğin görevleri aç, **Başlat**'a bas. Durdurmak için **F8**.
- Bot çalışırken fareyi kullanır. Sen oynatırsan bekler.
- Auction için önce **Auction > Eşyaları oyundan oku**. İlan ücreti satılmasa da geri gelmez.
- Ayarların ve kadron yalnızca kendi bilgisayarında durur.

## Uyarı

- Robux isteyen düğmelere basmamak için kontrolü var, ama hesabından sen sorumlusun.
- Oyundaki gem, scroll ve kopyaları harcayan görevler var. Sınırlarını ayarlardan koy.
- Kullanmadan önce oyunun makro kuralına bak. Bu proje Roblox'un veya oyunun resmi bir ürünü değildir.

## Geliştirmek isteyene

| Dosya | İş |
|---|---|
| `arayuz.py` | Pencere ve ayarlar |
| `bot.py` | Görev sırası, raid, Boss Rush, World Boss |
| `gorevler.py` | Yemek, ödüller, kahraman, pet, summon, elemental, hikâye |
| `auction.py` | Auction House |
| `oyun.py` | Ekran okuma ve fare |
| `takim.py` | Tier listesi ve takım seçimi |
| `OYUN_NOTLARI.md` | Oyunda ölçülenler, koordinatlar |

## Lisans

[MIT](LICENSE) © 2026 yasko. Kullanabilir, değiştirebilir, paylaşabilirsin; yasko adını ve lisansı silme.
