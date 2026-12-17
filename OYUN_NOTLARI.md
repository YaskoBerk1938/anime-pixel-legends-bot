# Oyun notları (bot motoru için)

Hazırlayan: yasko

16.12.2026 14:22–15:13 arasında canlı oyunda denenerek yazıldı. Koordinatlar 1456x819 çerçevesinde
(ekranda 1920x1080; gerçek piksel = x 1,319). Takım gücü testte 324.880.
"Görülmedi" yazanlar denenmedi, tahmine göre kod yazma.

## Asla basılmayacak yerler (gerçek para)
| Ekran | Buton | Konum |
|---|---|---|
| Raid kaybı "YOUR TEAM FELL!" | **REVIVE R$ 49** (yeşil, en büyük buton) | (698,522) |
| Guild > Boss | RESET ATTEMPTS R$ 100, Fight'ın hemen yanında | (736,563) |
| Summon | PAID x10 (kırmızı gem) | (1000,675) |
| Crests > Auto > Instant Crest Roll | GET INSTANT CREST ROLL | (698,583) |
| Sol menü | SHOP | (54,687) |

**Tuzak:** raid sonuç ekranındaki LEAVE (850,548) ile REVIVE R$ aynı noktaya denk geliyor.
Önce pencere başlığını oku, sonra bas. Renge göre ("yeşile bas") karar verme.

**Daha büyük tuzak:** Raid kaybı penceresi **açık menünün üstüne** de geliyor. REVIVE alanı x 390–1005, y 488–558.
LEVEL UP (510,522), LEAVE (850,548) ve STOP AUTO (545,548) bu alanın içinde.
Kural: raid sürerken bu alana hiç tıklama. Menü işinden önce raidden çık veya Auto Raid'i dövüş ekranındaki (473,202) düğmeden kapat (düğme denenmedi).

## Genel tıklama kuralları
- Hedefin 6 px yanına git, 0,4 sn bekle, hedefe tıkla, 1,5 sn bekle, ekranı doğrula.
  Öncesinde hareket olmayan tık bazen boşa gidiyor (World Boss'ta bir çanta kaybettirdi).
- Tık bazen bir **önceki** butona gidiyor (X'e basıldı, sıralama değişti) ya da hiç işlemiyor. Sebebi kesin değil; o sırada fareyi
  kullanıcı da oynatmış olabilir. Hedefe iki adımda yaklaşıp 0,8 sn beklemek işe yaradı. Her tıktan sonra ekranı doğrula, en çok 3 kez dene.
- Fare, botun bıraktığı yerde değilse kullanıcı oynatıyordur: tıklama, dur ve bekle.
- Liste kaydırmadan önce fareyi listenin üstünde oynat.
- Ödül alınca liste **başa sarıyor**; her almadan sonra yeniden kaydır ve yeniden oku.
- Sekme/menüdeki kırmızı nokta veya "!" = alınacak bir şey var.
- Başarılı işlem sarı/yeşil, başarısız işlem kırmızı yazı veriyor (ekranın altında, ~3 sn).

## Kârlılık (3x hız, Taiyaki açık, friends +%5)
| Mod | Ölçüm | Saatlik gem |
|---|---|---|
| Raid Nightmare, yeni gear, botla | 3 dakikada 13 raid, 0 kayıp (kısa örnek) | ~170.000 |
| **Raid Nightmare (Twin Devils)** | 47 dakikada +112.470 gem (15:14–16:01) | **~143.000** |
| Infinite | önceki ölçüm | ~115.000–120.000 |
| Raid Abyss (Twin Devils) | 8 denemede 3 galibiyet, 1.725 gem | ~70.000 |
| Boss Rush | saatte 1 kez, 8.798 gem + Beast Egg | ek gelir |

## Infinite
- Ölünce "DEFEATED - BACK TO WAVE 1", ~3 sn sonra kendisi başlıyor. Yapacak iş yok.
- Raid, hikâye, World Boss veya Boss Rush'a girince dalga **saklanıyor**, çıkınca oradan sürüyor.

## Raid
- Kazanma: "RAID CLEARED!", STOP AUTO (545,637), LEAVE (850,637), 5 sn sonra yenisi.
- Kaybetme: "YOUR TEAM FELL!" 8 sn > "THE RAID FAILED..." 5 sn (STOP AUTO (545,548), LEAVE (850,548)) > tekrar.
  Ödül yok, yalnızca ~50 gem. Auto Raid **sonsuza kadar** kaybetmeye devam eder; kaybı bot saymalı.
- 3.096 güçle Nightmare: takım ~3 sn'de ölüyor, bir kayıp turu ~17 sn (8 + 5 + dövüş).
- Kayıp penceresinin X'i (1013,188) iki denemede de kapatmadı. TRY AGAIN (538,608), GIVE UP (856,612).
- Pencere açıkken arkadaki menü tıklanamıyor. İki pencere arasında ~8 sn boşluk var; tık kaybolabilir, doğrulayıp tekrarla.
- Raid sırasında takım değişirse yeni takım **bir sonraki raidde** giriyor, süren raid eskisiyle bitiyor.
- Güvenli çıkış: dövüş sürerken LEAVE RAID (242,202), 1 sn içinde ikinci tık ("TAP AGAIN (NO DROP)").
- Zorluk son seçilende kalıyor ama ilk açılışta Normal görüldü: yazıyı oku, öyle ilerle.
- "POWER TARGET MET" yazması kazanacağın anlamına gelmiyor (Abyss'te 5 kayıp).
- Raid içindeyken World Boss sayacı **görünmüyor**.

## World Boss
- 03:00, 09:00, 15:00, 21:00. "1 saat kalır" yazsa da sunucular ~10 dakikada öldürdü (15:00 > 15:10).
- Bir dövüş 15–20 sn, 2,1–2,7M hasar. 25M (3 çanta) için ~11 dövüş; 100M ve üstü bu takımla yetişmez.
- Giriş: üstteki "WORLD BOSS IS HERE" (270,127) > FIGHT (408,697).
- Sonuç: FIGHT AGAIN (544,532), BACK (858,532). ~10 sn basılmazsa Infinite'e dönüyor.
- Çantalar Bag > Eggs & Bags'e geliyor, takaslanabilir. Çanta: 5.000 gem, 500 ore, 20 crest, 1 eşya; pencere açmıyor.

## Boss Rush
- Her bosstan sonra CONTINUE (524,610) / QUIT & BANK (886,608). Auto Continue açıksa 10 sn'de devam ediyor.
- GIVE UP (698,207) pencerenin üstünde kalıyor, oraya basma.
- RUSH CLEARED penceresinin X'i Players düğmesinin altında kalıyor, X ile kapatılamıyor; 10 sn'de kendisi kapanıyor.
- Bitince "RUSH CLEARED!", sonra kendisi Infinite'e dönüyor. Buton "RESTING 58:35" oluyor, süreyi oradan oku.
- Kaybetme ekranı görülmedi.

## Hikâye
- Kazanma: NEXT STAGE (398,623), RETRY, STORY MAP, INFINITE (995,623).
- Kaybetme: RETRY (498,623), STORY MAP (696,623), INFINITE (896,623). **Yerler farklı.**
- Auto Repeat açıksa 5 sn sonra kaybetse de aynı bölümü tekrarlıyor. Konuşma kutusu butonları ~10 sn örtebiliyor.
- İlk geçiş ~1.600 gem, tekrar 230: geçince hemen Next Stage. LEAVE STAGE tek tık (698,207).
- 11-2 ve 11-3 geçildi (önerilen güç 360.000), 11-4'te takıldı.

## Elemental Rush
- Takımın dördü de istenen elementten olmalı, yoksa FIGHT gri ve "ONLY ... FIGHTERS MAY ENTER".
- Elemental takımları henüz kurulmadı. 5. takım = PVP takımı. Dövüş görülmedi.

## Takımlar
- Takım numarasına basmak sadece gösterir; SET ACTIVE (248,169) gerekir. Savaş ortasında dalga bozulmadan değişir.
- **Boş bir takıma bakıp çıkmak, aktif takımın kopyasını oraya kaydediyor.** Boş takım sekmesine basma.

- Otomatik seçim `takim.py` içinde, son okunan kadro `kadro.json` içinde.
- Kadro **Heroes > Index** ekranından okunur: ad + OWNED / AWAKENED / NOT OWNED / SECRET - OWNED. Kilitli Secret'ta yalnızca SECRET yazar.
  Index (936,114), 4 sütun; 5 tekerlek adımı ~2,2 satır kaydırıyor. Karta basınca detay açılıyor, kapatınca liste yerinde kalıyor.
- Detay: BASE FORM (273,162) uyanmamış adı, TEAM UP (489,218) komboyu gösterir, ADD TO TEAM (750,678). Kilitlide TEAM UP (495,424).
  ADD TO TEAM'e basılmadı, takım doluyken ne sorduğu bilinmiyor.
- Team-up uyanmış/uyanmamış fark etmeden çalışır; bir kahramanın yalnızca en güçlü aktif team-up'ı sayılır.
- Tier listesinde olmayanlar: Sawtooth Hound + Crimson Hound (Two Strays: +35% ATK, +20% HP, +25% SP, bleed), Contract Queen.

- Takım kurma: numarayı seç, kahramanı sürükle. Slotlar: Back L (248,270), Back R (427,270), Front R (606,270), Front L (785,270).
  Onay sormuyor, anında kaydediyor. Kahramanın üstüne gelip 0,5 sn beklemeden sürüklersen **slotlar birbirine giriyor**.
- Sıralama (780,388): RAREST FIRST > LEAST RARE FIRST > LEVEL > POWER > ELEMENT, sonra başa döner.

## Gear
- Heroes > Gear. Her kahramanda 2 slot, her parça herkese takılabiliyor. Stat tavanları var: crit %60, enerji 40, defans %75, dodge %40, lifesteal %15; hız kahramana göre 1,15-1,26. Tavandaki stata ekleme boşa gider.
- UPGRADE (1027,637) +5'e kadar gem ister: Mythic/Limited 2.400 > 12.000 (toplam 36.000), Legendary 160 > 800 (toplam 2.400).
  **+5'te aynı yerde LIMIT BREAK çıkıyor ve bir kopya yiyor.** Her basıştan önce yazıyı oku.
- UNEQUIP (1127,714) takılı parçada; parça çıkınca **aynı yerde SALVAGE** (parçalama) çıkıyor. Tek tık, sonra oku.
- EQUIP > kahraman: boş slot yoksa hep **slot 1** değişiyor (kartın üstüne gelince yazıyor). Slot 2'yi değiştirmek için önce onu çıkar.
- Yükseltme ve takmadan sonra liste yeniden sıralanıyor, konuma güvenme.
- Takım (16.12): Soul King = Arsenal Horror's Maw + High Shaman Crown; Number One Hero = Arsenal Horror Heart +7 + Frostfire Bow;
  Crimson Lioness = Arsenal Horror Heart +5 + Frostbite Katana; Final Moon Fang = Arsenal Horror Rifle + Ribcage Arm Cannon +10.
  Güç 324.880 > 340.633, Nightmare süresi ort. ~34 > ~28 sn.

## Bot motoru
- `oyun.py` ekranı okur ve basar, `bot.py` görevleri yürütür. Yazı bulunamazsa farklı büyütmelerle tekrar okunur.
- Menü açıkken sol menü tıklanmıyor, önce X ile kapatılır (kırmızı X renginden bulunuyor).
- "AUTO RAID: ON" ile "OFF" okumada çok benziyor; sonuna kesin bakılır.
- Aktif takımın numarası sarı, bakılan ama aktif olmayan mavi.
- Boss Rush'ın dinlenme süresi START A RUSH'tan **sonraki** ekranda: "RESTING" ve altında "41:42".

## Seviye ve uyandırma
- Hero > UPGRADE (1150,440) > LEVEL UP (510,522). Large x10 (931,537).
- 1>60: 9 Large (+1 Small). 60>80: 15 Large. Fazla scroll harcanmıyor. Sınırda "LEVEL 60 IS THE CAP".
- Madalya yoksa AWAKEN üretim penceresi açıyor: CRAFT 650 ORE (698,557). Sonra AWAKEN.
- Animasyon ~6 sn, kendisi kapanıyor. Kahramanın **adı ve listedeki yeri değişiyor**.

## Crest ve reforge
- İlk crest doğrudan takılıyor; sonrakiler "eskiyi tut / yeniyi tak" soruyor.
- Auto: Epic / Legendary / Mythic / Secret hedefi seçiliyor. "SECRET PITY" uyarısı çıkarsa garanti o kahramana yanabilir.
- Reforge 50 ore, KEEP OLD (910,685) / TAKE NEW (1140,685). Auto'da aynı garanti uyarısı var.
- Otomatik crest ve otomatik reforge'un çalışması görülmedi (uyarıda iptal edildi).

## Yemek
- Pişirme anında. Her yemek +1 saat, en çok 5 saat; 4 saatin üstündeyken reddediyor ve harcamıyor.
- Başka yemek yenirse **kalan süre yanıyor**: KEEP (524,504) / REPLACE IT (870,504).

## Ödüller
- Rewards alınacak ödülü olan sekmede açılıyor. Claim All boşken "NOTHING TO CLAIM YET".
- Guild > Quests sağ sütunda aşağıda hedefler (milestones) var, kolay gözden kaçıyor.
- Guild boss ganimeti boss ölünce "CLAIM THE BOSS LOOT!" (655,437).
- Yumurta sonucu kendi kapanmıyor, tıklamak gerekiyor. Depoda yer yoksa ne olduğu görülmedi.
- Ücretsiz x10 Standard'da. Mythic çıkarsa **ortak garanti (4.683/5.000) sıfırlanır**.

## Auction House (More > Auction House)
- Aynı anda 1 ilan. Süre 15 dk / 30 dk / 1 sa / 2 sa. İlk teklife kadar iptal edilebilir. Satıştan %10 vergi.
- Ücret geri gelmez: Legendary'ye kadar pet, yumurta, çanta, token 500; Mythic 2.500; Limited gear 5.000; Secret 10.000; kahraman 25.000.
- İlan satılınca veya geri dönünce yenisi için **15 dakika bekletiyor** (iptal sayılmıyor).
- START'a **iki kez** basılır ("TAP AGAIN TO PUT IT UP", birkaç saniyede söner).
- "THE AUCTION HOUSE IS FULL RIGHT NOW": toplam ~3.100 ilanda dolu. Ücret ve eşya geri geliyor ama sonuçlara "CAME BACK" yazılıyor.
  Üst üste basınca birkaç dakikada boşluk yakalanıyor.
- Liste sırası çantaya göre kayıyor; eşya fotoğrafından bulunup sağdaki ad ve özellikle doğrulanıyor.
- Adetli eşyaların fotoğrafında sayı var (x68) ve değişiyor; karşılaştırmada üst kısım atlanır. 25 eşyanın 25'i bulundu.
- Sonuç MY AUCTIONS > YOUR RECENT RESULTS'ın en üst satırında (SOLD ... +9 / CAME BACK). Gem ve eşya MAIL > CLAIM ALL ile alınır.
- 1 gemden başlayan tek Elemental Key 9 geme gitti, ücret 500: tek tek ve 1 gemden satmak zarar.
- 17.12 fiyatları: Elemental Key tek 1-2 bin, 22'lik 181 bin, 31'lik 450 bin; Twin Devil Claws C 100 bin, A 600 bin; Nine-Tail Fox B 596 bin.
  Teklifler son 15 saniyede yağıyor.

## APPLY +1
- Kopya birikince kahramanın kartında, TEAM sekmesinde ve sol menüde kırmızı nokta çıkıyor. Kart > UPGRADE > APPLY +1 (334,217).
- Gem istemiyor, kopyayı harcıyor, onay sormuyor. En çok +5, her biri %8.

## Donma
- 05:20'de oyun ekranı dondu, saatler sonra kendiliğinden düzeldi ve farm sürdü. Kapatmadan önce gem sayısı değişiyor mu diye bak.

## Görülmeyenler
Guild boss dövüşü, Elemental dövüşü, Boss Rush kaybı, pet birleştirme, guild dükkânı, kod girme,
bağlantı kopması ve yeniden giriş, dolu çanta/pet deposu, düello/takas isteği penceresi.
