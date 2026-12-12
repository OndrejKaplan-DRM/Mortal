# Mechaniky převzaté z bojovek (parafráze)

Ondřej 2026-12-11: „Přidej ze všech Mortal Kombatů a Street Fighterů techniky a principy, nápady, které můžeš převzít –
udělej jejich parafráze (alespoň 40) a implementuj je do hloubky a vše otestuj.“

Převzaté jsou **principy** (pravidla hry nejsou chráněná), ne jména, texty, grafika ani zvuky. Názvy ve hře jsou naše
(např. Overkill místo Brutality, Truce místo Friendship, Prove Your Strength místo Test Your Might, runové kódy místo
kódů na VS obrazovce). Konstanty všech systémů jsou na jednom místě: `MECH` v `src/config.js` (Forge › Mechanics je
umí měnit živě). Jak se systém ukáže hráči (nápis, hlasatel, zvuk): `MECH_FX` v `src/ui/mechfx.js`.

Testy: `test/unit/t_mech.mjs` a `t_mech2.mjs` (scénáře se vstupy po snímcích v simulaci bez grafiky; název scénáře ve
sloupci Test), `test/unit/t_framedata.mjs` (frame data všech pohybů ze simulace), `test/browser/forge.mjs`. Frame data: `docs/FRAMEDATA.md`.

## Souboj (simulace, `src/fight/mechanics.js`, `states2.js`, `combat.js`)

| # | Ve hře | Předobraz (princip) | Vstup / podmínka | Test |
|---|---|---|---|---|
| 1 | COUNTER | SF Counter Hit, MK11 Krushing Blow (část) | zásah do rozjetého útoku soupeře: +20 % poškození, delší stun | COUNTER a PUNISH |
| 2 | PUNISH | SF6 Punish Counter | zásah do zotavení soupeře: +10 %, delší stun | COUNTER a PUNISH |
| 3 | DEFLECT | SF3 Parry, MK11 Flawless Block | ťuknout BL nejvýš 5 snímků před zásahem: odraz, útočník zavrávorá | DEFLECT |
| 4 | THROW ESCAPE | SF Throw Tech, MK9 Throw Escape | LP nebo BL do 8 snímků po chycení | THROW ESCAPE |
| 5 | DASH | MKX/SF Dash | vpřed, vpřed | DASH, BACKDASH |
| 6 | BACKDASH | SF Backdash (neranitelný začátek) | vzad, vzad: 6 snímků neranitelnost | DASH, BACKDASH |
| 7 | RUN METER | MK3 Run Button | běh (RUN) ubírá měřák, řetězy z něj berou | RUN METER |
| 8 | FURY | SF Super Meter | plní se zásahy, blokem, posměchem; 3 díly | FURY, ENHANCED, BREAKER |
| 9 | ENHANCED | MK9 EX Special, SF EX | speciál s drženým BL: 1 díl fury, +35 %, odraz od země | FURY, ENHANCED, BREAKER |
| 10 | BREAKER | MK9 Combo Breaker | v hitstunu vpřed + BL: 2 díly fury, soupeř odhozen | FURY, ENHANCED, BREAKER |
| 11 | BLOODLUST | MK Rage, SF V-Trigger (princip) | pod 50 % zdraví jednou za zápas: řev, +15 % poškození, rychlejší chůze | BLOODLUST |
| 12 | STUN → DIZZY | SF Stun, MK2 Dizzy | stun měřák z poškození a komb; plný = 2 s omráčení | STUN → DIZZY |
| 13 | GUARD CRUSH | SF Alpha Guard Crush | kryt se vyčerpá blokováním: krátká bezbrannost | STUN → DIZZY, GUARD CRUSH |
| 14 | CHIP neubije | MK Chip Damage | blok bere 6 %, ale nikdy poslední bod (runa CHIP KILLS ano) | CHIP neubije |
| 15 | ARMOR | MK Boss Armor, SF4 Focus | Behemoth: vybrané útoky snesou zásah | ARMOR |
| 16 | WALL BOUNCE | MKX/SF Wall Splat | vyhozený u stěny se odrazí zpět do žonglování | WALL BOUNCE… |
| 17 | GROUND BOUNCE | MK9/SF Ground Bounce | vybrané údery (Attilův speciál) a zesílené speciály | WALL BOUNCE… |
| 18 | JUGGLE GRAVITY | MK9 Juggle Decay | každý další zásah ve vzduchu = rychlejší pád | WALL BOUNCE… |
| 19 | QUICK RISE | MK Quick Rise, SF Quick Stand | držet BL při dopadu | WALL BOUNCE… |
| 20 | DEATH BLOW | MK11 Fatal Blow | vzad, vpřed, vzad + HP pod 30 % zdraví, jednou za zápas | DEATH BLOW, t_mech2 (zasáhne) |
| 21 | DIAL-A-KOMBO | MK3 Dial-a-Kombo | řetězy (`chains` v common.json): HP2→LK, LP2→HK, LK→HK | DIAL-A-KOMBO |
| 22 | SPECIAL CANCEL | SF Special Cancel | `cancel` okno u lehkých úderů | DIAL-A-KOMBO |
| 23 | REVERSAL | SF Reversal | speciál do 3 snímků po vstávání nebo bloku | REVERSAL |
| 24 | KOMBO counter | MK Combo Meter | počet zásahů a % poškození na HUD | ruční (HUD) |
| 25 | COMBO SCALING | MK/SF damage scaling | každý další zásah komba bere méně | t_mech2 |
| 26 | REPEAT DECAY | MK Same-move Scaling | stejný úder opakovaně bere méně (nejvýš na 40 %) | t_mech2 |
| 27 | BONE BREAKER | MK11 Krushing Blow, MK9 X-Ray (princip) | hák jako counter: +40 %, zpomalení, zvuk kosti | BONE BREAKER |
| 28 | FIRST BLOOD | MK11 First Blood | první zásah zápasu: hláška, +5 % | BONE BREAKER |
| 29 | AIR THROW | SF Air Throw, MK Air Throw | LP ve vzduchu u soupeře ve vzduchu | AIR THROW… |
| 30 | TAUNT | SF Taunt, MK Taunt | dolů, nahoru + RUN: posměch, +60 fury, zranitelný | AIR THROW… |
| 31 | SIZZLE | MK2 Toasty (princip tajné hlášky) | 5 % háků, runa SIZZLE vždy | AIR THROW… |
| 32 | HEARTBEAT | MK Danger | pod 20 % zdraví tep srdce | AIR THROW… |
| 33 | SLOW-MO KO | MK11/SF Final Hit Slow-mo | smrtící zásah a drtivý úder zpomalí | OVERKILL… |
| 34 | THROWS | MK1/MK2 Throws (LP u soupeře) | hod nejde blokovat, jde z něj vymanit | t_mech2, THROW ESCAPE |

## Konec zápasu (`src/fight/finishers.js`, `game.js`)

| # | Ve hře | Předobraz | Vstup / podmínka | Test |
|---|---|---|---|---|
| 35 | FATALITY | MK1 Fatality | FINISH HIM/HER, povel podle postavy | t_sim (skripty doběhnou) |
| 36 | ANIMALITY | MK3 Animality | FINISH, povel; šelma z továrny tools/beasts | t_beasts, t_sim |
| 37 | OVERKILL | MK3 Brutality, MK2 Babality (nápad dlouhého komba) | rozhodující kolo, kombo ≥ 4 zásahy do posledního bodu | OVERKILL… |
| 38 | MERCY | MK3 Mercy | FINISH: dolů, dolů, dolů + RUN – soupeř dostane zdraví zpět, kolo pokračuje | OVERKILL… |
| 39 | INFANTALITY | MK2 Babality | FINISH: dolů, dolů, dolů + LK (zatím zmenšení, mimino je v TODO) | t_mech2 |
| 40 | TRUCE | MK2 Friendship | FINISH: dolů, dolů, nahoru + RUN – úklona, bez krve | t_mech2 |
| 41 | STAGE KILL | MK1 Pit Fatality, MK2 Stage Fatality | FINISH u propasti nebo kyseliny: dolů, vpřed, dolů + LP | t_mech2 |
| 42 | MEDAILONY | MK1/MK2 Win Medallions | ikona podle druhu výhry (F, A, O, M, T…) | AIR THROW… |
| 43 | FLAWLESS | MK Flawless Victory | výhra bez ztráty zdraví | t_mech2 |

## Turnaj a obrazovky (`src/ui/screens*.js`, `main.js`)

| # | Ve hře | Předobraz | Kde | Test |
|---|---|---|---|---|
| 44 | ENDURANCE | MK1 Endurance | dva soupeři za sebou v jednom kole (žebříček) | OVERKILL… |
| 45 | MIRROR | MK1 Mirror Match | souboj se sebou v jiné paletě | — |
| 46 | SHADE | MK2 skrytý stínový soupeř | runa SHADOW FIGHT nebo výzva po turnaji; rychlejší, černá paleta | t_mech2 (Challenger) |
| 47 | PROVE YOUR STRENGTH | MK1 Test Your Might | každý druhý zápas: mačkání tlačítek, 5 materiálů | PROVE YOUR STRENGTH |
| 48 | RUNOVÉ KÓDY | MK3 Kombat Kodes | VS obrazovka: LP/HP/LK točí runy; 9 kódů (bez krve, bez hodů, poloviční zdraví, temno, …) | PROVE…, RUNOVÉ KÓDY |
| 49 | CONTINUE | SF Continue Countdown | po prohře odpočet 9 → 0, Start = odveta | t_mech2 |
| 50 | CHALLENGER | SF „Here Comes a New Challenger“ | výzva po turnaji | t_mech2 |
| 51 | ENDING | MK Endings | příběh postavy po vítězství | — |
| 52 | TRAINING | SF Training Mode | frame data a výpis vstupů na obrazovce, F7 chování figuríny | t_mech (FRAME DATA) |

## Co z předobrazů záměrně není

- Žádné jméno, hláška, zvuk, grafika ani hudba ze sérií (vše vlastní nebo CC0/CC-BY, `credits.json`).
- Brutality jako 11tlačítková sekvence (MK3) – nahrazuje ji Overkill za kombo, čitelnější pro dva hráče u jedné klávesnice.
- X-Ray přes celou obrazovku – princip „drtivého úderu“ je v Bone Breaker (zpomalení, zvuk, nápis), bez rentgenu.
