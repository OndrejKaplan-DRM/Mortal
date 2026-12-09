# Pravidla pro každou sešnu (MORTAL)

Krátké schválně. Podrobnosti v `docs/`.

## Na začátku

1. Přečti `.std/lessons.md`, sekci Varování v `.std/digest.md`, pak `TODO.md` a konec `docs/DENIK.md`.
2. `python3 <STANDARDS>/scripts/std.py session start "co dnes" --repo .`
3. Zdrojová data továren nejsou v gitu: `python3 tools/fetch_sources.py` (MakeHuman MPFB2, CMU mocap, zvuky).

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

## Pravidla

- Zdroj je `src/` a `tools/`; `dist/` a `assets/fighters/*/atlas_*.png` se needitují ručně (továrna).
- Simulace je deterministická: žádné `Math.random` v `src/fight`, `src/core`; náhoda přes `rng.js`.
- Frame data jsou zdroj pravdy, animace je jen pohled (docs/ANALYZA.md, 5× proč).
- Nová nastavitelná hodnota jde do `src/settings.js`.
- Pokus, rozhodnutí, chyba s příčinou → `std.py log …` hned, ne na konci.
- Před commitem: `npm test` a `std.py check --ratchet`.
- Repo je veřejné: jen CC0/CC-BY/OFL a vlastní výstupy, každý soubor v `credits.json` nebo `assets/sfx/manifest.json`.

## Standardy

Skill a globální deník: `github.com/OndrejKaplan-DRM/STANDARDS`. Na konci každé sešny přenést
`.std/journal.jsonl` do `STANDARDS/denik/journal/mortal.jsonl` (spojením, ne přepsáním), `std digest --global`, push.

## Na konci

`std.py session end "shrnutí"`; nové lekce do `.std/lessons.md` (max 40 řádků celkem); zápis do `docs/DENIK.md`.
