# Lekce MORTAL (ověřené, s rozsahem a důkazem; max 40 řádků)

- **Mocap CMU 14 (boxer) je levák** – bez zrcadlení klipů 14_xx ukazovala postava záda (pánev 112° od čáry
  chodidel). Rozsah: továrna postav. Důkaz: journal 2026-12-09, `tools/fighters/movelib.py` SOUTHPAW.
- **Prázdné makro cíle MakeHuman** (průměrné svaly/váha) shodí morfování; přeskakovat prázdné. Rozsah: mh.py.
- **Okno úderu z mocapu měřit natažením zápěstí od ramene**, ne vzdáleností ruky od pánve (jinak jsou všechny
  snímky „natažené“). Rozsah: render.py. Důkaz: t_data (aktivní snímky v mezích, LP ≤ 6).
- **Karty z 3D + přesvícení v numpy** stačí na náladu arény (noc, sníh, podzim, oheň) bez nového renderu;
  kompozice 7 s, render karet jednou. Rozsah: arény. Důkaz: tools/arenas, náhledy v DENIK.
- **Podlaha z dírkové kamery**: f(y) = (y − 180)/156 je lineární v y, MK2 řádkový posun v stage.js je přesný.
- **Poly Haven:** kloppenheim_02_puresky = noc s měsícem (az 35,5°, el 17°); modely nad ~120 MB (stromy) Blender v 2 GB nedá.
- **Zvuky: Ogg Opus 40 kb/s** je asi o polovinu menší než Vorbis q2; Chromium/Electron dekóduje (test smoke).
- **Zkracování jmen souborů nechat konec** (číslo varianty), jinak se soubory tiše přepíšou (42 kroků → 1).
  Důkaz: test/unit/t_sfx.mjs (jedinečná jména, soubor na disku = záznam v manifestu).
- **Licence balíčku ověřit na stránce OGA** (VoiceBosch = CC-BY-SA → ne); kenney.nl ze sandboxu 403, zrcadla na OGA.
- **Electron bez GPU (Xvfb, CI)**: WebGL je na černé listině → `--use-angle=swiftshader
  --enable-unsafe-swiftshader`; pro hráče `ignore-gpu-blocklist`. Důkaz: CI windows 785e956 (42 fps SwiftShader).
- **gh v sandboxu nemá token**; CI číst přes `git fetch origin +refs/heads/ci-results:refs/remotes/origin/ci-results` (samotné `git fetch origin ci-results` dá v klonu s jednou větví jen FETCH_HEAD; 2026-12-24).
- **Smyčka dlaždic s krokem `šířka − překryv`** musí končit při malém zbytku (zbytek ≤ překryv = nekonečná smyčka).
- **Prohlížečové skripty spouštět z kořene repa** (harness servíruje relativní `dist/`), jinak TimeoutError.
- **Časovače patří do kroku simulace, ne do draw()** (nápisy, dozvuk zdraví): na 60 Hz chyba není vidět, na 144 Hz
  zmizí 2,4× dřív, při krokování nikdy. Rozsah: HUD a vše, co odpočítává. Důkaz: test/unit/t_hud.mjs.
- **Prohlídka se snímky potřebuje pevné semínko zápasu** (`app.matchSeed`), jinak každé spuštění ukáže jiný boj.
  Rozsah: tools/qa/tour.mjs. Důkaz: dvě spuštění 2026-12-10 se lišila (46 vs 0 částic v témže okně).
- **Canvas 2D jde v Node nahradit záznamníkem (Proxy)**: kreslení textur a logika částic se pak testují bez
  prohlížeče a ReferenceError chytí jednotkový test. Rozsah: fx, font. Důkaz: test/unit/t_fx.mjs.
- **Boty přes bosou nohu MakeHuman**: Laplace ani Taubin po hranách prsty nesmažou; prostorový průměr bodů
  v kouli 5 cm (spec `smooth`) ano. Rozsah: továrna postav. Důkaz: Dzich 2026-12-10 (náhled před/po).
- **Srst v Blenderu**: `factor_random` je absolutní (m), `roughness_1` taky; násobit `normal_factor` a délkou
  srsti, jinak metrové chlupy. Rozsah: tools/beasts. Důkaz: strážce v test/unit/t_beasts.mjs.
- **Tvor z kostry se Skin nemá hlavu** (větvení dělá konvexní obal); SDF z kuželů a elipsoidů s hladkým spojem
  ano. Tvar ladit v hlíně (`--clay`, 2 s/snímek), srst až pak. Důkaz: tools/beasts 2026-12-10, náhledy v DENIK.
- **Znaménko posunu animace hlídat testem**: pack počítal rychlost chůze se znaménkem (−42 px/s) a 2 dny nikdo
  neviděl, že walkF jde dozadu. Rozsah: továrna postav. Důkaz: t_data (směr chůze, klouzání ±15 %), 2026-12-11.
- **Pohyb ladit na kostře, ne v Cycles**: posing.py + preview.py ukáže všechny sprity za 2 s; render 4 postav ~13 min.
- **Frame data měřit simulací, ne odhadovat z dat**: smrtící rána a 3 údery Behemotha minuly soupeře, ačkoli
  data vypadala správně. Rozsah: bojovníci, Forge. Důkaz: test/unit/t_framedata.mjs (177 kontrol), 2026-12-12.
- **Předměty na nerovný tvar pokládat paprskem** (`K.drop`), ne vzorcem tvaru: šrot visel 0,15·s nad hromadou.
  Rozsah: tools/arenas. Důkaz: scrapyard 2026-12-12 (náhled před/po).

