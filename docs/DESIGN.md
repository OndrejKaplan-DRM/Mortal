# MORTAL – návrh hry a enginu

Stav: návrh v0.1 (2026-12-09, Kristína). Rozhodnutí se zapisují do `.std/journal.jsonl` (`std log dec`),
tady je jejich souhrn. Rozbor variant, konzilium, 5× proč a FAQ jsou v `docs/ANALYZA.md`.

## 1. Co stavíme

Mlátička 1 na 1 ve stylu Mortal Kombat 1 a 2: digitalizovaně vypadající lidé, tvrdý spodní hák,
pět tlačítek, krev, Fatality. Přenosný program pro Windows, který se spustí rovnou přes celou obrazovku.

| Cíl | v0.1 (tato sešna) | Cíl projektu |
|---|---|---|
| Bojovníci | 3 hratelní (Bigot Attila Devast, Dzich, Vesna) + boss Behemoth, každý ≥ 256 spritů | 16 |
| Arény | 15 (3 z karet: Weeping Falls, Frost Citadel, Behemoth's Lair; 12 ze 3D scén, 2026-12-11) | 20 |
| Vrstvy kulis | až 12, aspoň 3 pohyblivé | 12 |
| Zvuky | dataset ≥ 512 s licencemi | + hudba ze Suno od Ondřeje |
| Výkon | 60 fps na Lenovo T460 (HD 520) | totéž |

Téma (rozhodnutí Ondřeje 2026-12-10): **vlastní fantasy „Blood of the Realms“**, hra celá anglicky včetně
hlasatele, krev přehnaná, ale polorealistická (oddíl 3).

| Jméno | Tělo a styl | Interní id | Stav |
|---|---|---|---|
| Bigot Attila Devast | vousatý silák ze stepí, rváč; Thunder Uppercut, Animality kanec | `attila` | hotový (266 spritů) |
| Dzich | vesnický buran: zdůrazněné slovanské rysy, pivní břicho, dlouhé mastné vlasy, knír; hod džbánem, výpad hlavou, Skull Crusher, Animality medvěd | `dzich` | hotový (266 spritů) |
| Vesna (prozatímní jméno) | kopiňačka lesních klanů, rychlá; Spear Storm, Animality vlčice | `sarka` | hotová (264 spritů) |
| Behemoth | boss na konci turnaje, nehratelný: rohatý obr 2,5 m, šedozelená kůže, žhnoucí oči, kly; Quake Stomp, Bull Rush; nejde hodit, dostává 72 % poškození, rozdává 130 % | `behemoth` | hotový (266 spritů) |

Rozhodnutí Ondřeje 2026-12-10 večer: Attila = silák, Dzich = nové tělo („akcentované slovanské rysy, buran,
delší mastné vlasy“), Behemoth = boss na konci turnaje. Kopiňačka zůstává jako třetí hratelná s prozatímním
jménem Vesna (id `sarka` se přejmenuje, až bude jméno jisté). Postavy jsou vlastní, žádná převzatá z MK.
Bossové jsou v `roster.json` → `bosses` (ve výběru nejsou), `fighter.json` → `boss`, `lair` (aréna), staty
`dmgMul`, `defense`, `noThrow`.

## 2. Technologie

| Vrstva | Volba | Proč (alternativy v ANALYZA.md) |
|---|---|---|
| Jazyk a běh | JavaScript (ES moduly), WebGL 2, Web Audio | Ondřejovy nástroje, testy v Playwrightu, rychlá iterace |
| Sestavení | esbuild → `dist/game.html` + `dist/assets/` | jeden zdroj, jeden příkaz (std A1) |
| Přenosný obal | Electron, složka `Mortal/` s `Mortal.exe`, okno `fullscreen` + `kiosk` | celá obrazovka bez gesta uživatele, stejný Chromium všude |
| Sestavení pro Windows | GitHub Actions `windows-latest` + snímky a protokol do větve `ci-results` | lekce PDF-boy: cílový systém v CI |
| Tvorba spritů | Python + Blender 5.3 (bpy z PyPI) + Cycles CPU | render 640×512 za 2,2–2,6 s |
| Tvorba kulis | Python (numpy, Pillow) + Blender + CC0 textury a HDRI (Poly Haven, ambientCG) | konzistentní „fotografický“ styl |
| Zvuky | stažení CC0/CC-BY (OpenGameArt) + vlastní syntéza, převod do Ogg Opus | manifest s původem každého souboru |

## 3. Obraz

- **Logické rozlišení 640 × 360** (16 : 9). Na FullHD celé násobky ×3, na 1366 × 768 ×2 s okrajem,
  jinak „ostré bilineární“ zvětšení (nejdřív celý násobek nejblíž, pak lineárně) – pixely nemihotají.
- Bojovník měří ve stoji asi **165 px** (MK1 měl ~110 px na 254 řádků). Pro HD jde vyrenderovat sprity
  2× a nastavit `pxPerUnit: 2`; engine kreslí do framebufferu `640·k × 360·k`.
- **Paletové sprity** jako v MK: textura indexů (R8) + textura palet (256 × N). Výměna palety = alternativní
  kostým, záblesk zásahu, spálení, zmrznutí. Palety se tvoří po materiálech (kůže, látka A/B, vlasy, kov),
  takže látku jde přebarvit beze změny kůže.
- Pole má **2,5 obrazovky = 1600 jednotek**. Kamera sleduje střed mezi bojovníky, bojovníci se neoddálí
  víc než šířka obrazovky minus okraj.
- **10 vrstev kulis** s faktorem posunu (0 = nebe, 1 = podlaha, > 1 = popředí), každá s vlastními
  komponentami: posun textury (vodopád, mraky), kmitání (větve ve větru), částice (sníh, listí) v hloubce
  vrstvy. Podlaha s perspektivou: každý řádek podlahy se posouvá jinou rychlostí (rastrový trik MK2/SF2).
- Krev přehnaná, ale polorealistická (2026-12-10): tmavé odstíny s přechodem a slabým leskem místo komiksového
  obrysu; hodně drobných kapek a málo velkých (×1,6 proti datům pohybu), rychlé kapky jako šmouhy, u silných
  zásahů rudá mlha z rány; kapky na zemi se slévají do kaluží, které s věkem tmavnou (srážení); Fatality
  rozhazuje kusy masa, zlomené kosti a žebra, které zůstanou ležet. Volba Blood: full / mild / off.

## 4. Simulace

- **Pevný krok 60 Hz**, deterministická (seedovaný RNG, žádný `Math.random` v logice), vykreslení s rAF.
  Všechny časy v datech jsou ve snímcích (1 snímek = 1/60 s). Zastavení zásahu (hitstop) a zpomalení
  řídí globální časovač, ne jednotlivé objekty.
- Pořadí snímku: vstup → příkazy → stavové automaty → pohyb → tlačení těl (pushbox) → zásahy (obě strany
  najednou, výměna úderů je možná) → efekty → kamera → zvuk.
- **Boxy**: pushbox (tělo, nedovolí projít), hurtbox (kde mě jde zasáhnout, 3–6 na snímek: hlava, trup,
  ruce, nohy), hitbox (útok, jen v aktivních snímcích). Boxy počítá továrna spritů z kostry
  (promítnuté kosti), editor spritů je umí ručně upravit.

### 4.1 Stavový automat bojovníka

```
          ┌──────────── Idle ◄───────────────┐
 vstup →  │ Walk F/B · Run · Crouch · Block   │  (ovladatelné stavy)
          │ Jump (Up/Flip F/Flip B)           │
          ├──── Attack(move) ── Recovery ─────┤  (fáze: startup → active → recovery, okna zrušení)
          ├──── AirAttack ── Land ────────────┤
 zásah →  ├──── HitStun (high/low/crouch/air) ┤  (juggle počítadlo)
          ├──── Knockdown → Lie → GetUp ──────┤  (sweep, uppercut launch, throw)
          ├──── BlockStun ────────────────────┤
 kolo →   └──── Dizzy (Finish) · Victory · Defeat · Fatality(attacker/victim) · Animality
```

Každý stav: `enter`, `update`, `exit`, příznaky (`ctrl`, `air`, `crouch`, `invuln`, `canBlock`).
Útoky jsou data (`fighter.json` → `moves`), stav Attack je jeden obecný.

### 4.2 Útok jako data

```json
"uppercut": {
  "anim": "uppercut", "input": "D+HP", "from": ["crouch"],
  "seq": [[0,3],[1,3],[2,2],[3,2],[4,4],[5,6],[6,6]],
  "hits": [{ "seqFrames": [3,4], "limb": "R_hand", "damage": 180, "chip": 12,
             "height": "high", "hitstop": 14, "hitstun": 0, "knock": "launch",
             "launch": [2.5, -11], "blood": "heavy", "sfx": "hit_heavy" }],
  "whiff": { "extraRecovery": 10 },
  "cancel": []
}
```

### 4.3 Pravidla souboje (MK1/MK2 s úpravami)

| Pravidlo | Hodnota v0.1 |
|---|---|
| Zdraví | 1000 |
| Kola | 2 vítězná, časovač 99 s |
| Blok | tlačítko BLOK (jako MK), nízký útok se blokuje v podřepu |
| Poškození při bloku (chip) | 3–12 podle útoku |
| Nejtvrdší jednotlivý úder | spodní hák (D+HP) 180 = 18 % |
| Podmet (B+LK) | nízký, poráží; horní otočka (B+HK) vysoká, odhazuje |
| Kombo | zrušení normálů do speciálů, žonglování: max 3 zásahy ve vzduchu |
| Penalizace | chybný úder +10–20 snímků zotavení; škálování komba 100/85/72/61/52…, min 40 %; opakovaný stejný úder do 2 s −15 % za opakování; blok ubírá chip |
| Finish | po rozhodujícím kole „FINISH HIM/HER“, 5 s na Fatality/Animality ve správné vzdálenosti |
| Mechaniky z MK a SF | 52 parafrází (counter, deflect, fury, breaker, omráčení, odrazy, smrtící rána, Overkill, Mercy, …): `docs/MECHANIKY.md`, konstanty `MECH` v `src/config.js` |
| Frame data | změřená simulací: `docs/FRAMEDATA.md` (`npm run frames`), živě Forge › Moves |

### 4.4 Ovládání (přemapovatelné, výchozí)

| Akce | Hráč 1 (numerická + kurzor) | Hráč 1 (notebook) | Hráč 2 |
|---|---|---|---|
| Pohyb | šipky | W A S D | šipky / gamepad |
| HP / LP | Num7 / Num4 | U / J | gamepad |
| HK / LK | Num9 / Num6 | O / L | gamepad |
| BLOK | Num5 (i Num8) | I / K | gamepad |
| BĚH | Num0 | Space | gamepad |

Rozložení odpovídá automatu MK (HP nad LP vlevo, BLOK uprostřed, HK nad LK vpravo).
T460 nemá numerickou klávesnici, proto druhá sada; gamepad přes Gamepad API.

## 5. Obsah a data

```
assets/
  fighters/<id>/fighter.json     ruční: jméno, staty, pohyby, příkazy, speciály, Fatality
  fighters/<id>/sprites.json     generované: atlas, snímky, kotvy, boxy, palety, animace
  fighters/<id>/atlas_N.png      generované: indexy palety (šedotónové PNG)
  beasts/<druh>.png, beasts.json  generované: šelmy Animality (RGBA, snímky řev/skok/trhání)
  arenas/<id>/arena.json         ruční+generované: vrstvy, komponenty, podlaha, hudba, ambient
  arenas/<id>/*.png|webp         generované vrstvy
  sfx/<kategorie>/*.ogg          dataset zvuků, assets/sfx/manifest.json (původ, licence)
  music/                         Suno od Ondřeje (credits.json: tarif, datum)
tools/
  fighters/ mh.py rig.py bvh.py animlib.py movelib.py posing.py build.py render.py pack.py  → sprites.json, atlas
            preview.py: kostra cílové postavy pro každý sprite bez Blenderu (sekundy; body.json z render.py --body-only)
  qa/       anim_gif.py: GIF „před / po“ z git verze a pracovní kopie v herním čase (chůze s posunem)
  arenas/   fetch_ph.py cards.py props.py → karty; compose.py + arena_<id>.py (paint, sky, water, floor) → vrstvy
  sfx/      packs.py dataset.py (OGA) · tts.py (hlasatel) · synth.py (gong, rány) · bank.py → bank.json
  beasts/   species.py (anatomie, pózy) + sdf.py (SDF → síť) + build.py (srst, Cycles) → assets/beasts
```

### 5.1 Arény

Kamera: horizont na řádku 180, rovina bojovníků 336, 88,2 px na metr (bojovník 1,9 m = 168 px), ohnisko
554 px. Vrstva s paralaxou f má šířku 640 + 960·f (pokryje celé pole 2,5 obrazovky). Předmět stojící na zemi
s paralaxou f patří na řádek 180 + 156·f, takže vrstvy i podlaha sedí na jednu dírkovou kameru.

| Prvek vrstvy (arena.json) | Co dělá |
|---|---|
| `factor`, `y`, `repeat` + `scroll` | paralaxa; dlaždicová vrstva se posouvá i sama (mraky, řeka) |
| `sway {amp, freq, rows}` | kmitání ve větru po 12 pruzích, horní víc, síla podle poryvů |
| `flow [{rect, src, speed}]` | tekoucí výřez (vodopád; záporná rychlost = nahoru) |
| `glow [{rect, src, base, amp, freq}]` | blikající záře (oheň, okna) |
| `anim [{rect, src[], ticks}]` | snímková animace (plameny) |
| `pulse {base, amp, freq}` | dýchání alfy celé vrstvy (mlha) |
| `type: floor`, `far`, `near` | perspektivní podlaha posouvaná po řádcích (MK2) |
| `front` | popředí kreslené přes bojovníky |
| `fighterTint`, `ambient`, `particles` | nasvícení bojovníků (násobení), smyčky zvuku prostředí, sníh/listí |

Výroba: 3D modely CC0 (Poly Haven) se vyrenderují jako karty (RGBA, normála, maska materiálu); kompozice je
v numpy a náladu (soumrak, noc, sníh, podzim, oheň) dělá z normál bez nového renderu. Vrstvy jsou paletová PNG
(128 barev, Bayer).

**3D scény po pásech hloubky (2026-12-11, `tools/arenas/scene3d.py`).** Scéna v Blenderu se vyrenderuje po pásech:
předmět patří do pásu s faktorem f a stojí ve vzdálenosti Z0/f − Z0 za rovinou bojovníků (Z0 = 6,28 m), takže pás
sedí na paralaxu i na podlahu. Ostatní pásy jsou pro kameru skryté, ale vrhají stíny a svítí. Mlha a hvězdy po pásech,
plameny a záře jako animované části, modely Poly Haven CC0 (seznam `tools/arenas/sources3d.json`). Pohyb po renderu
(`tools/arenas/motion.py`, recept `META["motion"]`): dýchající mlha (nové vrstvy s `pulse`), kmitání vegetace, třpyt
hvězd, dýchání polární záře a koróny. Smrt v aréně: `kill: chasm | acid` (The Chasm, Acid Vat).

| Aréna | Předobraz (parafráze) | Smrt v aréně | Částice |
|---|---|---|---|
| The Chasm | most nad propastí (MK1 The Pit) | propast | jiskry |
| Acid Vat | kyselinová lázeň (MK2 Dead Pool) | kyselina | zelené bubliny |
| Ash Cathedral | gotický chrám | — | popel |
| Silent Temple | tichý chrám v horách | — | listí |
| Emerald Jungle | prales s idolem a řekou | — | pyl |
| Red Plains | povrch Marsu se stanicí | — | prach |
| Sunward Rim | povrch Merkuru proti Slunci | — | prach, třpyt hvězd |
| Venus Furnace | povrch Venuše, láva | — | jiskry |
| Scrapyard | skládka s jeřábem | — | jiskry |
| Old Harbor | přístav za soumraku | — | prach |
| Frozen Taiga | sibiřská tajga, polární záře | — | sníh |
| Dune Sea | Sahara se sochou | — | písek |

Paměť GPU: aréna 1,7–3,2 Mpx (7–13 MB); načítá se až pro zápas na VS obrazovce, v paměti nejvýš 3 (`main.js` getStage).

Behemoth's Lair (`behemoths-lair`, doupě bosse): ústí jeskyně se stalaktity, za ním hořící nebe (HDRI
the_sky_is_on_fire) a sopky se stružkami lávy, lávové jezero (flow + záře), kamenný trůn s býčí hlavou mezi
dvěma gotickými sochami, kmitající řetězy, podlaha z ohořelé a popraskané země s lávovými žilami, dvě ohniště
(plameny + záře), krápníky v popředí, stoupající jiskry (`particles: ember`).

### 5.2 Zvuk

Dataset `assets/sfx/` (≥ 512, nyní 1356 zvuků, 7,8 MB, Ogg Opus mono): balíčky z OpenGameArt pod CC0 a CC-BY
(seznam a licence v `tools/sfx/packs.py`, soubor po souboru v `manifest.json`), hlasatel syntézou Kokoro-82M
(Apache-2.0) a vlastní syntéza (gong, rány, dron). CC-BY-SA, GPL a OGA-BY se nepoužívají.
Banka `bank.json`: událost → varianty (náhodná volba, rozptyl výšky, minimální odstup). Sběrnice: hudba,
efekty (i hlasy bojovníků a UI), hlasatel (ztlumí hudbu), prostředí arény. Prostředí je tichý podklad, ne hlavní
zvuk: smyčky přes dolní propust (`lowpass` 260–6000 Hz, hlasitost ≤ 0,25, vítr v poryvech `gust`) a občasné
vzdálené zvuky s náhodným rozestupem (`every` [min, max] s, `pan`, `pitch`): hrom u vodopádů, gong v citadele,
hluboký řev v doupěti. Bez hudby jinak hraje jen šum (Ondřej 2026-12-10: „hlučné a rušivé“).

## 6. Režimy a obrazovky

Titul → Hlavní menu (Arkáda/Turnaj, Proti hráči, Trénink, Nastavení, Vývojář*) → Výběr bojovníka →
Mapa turnaje → VS → Boj (kola, Finish) → Výsledek. *Vývojář jen v dev režimu (`#dev`, přepínač v nastavení).

Turnaj: žebříček soupeřů (ostatní hratelní, zrcadlový zápas, stínoví soupeři o obtížnost výš) a na konci
boss Behemoth v Behemoth's Lair (na VS ho hlasatel ohlásí jménem a zařve). 5 obtížností AI.

Animality: bojovník zařve a promění se ve 3D šelmu (kanec Attila, vlčice Vesna, medvěd Dzich): řev
(stand, roar0/1), skok na oběť (run0–3), trhání (bite0/1). Šelmy vyrábí `tools/beasts`: `species.py` skládá
tělo ze zaoblených kuželů a elipsoidů podle anatomie (kyčel, plec, krk, lebka, čenich, čelist na kloubu, uši,
ocas, nohy po článcích – prstochodec vlk a kanec, medvěd chodí celým chodidlem), `sdf.py` je hladce spojí
a převede na síť (marching cubes, Taubin), `build.py` přidá srst částicemi (Principled Hair, délka a hustota
po primitivech: límec, hřeben, ocas delší, čenich a tlapy kratší), žhnoucí oči, kly a zuby a renderuje
v Cycles. Výška těla je ve všech snímcích jako ve stoji (ve skoku se vznáší). `--clay` = náhled tvaru za sekundy.
Plátno 270×150 px na snímek, kotva pod plecí; build hlásí přesah okraje (`clipped`, hlídá t_beasts).

## 7. Vývojářské nástroje (pro Ondřeje i pro mě)

| Nástroj | Klávesa (dev režim) | Co umí |
|---|---|---|
| Panel std-shell | F10, ⚙ | nastavení, ovládání, O aplikaci, fps a p95, test cyklu |
| Boxy | F2 | hurt (modrá), hit (červená), push (zelená), kotvy |
| Zpomalení / krok | F3 / F4 | 1/4 rychlosti, krok po snímku |
| Inspektor | F6 | stav, snímek pohybu, vstupní buffer, zdraví, škálování komba |
| AI za hráče 2 / trénink | F7 | figurína: stát, blokovat, skákat, opakovat |
| Editor spritů | F8 | animace, snímky, cibulová slupka, úprava boxů a časování, export JSON |
| Prohlížeč zvuků | F9 | zvuky, kategorie, přehrání, licence |
| **Forge** | F1 | frame data ze simulace a úprava zásahů, náhled arény, konstanty mechanik, spouštění továren (`docs/FORGE.md`) |
| Záznam vstupů | Ctrl+R / Ctrl+P | deterministický záznam a přehrání (i pro testy) |
| `window.__mortal` | — | háček pro testy: stav, vstupy, krokování |

## 8. Výkonové rozpočty (T460, HD 520)

| Metrika | Rozpočet |
|---|---|
| Kreslení | ≤ 40 volání na snímek (dávkování spritů po atlasu) |
| Textury | ≤ 96 MB (2 bojovníci × atlasy, aréna ≤ 13 MB, v paměti nejvýš 3 arény) |
| Simulace | ≤ 2 ms na krok |
| Snímek p95 | ≤ 16,7 ms (60 fps) |
| Start | ≤ 3 s do menu |

## 9. Licence a původ

Repo je **veřejné**. Používáme jen CC0, CC-BY (s uvedením v O aplikaci) a vlastní výstupy. Nic z MK ani SF
(sprity, zvuky, jména, loga). MakeHuman data CC0, pohyby CMU (volné užití, nesmí se prodávat samotná data),
zvuky viz `assets/sfx/manifest.json`, souhrn v `credits.json`.
