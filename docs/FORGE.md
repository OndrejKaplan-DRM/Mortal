# Forge – interní dílna MORTAL

Ondřej 2026-12-11: „K modelování postav a spritů si navrhni vlastní interní editor pro generování spritů, povrchů,
kulis, pohybů, předmětů, animací, útoků, efektů, grafických postupů…“

Forge má dvě poloviny, protože generátory (Blender, syntéza zvuku, TTS) běží v Pythonu a hra v prohlížeči:

| Část | Kde | Co dělá |
|---|---|---|
| **Forge v hře** | dev režim (`#dev` nebo nastavení), **F1** nebo dev menu | ladí data živě nad skutečným kódem hry |
| **forge.py** | `python3 tools/forge/forge.py list / run <recept>` | jeden vstup do všech továren |
| **server** | `npm run forge` → `http://localhost:8090/?dev&forge` | hra + spouštění receptů z prohlížeče (záložka Factory) |

## Záložky ve hře

**Moves** – frame data všech pohybů vybraného bojovníka proti zvolenému soupeři, změřená simulací (`src/dev/framelab.js`):
náběh, aktivní snímky, zotavení, poškození, výhoda na zásah a na blok (KD = soupeř leží, launch = žonglování), chip.
„whiff“ = pohyb soupeře nikdy nezasáhne (chybný box nebo `grow` u zásahu). Klik na řádek otevře úpravu zásahů
(poškození, chip, hitstun, blockstun, odhoz, hitstop) a rychlosti pohybu; tabulka se hned přepočítá a změna platí i v
tréninku. Upravený pohyb se odpojí od sdílených dat `common.json` (změna se netkne ostatních bojovníků).
**Export patch** uloží jen upravené pohyby jako JSON k vložení do `assets/fighters/<id>/fighter.json` → `moves`.

**Arena** – náhled arény kódem hry (`createStage` ze `src/stage/stage.js`, kreslený do 2D plátna): kamera posuvníkem
nebo jízdou, vrstvy zapnout a vypnout (faktor paralaxy, velikost, přední vrstvy), částice, dvě postavy pro měřítko,
zvuky prostředí (smyčky i jednotlivé občasné zvuky), paměť GPU arény a druh smrti v aréně (propast, kyselina).

**Mechanics** – všechny číselné konstanty `MECH` (counter, punish, fury, stun, kryt, odraz, úskoky, běh, žonglování,
smrtící rána…) živě; Reset a Export (JSON změněných hodnot pro `src/config.js`). Vpravo seznam událostí z
`src/ui/mechfx.js` s tlačítky na hlasatele a zvuk.

**Factory** – recepty z `forge.py` s polem pro argumenty a výpisem běhu. Bez serveru ukáže, jak ho spustit.

Sprite editor (F8: snímky, cibulová slupka, boxy, časování) a zvukový prohlížeč (F9) zůstávají samostatně.

## Recepty (`python3 tools/forge/forge.py list`)

| Recept | Argumenty | Co vyrobí |
|---|---|---|
| look | `<id>` | náhled kostýmu z více úhlů (`/tmp/look_<id>.png`) – kostým bez renderu všech pohybů |
| fighter | `<id>` | všechny pohyby postavy (pokračuje po přerušení) + atlas a palety |
| anim | `<id> <anim,anim>` | jen vybrané pohyby + atlas: ladění jednoho pohybu za ~2 min |
| pack | `<id>` | jen atlas a palety z hotových renderů |
| arena | `<id>` | aréna ze 3D scény `tools/arenas/scenes/<id>.py` do `assets/arenas/<id>` |
| arena-preview | `<id>` | totéž rychle a mimo hru (`/tmp/forge-arena`) |
| ambience | — | zvuky prostředí syntézou (`tools/sfx/ambgen.py`) + banka |
| bank | — | zvuková banka z `tools/sfx/bank.py` |
| tts | `<klíč,klíč>` | hlášky hlasatele znovu |
| frames | `[id…]` | `docs/FRAMEDATA.md` ze simulace |
| build, test | — | build hry, jednotkové testy |

## Z čeho se co skládá (grafické postupy)

| Co | Zdroj (upravuje se) | Postup |
|---|---|---|
| tělo | `tools/fighters/specs/<id>.py` (makra MakeHuman) | hm08 + morfy → Blender |
| kostým | totéž, sada `tools/fighters/costume.py` | díly v klidové póze: skořepina z kůže, kožešina částicemi, pásy po povrchu, cvočky, třásně, vlasy z trubic, plechy; váhy z nejbližší kůže |
| povrch | `build.py` `material()` | Principled + šum, hrboly, drsnost; 7 skupin barev (kůže, vlasy, látka A/B, kůže, kov, doplněk) |
| pohyb | `tools/fighters/movelib.py` | klíčové pózy (trup, ruce, nohy, IK cíle) nebo CMU mocap; časování v `ANIMS` |
| útok | `assets/fighters/common.json`, `<id>/fighter.json` | frame data, boxy zásahů, řetězy, zrušení; Forge › Moves |
| sprity | `render.py` → `pack.py` | Cycles 640×512 + ID průchod → indexované atlasy, 124 barev palety |
| kulisy | `tools/arenas/scenes/<id>.py` + `scene3d.py` | 3D scéna po pásech hloubky (paralaxa), Poly Haven CC0, mlha, plameny, záře |
| předměty | `scene3d.py` (`box`, `cyl`, `rock`, `fir`, `chain`, `crystal`, `model`…) | procedurálně nebo model CC0 |
| efekty | `src/fight/fx.js`, `fxtex.js`, `src/ui/mechfx.js` | krev, jiskry, nápisy; Forge › Mechanics |
| zvuky | `tools/sfx/*.py` | dataset CC0/CC-BY, syntéza, TTS; banka událostí |
