"""Seznam zvukových balíčků z OpenGameArt pro dataset (jen CC0 a CC-BY; licence ověřena na stránce balíčku).

P(slug, krátké jméno, licence SPDX, autor, kategorie, include=, exclude=, split=, long=, tags=)
split = soubor obsahuje víc zvuků oddělených tichem; long = smyčka/ambient (delší, nižší kvalita).
"""

OGA = "https://opengameart.org/content/"


def P(slug, short, lic, author, cat, include=None, exclude=None, split=False, long=False, tags=()):
    return {"slug": slug, "short": short, "license": lic, "author": author, "category": cat, "include": include,
            "exclude": exclude, "split": split, "long": long, "tags": list(tags), "url": OGA + slug}


PACKS = [
    # údery a dopady
    P("37-hitspunches", "inu", "CC0-1.0", "Independent.nu (nahrál qubodup)", "hit", tags=["punch"]),
    P("punch", "qpunch", "CC0-1.0", "qubodup", "hit", tags=["punch"]),
    P("punch-sfx", "dwpunch", "CC-BY-4.0", "DavidW", "hit", tags=["punch"]),
    P("punch-slap-n-kick", "cbhit", "CC-BY-3.0", "congusbongus", "hit", tags=["punch", "kick", "slap"]),
    P("sfxpunch", "lmpunch", "CC-BY-3.0", "Lamoot", "hit", tags=["punch"]),
    P("40-wet-towel-clubpoundhitattack-sounds", "towel", "CC0-1.0", "qubodup", "hit", tags=["body", "heavy"]),
    P("battle-sound-effects", "ogre", "CC0-1.0", "Ogrebane", "swing", tags=["battle"]),
    P("rockbreaking", "rock", "CC-BY-3.0", "Lamoot", "hit", tags=["rock"]),
    P("12-wet-towel-hittingfallingpunching-floor-sounds", "towelfloor", "CC0-1.0", "qubodup", "fall", tags=["body", "floor"]),
    P("10-impactshield-blocks", "shield", "CC0-1.0", "StarNinjas", "block", tags=["block"]),
    P("metal-interactions", "metal", "CC0-1.0", "qubodup", "block", tags=["metal"]),
    # švihy
    P("swishes-sound-pack", "swish", "CC0-1.0", "artisticdude", "swing"),
    P("air-whoosh", "whoosh", "CC0-1.0", "pyranostudios", "swing"),
    P("cloth-swing-sounds", "cloth", "CC-BY-3.0", "Vinrax", "swing", include=r"\.flac$", split=True, tags=["cloth"]),
    # krev a kosti (komiksová krev potřebuje mlaskání)
    P("8-wet-squish-slurp-impacts", "squish", "CC0-1.0", "Independent.nu (nahrál qubodup)", "gore", tags=["squish"]),
    P("squish-sounds-effects", "ezsquish", "CC0-1.0", "EZduzziteh", "gore", tags=["squish"]),
    P("2-wooden-squish-splatter-sequences", "splatter", "CC0-1.0", "Independent.nu (nahrál qubodup)", "gore", tags=["splatter"]),
    P("ripping-into-meat", "rip", "CC0-1.0", "Eldritch Grim", "gore", tags=["rip"]),
    P("deep-bone-crackbreak-sfx", "bone", "CC0-1.0", "Zane Little Music", "gore", tags=["bone"]),
    P("fleshy-bone-breaksnap-sfx", "wetbone", "CC0-1.0", "Zane Little Music", "gore", tags=["bone", "wet"]),
    P("cracking-sounds", "crack", "CC-BY-4.0", "Varkalandar", "gore", split=True, tags=["crack"]),
    P("25-cc0-mud-sfx", "mud", "CC0-1.0", "rubberduck", "gore", tags=["mud"]),
    # hlasy – muž
    P("grunts-male-death-and-pain", "bard", "CC0-1.0", "thebardofblasphemy", "voice_m", split=True, tags=["pain", "death"]),
    P("male-gruntyelling-sounds", "yell", "CC0-1.0", "HaelDB", "voice_m", tags=["yell", "effort"]),
    P("11-male-human-paindeath-sounds", "baradari", "CC-BY-3.0", "Michel Baradari (nahrál qubodup)", "voice_m", tags=["pain", "death"]),
    P("hurt-sound-effects", "ezhurt", "CC0-1.0", "EZduzziteh", "voice_m", tags=["hurt"]),
    P("5-hit-sounds-dying", "tiny", "CC0-1.0", "TinyWorlds", "voice_m", tags=["hurt", "death"]),
    # hlasy – žena
    P("female-hurt-grunts-groans", "nvhurt", "CC0-1.0", "Nocturnal_Vanguard", "voice_f", split=True, tags=["hurt"]),
    P("female-scream-1", "nvscream", "CC0-1.0", "Nocturnal_Vanguard", "voice_f", tags=["scream"]),
    P("female-high-pitched-scream-sfx", "wuxia", "CC0-1.0", "WuxiaScrub", "voice_f", split=True, tags=["scream"]),
    P("female-screams", "cbscream", "CC-BY-3.0", "congusbongus", "voice_f", tags=["scream"]),
    P("female-rpg-voice-starter-pack", "cici", "CC0-1.0", "cicifyre", "voice_f", tags=["rpg"]),
    P("evil-cackle-laugh-1", "cackle", "CC0-1.0", "Nocturnal_Vanguard", "voice_f", tags=["laugh"]),
    P("maniacal-laughter-pack-1", "laugh", "CC0-1.0", "Nocturnal_Vanguard", "voice_f", split=True, tags=["laugh"]),
    # hlasatelé
    P("voiceover-pack-fighter-40-taunts", "kfight", "CC0-1.0", "Kenney", "announcer", exclude=r"Preview"),
    P("voiceover-pack-40-lines", "kvo", "CC0-1.0", "Kenney", "announcer", exclude=r"war_|Preview"),
    P("male-fighting-announcer", "ouren", "CC-BY-3.0", "Ouren", "announcer"),
    P("voice-pack%E2%94%82fighting-game-announcer", "alba", "CC-BY-4.0", "Alba_Mac", "announcer", exclude=r"/Ogg/"),
    P("announcer-voice-pack-fighting-female", "walrus", "CC-BY-4.0", "WinterWalrus", "announcer"),
    P("countdown-powerful-voice", "nene", "CC-BY-4.0", "nene", "announcer", tags=["count"]),
    # tvorové (animality)
    P("16-monster-growls", "growl", "CC0-1.0", "StarNinjas", "creature", tags=["growl"]),
    P("15-monster-gruntpaindeath-sounds", "monster", "CC-BY-3.0", "Michel Baradari (nahrál qubodup)", "creature"),
    P("80-cc0-creature-sfx", "crea1", "CC0-1.0", "rubberduck", "creature"),
    P("80-cc0-creture-sfx-2", "crea2", "CC0-1.0", "rubberduck", "creature"),
    P("dog-snarl-grunt-grumble", "dog", "CC0-1.0", "qubodup", "creature", tags=["dog", "wolf"]),
    # prostředí
    P("ambient-mountain-river-wind-and-forest-and-waterfall", "lamoot", "CC-BY-3.0", "Lamoot", "ambience", long=True),
    P("stream-sounds", "stream", "CC-BY-3.0", "kurt", "ambience", long=True, tags=["water"]),
    P("strong-wind-blowing", "wind", "CC-BY-4.0", "Flixberry Entertainment", "ambience", long=True, tags=["wind"]),
    P("short-wind-sound", "swind", "CC0-1.0", "remaxim", "ambience", tags=["wind"]),
    P("fire-crackling", "fire", "CC0-1.0", "AntumDeluge", "ambience", include=r"\.wav$", long=True, tags=["fire"]),
    P("fireplace-sound-loop", "fireplace", "CC0-1.0", "PagDev", "ambience", long=True, tags=["fire"]),
    P("thunder", "thunder", "CC-BY-3.0", "Jerimee", "ambience", long=True, tags=["thunder"]),
    P("thunder-very-close-rain-01", "ijthunder", "CC-BY-3.0", "InspectorJ", "ambience", long=True, tags=["thunder"]),
    P("applause-in-a-large-hall-or-church", "applause", "CC0-1.0", "eXpl0it3r", "crowd", long=True),
    P("free-crowd-cheering-sounds", "crowd", "CC-BY-4.0", "Gregor Quendel", "crowd", long=True),
    P("42-snow-and-gravel-footsteps", "snowstep", "CC0-1.0", "Corsica_S (nahrál qubodup)", "step", tags=["snow"]),
    P("walking-on-snow-sound", "snowwalk", "CC0-1.0", "IgnasD", "step", split=True, tags=["snow"]),
    # rozhraní a znělky
    P("50-rpg-sound-effects", "krpg", "CC0-1.0", "Kenney", "misc"),
    P("51-ui-sound-effects-buttons-switches-and-clicks", "kui", "CC0-1.0", "Kenney", "ui"),
    P("interface-sounds", "kif", "CC0-1.0", "Kenney", "ui"),
    P("85-short-music-jingles", "jingle", "CC0-1.0", "Kenney", "jingle"),
]
