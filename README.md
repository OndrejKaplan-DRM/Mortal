# MORTAL – Krvavé pověsti

Mlátička 1 na 1 ve stylu Mortal Kombat 1 a 2: digitalizovaně vypadající postavy z českých pověstí,
pět tlačítek, tvrdý spodní hák, komiksová krev, Fatality a Animality. Přenosný program pro Windows,
který se spustí rovnou přes celou obrazovku; pro vývoj běží i v prohlížeči.

Stav: **v0.1 (prototyp, etapa S1)** – 2 bojovníci (Bivoj, Šárka, každý přes 256 spritů), 2 arény po 10
vrstvách (Dívčí skok – podzimní soumrak s vodopádem; Zimní Vyšehrad – noc, sníh, ohně), engine se stavovým
automatem, AI s 5 obtížnostmi, turnaj, zvukový dataset 1356 zvuků s hlasatelem, vývojářské nástroje.
Cíl: 16 bojovníků, 20 arén.

## Spuštění

```text
npm install
npm run build          src/ + assets/ → dist/
npm run serve          http://localhost:8080  (#dev zapne vývojářský režim)
```

Přenosná verze pro Windows: `shell/` (Electron 45). Každý push do `main` sestaví v GitHub Actions
`MORTAL-<verze>-portable.exe` (jeden soubor, bez instalace, naběhne přes celou obrazovku; Alt+F4 nebo menu
Konec) – stáhnout z Actions → windows-portable → Artifacts. Snímek z kontrolního spuštění na Windows je ve
větvi `ci-results` (`windows/`). Místně: `npm run build` a `npm run shell` (okno: `--windowed`).

## Ovládání (přemapovatelné, F10 → Ovládání)

| Akce | Numerická + šipky | Notebook |
|---|---|---|
| Pohyb, skok, podřep | šipky | W A S D |
| HP / LP | Num7 / Num4 | U / J |
| HK / LK | Num9 / Num6 | O / L |
| Blok | Num5 (Num8) | I / K |
| Běh | Num0 | mezerník |

Spodní hák D+HP, podmet B+LK, horní otočka B+HK, hod LP zblízka. Speciály a Fatality: pauza → Seznam pohybů.

## Build, testy, továrny

```text
npm test                              jednotkové testy (Node) + test v prohlížeči (Playwright, SwiftShader)
python3 tools/fetch_sources.py        zdrojová data továren postav (MakeHuman, CMU mocap) do cache
python3 tools/fighters/render.py ID   továrna spritů (Blender 5.3 bpy, Cycles)
python3 tools/fighters/pack.py ID     palety, atlas, boxy → assets/fighters/ID/
python3 tools/arenas/fetch_ph.py      modely, HDRI a textury Poly Haven (CC0) do cache
python3 tools/arenas/cards.py         karty objektů (Cycles: barva, normála, maska)
python3 tools/arenas/compose.py [ID]  vrstvy arén + arena.json (--preview DIR = náhledy kamery)
python3 -I tools/sfx/dataset.py       dataset zvuků z balíčků OpenGameArt (seznam a licence v packs.py)
python3 tools/sfx/tts.py              hlasatel (Kokoro-82M) · synth.py vlastní zvuky · bank.py banka událostí
```

## Struktura

```text
src/        engine a hra (moduly do ~600 řádků): core, render, fight, stage, audio, ui, dev
assets/     data hry (sprity, arény, zvuky, písma) – odvozené skripty z tools/
tools/      továrny (postavy, arény, zvuky), build, kontrolní archy
test/       unit/ a browser/
docs/       DESIGN.md, ANALYZA.md, DENIK.md, MAP.md
shell/      přenosný obal Electron
.std/       deník, výjimky, atestace (sw-standardy)
```

## Autoři a licence

Ondřej Kaplan (zadání, směr), Kristína (Claude, Anthropic) – kód a továrny. Použitá díla třetích stran
viz `credits.json` (MakeHuman CC0, CMU mocap, OpenGameArt CC0/CC-BY, písma OFL). Licence kódu: viz `LICENSE`.
