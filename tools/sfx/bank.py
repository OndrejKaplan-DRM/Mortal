"""Banka zvuků hry: událost -> varianty souborů z datasetu (výběr podle délky, těžiště spektra a basů, viz DENIK).

python3 tools/sfx/bank.py  -> assets/sfx/bank.json; ověří, že každý soubor je v manifestu.
Hlasatel: am_onyx (Kokoro), záloha bm_george. Ambient arén: amb_* (smyčky, sběrnice ambient).
"""
import json
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "sfx")
V = "announcer_tts/am_onyx_"


def seq(prefix, nums, fmt="{:02d}", ext=".ogg"):
    return [f"{prefix}{fmt.format(n)}{ext}" for n in nums]


EVENTS = {
    # mechaniky 2026-12-11 (mechfx.js)
    "magic_pop": {"files": ["synth/power_2.ogg"], "vol": 0.7, "pitch": [1.25, 1.35]},
    "baby_cry": {"files": seq("creature/crea1_cute_", (2, 5, 8)), "vol": 0.8, "pitch": [1.3, 1.5]},
    "jingle_truce": {"files": ["jingle/jingle_jingles_nes_jingles_nes05.ogg"], "vol": 0.7, "pitch": [1, 1]},
    "heartbeat": {"files": ["synth/heartbeat.ogg"], "vol": 0.45, "pitch": [1, 1]},
    "acid_splash": {"files": seq("gore/mud_mud_", (5, 9, 14)) + ["gore/squish_impactsplat03.ogg"], "vol": 0.9, "pitch": [0.7, 0.85]},
    "deflect_clang": {"files": ["block/metal_metal_interaction1.ogg", "block/metal_metal_interaction2.ogg", "block/shield_impact_1.ogg"], "vol": 0.9},
    "guard_crush": {"files": ["block/shield_impact_10.ogg", "synth/boom_1.ogg"], "vol": 0.9, "pitch": [0.8, 0.9]},
    "bone_crack": {"files": seq("gore/bone_deep_break_", (1, 3, 5, 7), "{}") + ["gore/crack_multiple_cracks_1.ogg"], "vol": 1.0},
    "escape": {"files": seq("swing/cloth_cloth_sounds_0", (1, 3, 5), "{}"), "vol": 0.8},
    "armor_clank": {"files": ["block/metal_metal_interaction2.ogg", "block/shield_impact_4.ogg"], "vol": 0.85, "pitch": [0.7, 0.8]},
    "breaker": {"files": ["synth/boom_3.ogg"], "vol": 0.9},
    "death_blow": {"files": ["synth/power_1.ogg"], "vol": 0.9, "pitch": [0.7, 0.75]},
    "bloodlust": {"files": seq("creature/growl_monster_1", (0, 1, 2), "{}"), "vol": 0.8, "pitch": [0.85, 0.95]},
    "sizzle": {"files": ["ambience/fire_fire_1.ogg"], "vol": 0.6},
    "dash": {"files": ["swing/whoosh_whoosh2_0.ogg"], "vol": 0.6},
    "break_wood": {"files": ["misc/krpg_chop.ogg", "misc/krpg_creak2.ogg"], "vol": 1.0},
    "break_stone": {"files": ["gore/crack_multiple_cracks_1.ogg", "gore/crack_multiple_cracks_2.ogg"], "vol": 1.0, "pitch": [0.7, 0.8]},
    "break_iron": {"files": ["block/shield_impact_4.ogg", "block/shield_impact_5.ogg"], "vol": 1.0, "pitch": [0.6, 0.7]},
    "break_crystal": {"files": seq("ui/kif_glass_00", (1, 3, 5), "{}"), "vol": 1.0, "pitch": [0.8, 0.9]},
    "strike_fail": {"files": ["hit/qpunch_quboduppunch02.ogg"], "vol": 0.8, "pitch": [0.6, 0.7]},
    # údery (řazeno podle váhy: krátké a jasné = lehké, delší s basy = těžké)
    "punch_light": {"files": [f"hit/dwpunch_punch_{n}_0.ogg" for n in (1, 3, 5, 7, 8)] + seq("hit/inu_hit", (9, 10, 14)), "vol": 0.85},
    "punch_heavy": {"files": seq("hit/qpunch_quboduppunch", (2, 3, 4)) + [f"hit/dwpunch_punch_{n}_0.ogg" for n in (4, 6, 9)] + seq("hit/inu_hit", (22, 26, 28)), "vol": 1.0},
    "kick_light": {"files": seq("hit/inu_hit", (21, 25, 27, 29, 31, 32)), "vol": 0.9},
    "kick_heavy": {"files": seq("hit/inu_hit", (2, 7, 8, 19, 33, 35)), "vol": 1.0},
    "uppercut": {"files": seq("hit/inu_hit", (20, 34)), "vol": 1.0, "pitch": [0.9, 0.97]},
    "hit_heavy": {"files": seq("hit/inu_hit", (24, 35, 37)) + ["hit/qpunch_quboduppunch02.ogg"], "vol": 1.0},
    "sweep": {"files": seq("fall/towelfloor_wet_towel_on_floor_", (3, 5, 7)), "vol": 0.95},
    "block": {"files": seq("block/shield_impact_", (10, 4, 5), "{}") + ["hit/cbhit_2.ogg"], "vol": 0.7},
    "throw": {"files": seq("fall/towelfloor_wet_towel_on_floor_", (7, 8, 9, 10)), "vol": 1.0},
    "body_fall": {"files": seq("fall/towelfloor_wet_towel_on_floor_", (3, 5, 8, 10)), "vol": 0.9, "pitch": [0.85, 0.95]},
    "body_slam": {"files": ["fall/towelfloor_wet_towel_on_floor_03.ogg", "hit/inu_hit20.ogg"], "vol": 1.0, "pitch": [0.8, 0.9]},
    "rock_hit": {"files": ["synth/boom_2.ogg", "gore/bone_deep_break_6.ogg"], "vol": 1.0},
    "spear_hit": {"files": seq("gore/squish_impactsplat0", (3, 4), "{}") + ["hit/inu_hit22.ogg"], "vol": 1.0},
    "ground_pound": {"files": ["synth/boom_1.ogg", "synth/boom_3.ogg"], "vol": 1.0},
    "throw_spear": {"files": seq("swing/swish_swish_", (7, 9), "{}"), "vol": 1.0, "pitch": [0.8, 0.9]},
    "hit_fatal": {"files": seq("gore/bone_deep_break_", (1, 4, 6, 7), "{}"), "vol": 1.0},
    "gore_big": {"files": seq("gore/squish_impactsplat0", (1, 2, 5, 6), "{}") + ["gore/ezsquish_squishsplat_impact.ogg"], "vol": 1.0},
    # švihy a pohyb
    "swing_light": {"files": seq("swing/swish_swish_", (1, 2, 4, 6), "{}"), "vol": 0.55},
    "swing_heavy": {"files": seq("swing/swish_swish_", (3, 5, 7, 8), "{}"), "vol": 0.7, "pitch": [0.85, 0.95]},
    "swing_kick": {"files": seq("swing/cloth_cloth_sounds_", (2, 3, 4)) + ["swing/ogre_swish_2.ogg", "swing/ogre_swish_4.ogg"], "vol": 0.6},
    "jump": {"files": seq("swing/cloth_cloth_sounds_", (3, 4)) + ["misc/krpg_cloth3.ogg"], "vol": 0.45},
    "land": {"files": seq("misc/krpg_footstep0", (0, 2, 4, 9), "{}"), "vol": 0.7},
    "special": {"files": ["synth/power_1.ogg", "synth/power_2.ogg"], "vol": 0.7},
    "ko": {"files": ["synth/boom_1.ogg", "synth/boom_2.ogg"], "vol": 1.0},
    # hlasy bojovníků
    "effort_m": {"files": seq("voice_m/yell_3grunt", range(1, 7), "{}"), "vol": 0.8, "bus": "voice2", "minGapMs": 350},
    "hurt_m": {"files": [f"voice_m/baradari_pain{n}.ogg" for n in range(1, 7)] + seq("voice_m/tiny_hit", range(1, 6), "{}") + seq("voice_m/ezhurt_hurt_0", range(2, 7), "{}"),
               "vol": 0.85, "bus": "voice2", "minGapMs": 250},
    "die_m": {"files": ["voice_m/baradari_die1.ogg", "voice_m/baradari_die2.ogg", "voice_m/baradari_deathh.ogg", "voice_m/tiny_die1.ogg"], "vol": 1.0, "bus": "voice2"},
    "effort_f": {"files": [f"voice_f/cici_type_{t}_attack{n}.ogg" for t in (1, 2) for n in (1, 2, 3)], "vol": 0.8, "bus": "voice2", "minGapMs": 350},
    "hurt_f": {"files": [f"voice_f/cici_type_{t}_damaged{n}.ogg" for t in (1, 2) for n in (1, 2, 3)] + seq("voice_f/nvhurt_female_hurt_grunts_groans_1_", (2, 3, 5)),
               "vol": 0.85, "bus": "voice2", "minGapMs": 250},
    "die_f": {"files": ["voice_f/nvscream_female_scream_1.ogg", "voice_f/cbscream_4.ogg", "voice_f/cbscream_1.ogg"], "vol": 1.0, "bus": "voice2"},
    # zvířata (animality)
    "beast_boar": {"files": ["creature/monster_piggrunt1.ogg", "creature/monster_piggrunt2.ogg", "creature/crea2_roar_05.ogg"], "vol": 1.0, "pitch": [0.8, 0.9]},
    "beast_bear": {"files": ["creature/growl_monster_11.ogg", "creature/crea2_roar_06.ogg", "creature/growl_monster_16.ogg"], "vol": 1.0, "pitch": [0.7, 0.8]},
    "behemoth_roar": {"files": ["creature/crea2_monster_20.ogg", "creature/growl_monster_10.ogg", "creature/crea2_roar_04.ogg"], "vol": 1.0, "pitch": [0.55, 0.65]},
    "jug_smash": {"files": ["ui/kif_glass_004.ogg"], "vol": 1.0, "pitch": [0.62, 0.72]},
    "beast_wolf": {"files": ["creature/dog_dog_snarl.ogg", "creature/dog_dog_growl.ogg", "creature/crea1_howl.ogg"], "vol": 1.0, "pitch": [0.85, 0.95]},
    # rozhraní a znělky
    "ui_move": {"files": ["ui/kif_tick_001.ogg", "ui/kif_tick_004.ogg"], "vol": 0.5, "bus": "ui"},
    "ui_ok": {"files": ["ui/kif_confirmation_001.ogg"], "vol": 0.6, "bus": "ui"},
    "ui_back": {"files": ["ui/kif_back_001.ogg"], "vol": 0.6, "bus": "ui"},
    "round_gong": {"files": ["synth/gong_1.ogg", "synth/gong_2.ogg"], "vol": 0.7, "pitch": [1, 1]},
    "finish_drone": {"files": ["synth/finish_drone.ogg"], "vol": 0.8, "pitch": [1, 1]},
    "heartbeat": {"files": ["synth/heartbeat.ogg"], "vol": 0.8, "pitch": [1, 1]},
    # ambient arén: tichý podklad (smyčky přes dolní propust, šum vodopádu a větru až o 20 dB tišší než do
    # 2026-12-10) a občasné vzdálené zvuky (every = rozestup v s, pan = rozptyl stran, pitch = hlubší řev)
    "amb_waterfall": {"files": ["ambience/stream_waterfall2.ogg"], "vol": 0.07, "bus": "ambient", "loop": True, "lowpass": 700},
    "amb_forest": {"files": ["ambience/lamoot_amb_forest.ogg"], "vol": 0.09, "bus": "ambient", "loop": True, "lowpass": 6000},
    "amb_wind": {"files": ["ambience/wind_strong_wind_blowing_0.ogg"], "vol": 0.07, "bus": "ambient", "loop": True,
                 "lowpass": 900, "gust": 0.5},
    "amb_fire": {"files": ["ambience/fireplace_fire.ogg"], "vol": 0.11, "bus": "ambient", "loop": True, "lowpass": 4000},
    "amb_lava": {"files": ["ambience/stream_loudstream.ogg"], "vol": 0.15, "bus": "ambient", "loop": True, "lowpass": 260,
                 "rate": 0.7},
    "amb_thunder": {"files": ["ambience/thunder_thunder_seq.ogg", "ambience/thunder_thunderclap_0.ogg"], "vol": 0.12,
                    "bus": "ambient", "every": [45, 80], "lowpass": 700, "pan": 0.6},
    "amb_gong": {"files": seq("synth/gong_", range(1, 4), "{}"), "vol": 0.09, "bus": "ambient", "every": [28, 50],
                 "lowpass": 2200, "pan": 0.5},
    "amb_growl": {"files": ["creature/crea2_roar_04.ogg", "creature/crea2_roar_05.ogg", "creature/crea2_roar_06.ogg",
                            "creature/crea1_roar_01.ogg", "creature/crea1_roar_03.ogg"], "vol": 0.11, "bus": "ambient",
                  "every": [14, 28], "lowpass": 1100, "pitch": [0.55, 0.7], "pan": 0.8},
    # zvuky prostředí nových arén 2026-12-11 (tools/sfx/ambgen.py): tiché podklady + občasné vzdálené zvuky
    "amb_chasm_wind": {"files": ["ambience/gen_wind_chasm_loop.ogg"], "vol": 0.12, "bus": "ambient", "loop": True, "lowpass": 2500, "gust": 0.4},
    "amb_torch": {"files": ["ambience/fireplace_fire.ogg"], "vol": 0.07, "bus": "ambient", "loop": True, "lowpass": 3000},
    "amb_far_cries": {"files": seq("ambience/gen_cry_", range(3), "{}"), "vol": 0.07, "bus": "ambient", "every": [18, 40], "lowpass": 1500, "pan": 0.7, "pitch": [0.85, 1.1]},
    "amb_crows": {"files": seq("ambience/gen_crow_", range(3), "{}"), "vol": 0.08, "bus": "ambient", "every": [14, 30], "lowpass": 4000, "pan": 0.7, "pitch": [0.9, 1.1]},
    "amb_acid": {"files": ["ambience/gen_acid_loop.ogg"], "vol": 0.13, "bus": "ambient", "loop": True, "lowpass": 2500},
    "amb_drips": {"files": seq("ambience/gen_drip_", range(3), "{}"), "vol": 0.09, "bus": "ambient", "every": [5, 11], "lowpass": 6000, "pan": 0.7, "pitch": [0.8, 1.25]},
    "amb_chains": {"files": seq("ambience/gen_chains_", range(3), "{}"), "vol": 0.07, "bus": "ambient", "every": [10, 22], "lowpass": 5000, "pan": 0.7},
    "amb_hum": {"files": ["ambience/gen_hum_loop.ogg"], "vol": 0.05, "bus": "ambient", "loop": True, "lowpass": 600},
    "amb_cathedral": {"files": ["ambience/gen_room_loop.ogg"], "vol": 0.11, "bus": "ambient", "loop": True, "lowpass": 1500},
    "amb_choir": {"files": ["ambience/gen_choir_loop.ogg"], "vol": 0.06, "bus": "ambient", "loop": True, "lowpass": 4000},
    "amb_bell": {"files": ["ambience/gen_bell_cathedral.ogg"], "vol": 0.09, "bus": "ambient", "every": [30, 55], "lowpass": 3000, "pan": 0.7},
    "amb_candles": {"files": ["ambience/fireplace_fire.ogg"], "vol": 0.04, "bus": "ambient", "loop": True, "lowpass": 2000},
    "amb_temple_wind": {"files": ["ambience/gen_wind_temple_loop.ogg"], "vol": 0.1, "bus": "ambient", "loop": True, "lowpass": 3000, "gust": 0.4},
    "amb_temple_bell": {"files": ["ambience/gen_bell_temple.ogg"], "vol": 0.09, "bus": "ambient", "every": [25, 45], "lowpass": 2500, "pan": 0.7},
    "amb_birds_dawn": {"files": seq("ambience/gen_bird_dawn_", range(3), "{}"), "vol": 0.07, "bus": "ambient", "every": [6, 14], "lowpass": 6000, "pan": 0.7, "pitch": [0.9, 1.15]},
    "amb_jungle": {"files": ["ambience/lamoot_amb_forest.ogg"], "vol": 0.09, "bus": "ambient", "loop": True, "lowpass": 6000},
    "amb_insects": {"files": ["ambience/gen_insects_loop.ogg"], "vol": 0.05, "bus": "ambient", "loop": True, "lowpass": 6000},
    "amb_birds_jungle": {"files": seq("ambience/gen_bird_jungle_", range(3), "{}"), "vol": 0.08, "bus": "ambient", "every": [5, 12], "lowpass": 6000, "pan": 0.7, "pitch": [0.9, 1.1]},
    "amb_river": {"files": ["ambience/gen_river_loop.ogg"], "vol": 0.07, "bus": "ambient", "loop": True, "lowpass": 2500},
    "amb_mars_wind": {"files": ["ambience/gen_wind_mars_loop.ogg"], "vol": 0.11, "bus": "ambient", "loop": True, "lowpass": 3000, "gust": 0.5},
    "amb_dust_gusts": {"files": seq("ambience/gen_gust_", range(3), "{}"), "vol": 0.07, "bus": "ambient", "every": [12, 26], "lowpass": 3000, "pan": 0.7},
    "amb_radio": {"files": seq("ambience/gen_radio_", range(3), "{}"), "vol": 0.05, "bus": "ambient", "every": [20, 45], "lowpass": 4000, "pan": 0.7},
    "amb_space_hum": {"files": ["ambience/gen_space_loop.ogg"], "vol": 0.09, "bus": "ambient", "loop": True, "lowpass": 800},
    "amb_crackle": {"files": seq("ambience/gen_crackle_", range(3), "{}"), "vol": 0.06, "bus": "ambient", "every": [8, 18], "lowpass": 6000, "pan": 0.7},
    "amb_venus_roar": {"files": ["ambience/gen_rumble_loop.ogg"], "vol": 0.15, "bus": "ambient", "loop": True, "lowpass": 400},
    "amb_scrap_wind": {"files": ["ambience/gen_wind_scrap_loop.ogg"], "vol": 0.1, "bus": "ambient", "loop": True, "lowpass": 2500, "gust": 0.5},
    "amb_metal_creak": {"files": seq("ambience/gen_creak_", range(3), "{}"), "vol": 0.07, "bus": "ambient", "every": [9, 20], "lowpass": 4000, "pan": 0.7, "pitch": [0.85, 1.15]},
    "amb_dogs": {"files": seq("ambience/gen_bark_", range(3), "{}"), "vol": 0.05, "bus": "ambient", "every": [20, 45], "lowpass": 2500, "pan": 0.7},
    "amb_waves": {"files": ["ambience/gen_waves_loop.ogg"], "vol": 0.13, "bus": "ambient", "loop": True, "lowpass": 3000},
    "amb_gulls": {"files": seq("ambience/gen_gull_", range(3), "{}"), "vol": 0.07, "bus": "ambient", "every": [8, 18], "lowpass": 6000, "pan": 0.7, "pitch": [0.9, 1.1]},
    "amb_ship_bell": {"files": ["ambience/gen_bell_ship.ogg"], "vol": 0.06, "bus": "ambient", "every": [25, 50], "lowpass": 5000, "pan": 0.7},
    "amb_wood_creak": {"files": seq("ambience/gen_creak_", range(3), "{}"), "vol": 0.05, "bus": "ambient", "every": [10, 22], "lowpass": 4000, "pan": 0.7, "pitch": [1.3, 1.6]},
    "amb_blizzard": {"files": ["ambience/gen_blizzard_loop.ogg"], "vol": 0.13, "bus": "ambient", "loop": True, "lowpass": 4000, "gust": 0.6},
    "amb_wolves": {"files": seq("ambience/gen_howl_", range(3), "{}"), "vol": 0.06, "bus": "ambient", "every": [20, 40], "lowpass": 3000, "pan": 0.7, "pitch": [0.9, 1.1]},
    "amb_ice_crack": {"files": seq("ambience/gen_ice_", range(3), "{}"), "vol": 0.07, "bus": "ambient", "every": [14, 30], "lowpass": 6000, "pan": 0.7},
    "amb_desert_wind": {"files": ["ambience/gen_desert_loop.ogg"], "vol": 0.11, "bus": "ambient", "loop": True, "lowpass": 4000, "gust": 0.4},
    "amb_sand_hiss": {"files": seq("ambience/gen_gust_", range(3), "{}"), "vol": 0.05, "bus": "ambient", "every": [10, 22], "lowpass": 6000, "pan": 0.7, "pitch": [1.2, 1.5]},
    "amb_vultures": {"files": seq("ambience/gen_vulture_", range(3), "{}"), "vol": 0.06, "bus": "ambient", "every": [18, 35], "lowpass": 4000, "pan": 0.7},
}
ANNOUNCER = ["fight", "round1", "round2", "round3", "round4", "round5", "final_round", "finish_him", "finish_her",
             "fatality", "animality", "flawless", "wins", "vs", "draw", "double_ko", "name_attila", "name_dzich",
             "name_sarka", "attila_wins", "dzich_wins", "sarka_wins", "name_behemoth", "behemoth_wins", "realms", "p1_wins", "p2_wins",
             "excellent", "outstanding", "superb", "brutal",
             "choose", "tournament", "ready", "begin", "game_over", "continue", "mortal", "time", "victory", "defeat",
             # mechaniky 2026-12-11
             "overkill", "infantality", "truce", "mercy", "counter", "punish", "first_blood", "reversal", "deflect", "escape",
             "guard_crush", "bone_breaker", "death_blow", "bloodlust", "sizzle", "prove", "dizzy", "challenger", "kombo",
             "breaker", "arena_kill", "wood", "stone", "iron", "obsidian", "crystal", "congratulations", "endurance"]


def main():
    ev = dict(EVENTS)
    for k in ANNOUNCER:
        ev[f"ann_{k}"] = {"files": [f"{V}{k}.ogg"], "vol": 1.0, "bus": "voice", "pitch": [1, 1]}
    man = json.load(open(os.path.join(OUT, "manifest.json"), encoding="utf-8"))
    have = {s["file"] for s in man["sounds"]}
    missing = [f for e in ev.values() for f in e["files"] if f not in have]
    if missing:
        raise SystemExit("chybí v datasetu: " + ", ".join(missing))
    doc = {"about": "Událost hry -> varianty souborů (náhodně, s rozptylem výšky). Vyrábí tools/sfx/bank.py.",
           "events": ev}
    with open(os.path.join(OUT, "bank.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    used = {f for e in ev.values() for f in e["files"]}
    print(f"událostí {len(ev)}, souborů {len(used)}, {sum(os.path.getsize(os.path.join(OUT, f)) for f in used) // 1024} kB")


if __name__ == "__main__":
    main()
