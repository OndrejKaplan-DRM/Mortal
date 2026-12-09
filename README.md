# MORTAL – Krvavé pověsti

Mlátička 1 na 1 ve stylu Mortal Kombat 1 a 2: digitalizovaně vypadající postavy z českých pověstí,
pět tlačítek, tvrdý spodní hák, komiksová krev, Fatality a Animality. Přenosný program pro Windows,
který se spustí rovnou přes celou obrazovku; pro vývoj běží i v prohlížeči.

Stav: **v0.1 (prototyp, etapa S1)** – 2 bojovníci (Bivoj, Šárka, každý přes 256 spritů), 2 arény,
engine se stavovým automatem, AI s 5 obtížnostmi, turnaj, vývojářské nástroje. Cíl: 16 bojovníků, 20 arén.

## Spuštění

```text
npm install
npm run build          src/ + assets/ → dist/
npm run serve          http://localhost:8080  (#dev zapne vývojářský režim)
```

Přenosná verze pro Windows: `shell/` (Electron), sestavení v GitHub Actions, výsledek je složka `Mortal/`
s `Mortal.exe`, která naběhne přes celou obrazovku.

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
npm test                         jednotkové testy + test v prohlížeči (Playwright, SwiftShader)
python3 tools/fighters/render.py ID   továrna spritů (Blender 5.3 bpy, Cycles)
python3 tools/fighters/pack.py ID     palety, atlas, boxy → assets/fighters/ID/
python3 tools/arenas/build.py ID      vrstvy arény
python3 tools/sfx/build.py            dataset zvuků + banka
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
