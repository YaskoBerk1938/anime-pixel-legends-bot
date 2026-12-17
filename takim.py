"""Raid Botu - yasko tarafından yapıldı.

Tier listesine göre takım ve pet seçimi.

Veriler oyuncunun tier listelerinden, uyanmamış adlar oyunun Index ekranından (16.12.2026).
Kural: Secret veya Divine varsa takım tier listesine göre, yoksa team-up kombolarına göre kurulur.
"""
KADEME = {"S": 5, "A": 4, "B": 3, "C": 2, "D": 1}

# ad, uyanmamış adı, kademe, rol, element, nadirlik. Aynı kademede liste sırası korunur.
_K = """
Soul King||S|dps|Light|Divine
Number One Hero||S|dps|Light|Secret
Final Moon Fang||S|dps|Dark|Secret
Crimson Lioness||A|dps|Fire|Secret
Spirit Saint|Wind Spirit Mage|A|dps|Nature|Mythic
All-Creation Devil|Devil's Footprints|B|dps|Fire|Mythic
Conqueror of Flames|Masked Flame Swordswoman|B|dps|Fire|Mythic
Absolute Despair||B|dps|Light|Secret
The One|Lion of Pride|B|dps|Fire|Mythic
Demon Lord of the Tempest|Tempest Slime|C|dps|Water|Mythic
Twin Wolf Lord|White Wolf|C|dps|Dark|Legendary
Knight of the Severed Universe|Ashen Knight Commander|C|dps|Light|Mythic
Beast of Darkness|Black Swordsman|C|dps|Dark|Mythic
King of Curses|Cursed King|C|dps|Dark|Legendary
Cosmic Fear Monster|Hero Hunter|C|dps|Light|Mythic
Overlord of Death|Sorcerer King|C|dps|Dark|Mythic
Devil Union|Anti-Magic Swordsman|C|dps|Dark|Mythic
Inferno Colonel|Snap Flame|D|dps|Fire|Legendary
Child of Thorns|Thorn Mage|D|dps|Nature|Mythic
Archmage of Ruin|Crimson Witch|D|dps|Fire|Legendary
Demon Emperor|Arch-Devil|D|dps|Fire|Legendary
Gilded Tyrant|Gilded Vampire|D|dps|Dark|Legendary
Radiant Admiral|Light Admiral|D|dps|Light|Legendary
Shadow Monarch|Shadow Hunter|D|dps|Dark|Mythic
Nine-Tails Sage|Orange Ninja|D|dps|Nature|Legendary
Serious Hero|Bald Hero|D|dps|Light|Legendary
Limitless Sorcerer|Blindfold Sorcerer|D|dps|Light|Legendary
Bloody Valkyrie|True Vampire|D|dps|Dark|Legendary
Winged Gunslinger|Red Gunslinger|D|dps|Light|Legendary
Golden Warrior|Spiky Martial Artist|D|dps|Light|Legendary
Eternal Eye Avenger|Lightning Avenger|D|dps|Fire|Legendary
Sovereign Emperor|Red-Haired Captain|D|dps|Light|Legendary
Sun God Pirate|Rubber Pirate|D|dps|Light|Legendary
Thousand Blades Knight|Phantom Knight|S|tank|Light|Mythic
Guardian Overseer|Pure-White Devil|S|tank|Dark|Mythic
Wrath Shield Hero|Shield Hero|A|tank|Dark|Legendary
Six Paths Warlord|Ghost Warlord|B|tank|Dark|Legendary
Libra Gold Saint|Dragon Saint|B|tank|Water|Legendary
Chief of the Kingdom of Science|Stone World Scientist|S|destek|Nature|Legendary
Wing of Darkness|White Hawk|A|destek|Dark|Mythic
Requiem Gangstar|Golden Gangstar|A|destek|Nature|Legendary
Goddess of Light|Silver Princess|A|destek|Light|Legendary
Dragon's Curse|Sleigh Beggy|A|destek|Nature|Legendary
Rejection Princess|Hairpin Healer|A|destek|Light|Legendary
Goddess of the Sacred Flood|Water Goddess|B|destek|Water|Legendary
Unbound Captain|Braided Captain|B|destek|Water|Legendary
Contract Queen||-|destek|Water|Secret
"""
KAHRAMAN, _ASIL = {}, {}
for _sira, _satir in enumerate(_K.strip().splitlines()):
    _ad, _eski, _kademe, _rol, _element, _nadir = _satir.split("|")
    KAHRAMAN[_ad] = {"kademe": _kademe, "puan": KADEME.get(_kademe, 0), "rol": _rol,
                     "element": _element, "nadir": _nadir, "sira": _sira}
    for _a in (_ad, _eski):
        if _a:
            _ASIL[_a.lower()] = _ad
# Tier listesindeki adı oyundakinden farklı olanlar
_ASIL["haki emperor"] = "Sovereign Emperor"
_ASIL["bankai captain"] = "Unbound Captain"
# Rare ve Epic'lerin uyanınca değişen adları
_ASIL.update({"asura swordsman": "Three-Sword Swordsman", "golden prince": "Proud Prince"})

KOMBOLAR = [  # ad, kademe, üyeler
    ("Promise of the Wizard King", "S", ["Anti-Magic Swordsman", "Wind Spirit Mage"]),
    ("The Inherited Mask", "S", ["Tempest Slime", "Masked Flame Swordswoman"]),
    ("Brothers of the Flame", "A", ["Devil's Footprints", "Ashen Knight Commander"]),
    ("Band of the Hawk", "A", ["White Hawk", "Black Swordsman"]),
    ("Supreme Being and Overseer", "A", ["Sorcerer King", "Pure-White Devil"]),
    ("The Vessel and the King", "B", ["Pink Brawler", "Cursed King"]),
    ("Gang-Star and Gunman", "B", ["Golden Gangstar", "Checker Gunner"]),
    ("Explosion Party", "B", ["Crimson Witch", "Crusader Knight", "Water Goddess"]),
    ("Colonel and Hawk's Eye", "B", ["Snap Flame", "Golden Marksman"]),
    ("Magus and Bride", "B", ["Thorn Mage", "Sleigh Beggy"]),
    ("Sniper and Doctor", "B", ["Goggle Slinger", "Reindeer Doctor"]),
    ("Hero and Monster", "C", ["Hero Hunter", "Bald Hero"]),
    ("Guild Mates", "C", ["Tide Witch", "Seal Mage"]),
    ("Earth's Defenders", "C", ["Spiky Martial Artist", "Proud Prince", "Verdant Healer"]),
    ("Brothers of the Crimson Eye", "C", ["Lightning Avenger", "Crow Ninja"]),
    ("Floor Guardians", "C", ["True Vampire", "Arch-Devil"]),
    ("I'll Protect You", "C", ["Orange Reaper", "Hairpin Healer"]),
    ("Best Friends", "D", ["Jungle Boy", "Silver Assassin"]),
    ("Flame and Butterfly", "D", ["Flame Pillar", "Butterfly Swordswoman"]),
    ("Thunder and Beast", "D", ["Thunder Swordsman", "Boar Swordsman"]),
    ("Classmates", "D", ["Blindfold Sorcerer", "Reverse Cursed Doctor"]),
    ("Monster Trio", "D", ["Rubber Pirate", "Three-Sword Swordsman", "Black Leg Cook"]),
    ("Beast Hosts", "D", ["Orange Ninja", "Sand Ninja"]),
    ("Siblings' Bond", "D", ["Checkered Swordsman", "Bamboo Demon Girl"]),
]
PETLER = ["Wish Dragon", "Ten-Tails", "Cursed Queen",
          "Five-Tail Horse", "Wheel Guardian", "Two-Tail Cat", "Eight-Tail Ox", "Nine-Tail Chakra Fox", "Monkey King",
          "Four-Tail Ape", "Seven-Tail Beetle", "Six-Tail Slug", "One-Tail Tanuki", "Three-Tail Turtle", "Sky Cat",
          "Boss Toad", "Pilot Duck", "Sage Cat"]
PET_KADEME = dict(zip(PETLER, "SSABBBBBBCCCCCCDDD"))


def asil(ad):
    """Uyanmış, uyanmamış veya tier listesindeki adı tek ada çevirir."""
    ad = ad.strip().replace("’", "'")
    return _ASIL.get(ad.lower(), ad.title().replace("'S", "'s"))


def _siraya_diz(adlar):
    return sorted((a for a in adlar if a in KAHRAMAN), key=lambda a: (
        KAHRAMAN[a]["nadir"] not in ("Secret", "Divine"), -KAHRAMAN[a]["puan"], KAHRAMAN[a]["sira"]))


def _doldur(takim, adaylar):
    """Boş yerleri en iyilerle doldurur. Secret dışındakilerde en fazla 1 tank ve 1 destek alır."""
    adaylar = [a for a in _siraya_diz(adaylar) if a not in takim]
    for sinirli in (True, False):
        for a in adaylar:
            if len(takim) == 4:
                return takim
            k = KAHRAMAN[a]
            dolu = k["rol"] != "dps" and any(KAHRAMAN.get(t, {}).get("rol") == k["rol"] for t in takim)
            if a not in takim and not (sinirli and dolu and k["nadir"] not in ("Secret", "Divine")):
                takim.append(a)
    return takim


def takim_sec(sahip):
    """(takım, kullanılan kombolar) döndürür. sahip: oyundaki kahraman adları."""
    sahip = {asil(a) for a in sahip}
    takim, kombolar = [], []
    if not any(KAHRAMAN[a]["nadir"] in ("Secret", "Divine") for a in sahip if a in KAHRAMAN):
        for ad, kademe, uyeler in KOMBOLAR:
            uyeler = [asil(u) for u in uyeler]
            # İkinci kombo ancak B veya üstüyse: zayıf ikili, S/A kademe tank ve desteğin yerini tutmuyor.
            if kombolar and KADEME[kademe] < KADEME["B"]:
                break
            if set(uyeler) <= sahip and not set(uyeler) & set(takim) and len(takim) + len(uyeler) <= 4:
                takim += uyeler
                kombolar.append(ad)
    return _doldur(takim, sahip), kombolar


def element_takimi(sahip, element):
    """Elemental Rush takımı: dördü de aynı elementten olmalı, yetmezse boş liste."""
    takim = _doldur([], [a for a in map(asil, sahip) if KAHRAMAN.get(a, {}).get("element") == element])
    return takim if len(takim) == 4 else []


def pet_sec(petler):
    """petler: {ad: yıldız}. Liste 5 yıldıza göre olduğundan aynı kademede yıldızı çok olan önce gelir."""
    bilinen = [p for p in petler if p in PETLER]
    return min(bilinen, key=lambda p: ("SABCD".index(PET_KADEME[p]), -petler[p], PETLER.index(p)), default=None)
