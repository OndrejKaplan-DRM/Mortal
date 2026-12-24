# Pravidla pro každou sešnu (MORTAL)

Krátké schválně. Podrobnosti v `docs/`.

## Na začátku

1. Přečti `.std/lessons.md`, sekci Varování v `.std/digest.md`, pak `TODO.md` a konec `docs/DENIK.md`.
2. `python3 <STANDARDS>/scripts/std.py session start "co dnes" --repo .`
3. Zdrojová data továren nejsou v gitu: `python3 tools/fetch_sources.py` (MakeHuman MPFB2, CMU mocap, zvuky).
4. Blender pro továrny: bpy 5.2.2 ve venv (`MORTAL_BPY`, jinak `/home/claude/venv-bl/bin/python`); Poly Haven se stahuje sám do `/home/claude/cache/ph` (`MORTAL_PH_CACHE`), modely nad 120 MB nebrat.

## Kde co je

| Otázka | Soubor |
|---|---|
| Co se dělá teď | `TODO.md` |
| Návrh, formát dat, pravidla souboje | `docs/DESIGN.md` |
| Proč (konzilium, 5× proč, slepé uličky) | `docs/ANALYZA.md`, `.std/journal.jsonl` (`dec`) |
| Deník sešn | `docs/DENIK.md` |
| Kde je který modul | `docs/MAP.md` (generuje `std.py map`) |
| Pohyby a frame data | `assets/fighters/common.json`, `assets/fighters/<id>/fighter.json` |
| Výroba postav | `tools/fighters/` (movelib.py = knihovna animací, specs/ = těla a kostýmy) |
| Továrny jedním vstupem | `python3 tools/forge/forge.py list` (postava, pohyb, aréna, zvuky, frame data); Forge ve hře F1 (`docs/FORGE.md`) |
| Arény ze 3D scén | `tools/arenas/scenes/<id>.py` (recept, `META["motion"]`) → `scene3d.py` + `kit_geo.py`, `kit_mat.py`, `motion.py` |
| Mechaniky z MK a SF | `docs/MECHANIKY.md` (52, test u každé), konstanty `MECH` v `src/config.js` |
| Frame data | změřená simulací: `src/dev/framelab.js`, `docs/FRAMEDATA.md` (`npm run frames`), hlídá `t_framedata` |

## Pravidla

- Zdroj je `src/` a `tools/`; `dist/` a `assets/fighters/*/atlas_*.png` se needitují ručně (továrna).
- Simulace je deterministická: žádné `Math.random` v `src/fight`, `src/core`; náhoda přes `rng.js`.
- Frame data jsou zdroj pravdy, animace je jen pohled (docs/ANALYZA.md, 5× proč).
- Nová nastavitelná hodnota jde do `src/settings.js`.
- Pokus, rozhodnutí, chyba s příčinou → `std.py log …` hned, ne na konci.
- Před commitem: `npm test` a `std.py check --ratchet`.
- Po změně pohybu nebo boxů: `npm run frames` a `t_framedata` (každý pohyb musí zasáhnout stojícího soupeře).
- Texty kreslené bitmapovým písmem jen ze znaků `ALL_CHARS` (`src/render/font.js`); symboly mimo písmo kreslit čarami (`SYMBOLS`).
- Repo je veřejné: jen CC0/CC-BY/OFL a vlastní výstupy, každý soubor v `credits.json` nebo `assets/sfx/manifest.json`.

## Standardy

Skill a globální deník: `github.com/OndrejKaplan-DRM/STANDARDS`. Na konci každé sešny přenést
`.std/journal.jsonl` do `STANDARDS/denik/journal/mortal.jsonl` (spojením, ne přepsáním), `std digest --global`, push.

## Na konci

`std.py session end "shrnutí"`; nové lekce do `.std/lessons.md` (max 40 řádků celkem); zápis do `docs/DENIK.md`.
