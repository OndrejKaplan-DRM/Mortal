# Lekce MORTAL (ověřené, s rozsahem a důkazem; max 40 řádků)

- **Mocap CMU 14 (boxer) je levák** – bez zrcadlení klipů 14_xx ukazovala postava záda (pánev 112° od čáry
  chodidel). Rozsah: továrna postav. Důkaz: journal 2026-12-09, `tools/fighters/movelib.py` SOUTHPAW.
- **Prázdné makro cíle MakeHuman** (průměrné svaly/váha) shodí morfování; přeskakovat prázdné. Rozsah: mh.py.
- **Okno úderu z mocapu měřit natažením zápěstí od ramene**, ne vzdáleností ruky od pánve (jinak jsou všechny
  snímky „natažené“). Rozsah: render.py. Důkaz: t_data (aktivní snímky v mezích, LP ≤ 6).
- **Karty z 3D + přesvícení v numpy** stačí na náladu arény (noc, sníh, podzim, oheň) bez nového renderu;
  kompozice 7 s, render karet jednou. Rozsah: arény. Důkaz: tools/arenas, náhledy v DENIK.
- **Podlaha z dírkové kamery**: f(y) = (y − 180)/156 je lineární v y, MK2 řádkový posun v stage.js je přesný.
- **Poly Haven kloppenheim_02_puresky = noc s měsícem** (az 35,5°, el 17°), belfast_sunset = slunce az 35°
  těsně nad obzorem, zakryté mraky (přidat vlastní kotouč).
- **Zvuky: Ogg Opus 40 kb/s** je asi o polovinu menší než Vorbis q2; Chromium/Electron dekóduje (test smoke).
- **Zkracování jmen souborů nechat konec** (číslo varianty), jinak se soubory tiše přepíšou (42 kroků → 1).
  Důkaz: test/unit/t_sfx.mjs (jedinečná jména, soubor na disku = záznam v manifestu).
- **Licence balíčku ověřit na stránce OGA** (pole License(s)); VoiceBosch = CC-BY-SA → do veřejného repa ne.
- **kenney.nl je ze sandboxu zablokovaný (403)**, Kenneyho balíčky jsou zrcadlené na OpenGameArt.
- **Electron bez GPU (Xvfb, CI)**: WebGL je na černé listině → `--use-angle=swiftshader
  --enable-unsafe-swiftshader`; pro hráče `ignore-gpu-blocklist`. Důkaz: CI windows 785e956 (42 fps SwiftShader).
- **gh v sandboxu nemá platný token**; výsledky CI číst přes `git fetch origin ci-results`.
- **Smyčka dlaždic s krokem `šířka − překryv`** musí končit při malém zbytku (zbytek ≤ překryv = nekonečná smyčka).
- **Prohlížečové skripty spouštět z kořene repa** (harness servíruje relativní `dist/`), jinak TimeoutError.
