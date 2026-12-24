# TODO

Aktuální etapa: S1 prototyp (v0.1). Podrobnosti a rozhodnutí v docs/DESIGN.md a docs/DENIK.md.

## Rozpracované (sešna 2026-12-10)
- [x] Téma vlastní fantasy, celá hra anglicky, krev jako realistický komiks
- [x] Dzich nové tělo, Behemoth boss, třetí aréna, 3D šelmy pro Animality, delší hák
- [ ] Jméno pro kopiňačku (prozatím Vesna) → pak přejmenovat id `sarka`
- [ ] Grafika (Ondřej 2026-12-10: postavy 2/5, pozadí 3/5, písmo 2/5) – dořešit později podle jeho podkladů
- [ ] Vesna: boty bez prstů jako u Dziche (spec `smooth`), pak přerendrovat
- [ ] Behemothovo doupě: kosti a lebky na zemi, kouř z ohnišť
- [x] Žebříček turnaje: příčky se zhušťují, aby se vešly pod nadpis (6 příček = 41 px); nad ~9 příček dvě řady

## Hotovo v0.1
- [x] Arény The Weeping Falls (vodopád, vítr s listím), Frost Citadel (sníh, noc) – 10 vrstev
- [x] Dataset zvuků ≥ 512 (1362) + banka událostí (81)
- [x] Přenosný balík Electron + CI na Windows
- [x] Testy (jednotkové, prohlížeč, determinismus simulace)

## Sešna 2026-12-11/12 (hotovo)
- [x] Hloubkový redesign 4 postav (sada kostýmů, materiály, 124 barev), nové pohyby: zásahy, pády, hod, vítězství, úvod
- [x] Otočka s kopem jako nízká MK2 otočka po zemi; chůze ponechána (Ondřej: a)
- [x] 12 nových arén ze 3D scén (+ mlha, kmitání, třpyt), líné načítání arén
- [x] 52 mechanik z MK a SF (docs/MECHANIKY.md) s testy t_mech, t_mech2, t_framedata
- [x] Forge (F1) + tools/forge (frame data, arény, mechaniky, továrny)
- [x] Prostředí tišší a víc zvuků (63 syntetizovaných)

## Další (stav 2026-12-24, pořadí = priorita)

### 1. Prověřit (čeká na Ondřeje nebo na stroj)
- [ ] Ondřej: zahrát zip 8e96d3c a ohodnotit 1–5: postavy po redesignu, 12 nových arén, Behemothovy údery (IK + hitMod)
- [ ] Ondřej: poslechem zvuky prostředí (63 syntetizovaných, nikdo je neslyšel), hlášky hlasatele, hlasitost smyček
- [ ] T460: FPS v nové aréně (3D pásy 1,7–3,2 Mpx) + načtení arény na VS obrazovce; atestace F2 (`std attest F2`)
- [ ] Electron: Forge (F1) a líné načítání arén mimo prohlížeč (CI kreslí jen weeping-falls)
- [ ] Runy a šipky kreslené čarami: vzhled na Windows (testováno jen v Chromiu na Linuxu)
- [ ] Mechaniky v živé hře dvou lidí: odraz (5 snímků), breaker, úskoky, běh – testy jsou jen simulace po snímcích
- [ ] Prověřit: cache prohlížeče/Electronu u atlasů a zvuků se stejným jménem po aktualizaci (lekce Dinferno 2026-12-23)

### 2. Učesat podle standardů (nová sešna, bez nových funkcí)
- [ ] Balení zipu jedním příkazem: `tools/pack_win.sh` (build → electron-builder → složka MORTAL + `shell/HRAJ.txt` → 7z)
- [ ] B2: `src/fight/ai.js` funkce 105 řádků (měkká mez 80) → rozdělit; otisk partií před a po (t_sim, shoda na bit)
- [ ] G3: 4 chyby továren mají odkaz na zdroj, ne na test (mh.py, render.py, movelib.py, arena_vysehrad.py) → testy továren v Pythonu bez Blenderu (posing.py už umí pózu bez bpy)
- [ ] F1: profily kvality v project.json (T460 nízký, herní PC vysoký) a co přepínají (vrstvy arén, částice, mlha)
- [ ] F4: dist 20,6 MB / 1672 souborů – zvuky do balíků (zvukové sprity) až při > 50 MB; zatím jen hlídat
- [ ] Moduly u meze: movelib.py 520, states.js 494, costume.py 488 řádků (cíl 600) → rozdělit dřív, než přerostou
- [ ] `std check --eslint` (přesná délka funkcí a složitost) – zatím měřeno jen odhadem z textu
- [ ] HUD a nápovědy: klávesy v HRAJ.txt, seznamu pohybů a F10 číst z jedné tabulky (input.js LAYOUTS), ne psát ručně

### 3. Obsah
- [ ] Zbylé arény ze seznamu: Zéland, Maroko, středověká mučírna, jeskyně (parafráze Kyrandie), hladomorna,
      opuštěná dračí sluj, Brány hlubin (parafráze Morie), aréna podle Dooma (vlastní pojetí)
- [ ] Arény ze 3D scén: Emerald Jungle víc pralesa (liány, kořeny), Red Plains méně mlhy a sytější, hladina kyseliny s vlnkami
- [ ] `sway` jen na vegetaci (v džungli kmitá celý pás, i kámen idolu)
- [ ] Infantality: skutečné mimino (sprity) místo zmenšení
- [ ] Forge: náhled pohybu s boxy přímo v záložce Moves; úprava receptů kostýmu bez Pythonu; rozmisťování předmětů v aréně
- [ ] Hudba ze Suno (Ondřej) → assets/music/music.json
- [ ] 3. až 16. bojovník (seznam kandidátů v docs/DESIGN.md); hlasy bojovníků podle postavy (Behemoth hlubší, zvířecí)
- [ ] Jméno kopiňačky (prozatím Vesna) → přejmenovat id `sarka`
- [ ] Arény z karet: doladit podzimní les (méně oparu), druhý vodopád nebo kaskádu, kouř z komínů města
- [x] Zásahové reakce, hod, vítězství, střeh a úvod – klíčované v movelib.py (2026-12-11/12)
- [x] Chůze (byla pozpátku), vstávání (~4 s → 0,8 s), hák, otočka s kopem, podmet, salta, skok – 2026-12-11
