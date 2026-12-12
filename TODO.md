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

## Další
- [ ] Ondřej: zahrát a ohodnotit postavy po redesignu a nové arény (1–5), hlavně Behemothovy údery v předklonu
- [ ] Zbylé arény ze seznamu: Zéland, Maroko, středověká mučírna, jeskyně (parafráze Kyrandie), hladomorna,
      opuštěná dračí sluj, Brány hlubin (parafráze Morie), aréna podle Dooma (vlastní pojetí)
- [ ] Infantality: skutečné mimino (sprity) místo zmenšení
- [ ] Forge: náhled pohybu s boxy přímo v záložce Moves, úprava receptů kostýmu bez Pythonu
- [ ] Arény ze 3D scén: přepočítat `sway` jen na vegetaci (v džungli kmitá i kámen idolu, pokud je v pásu)
- [x] Chůze (byla pozpátku), vstávání (~4 s → 0,8 s), hák, otočka s kopem, podmet, salta, skok – 2026-12-11
- [ ] Postavy: zásahové reakce, hod, vítězství, střeh a úvod jsou pořád ručně skládané pózy → mocap (CMU 13/14,
      141_14, 143_23) nebo pečlivě klíčované jako nový hák; otočka při přeskoku soupeře
- [ ] Prostředí: poslechem ověřit nový mix (podklad + gong / hrom / řev); hudba ze Suno ho stejně překryje
- [ ] Hudba ze Suno (Ondřej) → assets/music/music.json
- [ ] 3. až 16. bojovník (seznam kandidátů v docs/DESIGN.md)
- [ ] Měření na T460: #bench, atestace F2
- [ ] Arény z karet: doladit podzimní les (méně oparu), druhý vodopád nebo kaskádu, kouř z komínů města
- [ ] Zvuky: poslechem ověřit výběr banky (vybráno podle měřených vlastností, ne uchem)
- [ ] Hlasy bojovníků: výkřiky podle postavy (Behemoth hlubší, zvířecí)
