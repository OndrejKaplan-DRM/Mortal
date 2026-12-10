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

## Další
- [ ] Postavy: doladit sweep a horní otočku, vyrobit vlastní zásahové animace z mocapu, otočku při přeskoku
- [ ] Hudba ze Suno (Ondřej) → assets/music/music.json
- [ ] 3. až 16. bojovník (seznam kandidátů v docs/DESIGN.md)
- [ ] Měření na T460: #bench, atestace F2
- [ ] Arény: doladit podzimní les (méně oparu), druhý vodopád nebo kaskádu, kouř z komínů města
- [ ] Zvuky: poslechem ověřit výběr banky (vybráno podle měřených vlastností, ne uchem)
- [ ] Spodní hák zasáhne jen do ~45 px mezi středy (zblízka ano, na 55 px mine) – ověřit pocit při hraní
- [ ] Hlasy bojovníků: výkřiky podle postavy (Behemoth hlubší, zvířecí)
