# Changelog

Formát podle Keep a Changelog, verze podle SemVer (MAJOR rozbije uložené hry nebo formát, MINOR přidá, PATCH opraví).

## [Nevydáno]

### Přidáno
### Změněno
### Opraveno

## [0.1.0] – 2026-12-09

### Přidáno
- Engine: pevný krok 60 Hz, deterministická simulace, stavový automat bojovníka, frame data jako zdroj pravdy,
  příkazy s tolerancí (B,F+HP; D,DF,F+LP; F,F,F+HP …), hitboxy/hurtboxy/pushboxy, hitstop, škálování komba,
  penalizace opakování, chip damage, žonglování, hody, projektily; kola na 2 výhry, FINISH HIM/HER, Fatality,
  Animality, 5 úrovní AI, turnaj (žebříček), trénink s figurínou.
- Grafika: WebGL2, logické rozlišení 640×360, celočíselné zvětšení, paletové sprity s alternativními kostýmy,
  komiksová krev a kosti, otřesy, záblesky, 10 vrstev kulis s paralaxou, vodopádem, mlhou, větrem, sněhem,
  listím a ohněm, perspektivní podlaha (MK2).
- Bojovníci Bivoj (266 spritů) a Šárka (264 spritů) z továrny MakeHuman + CMU mocap + Cycles.
- Arény Dívčí skok a Zimní Vyšehrad z továrny karet (Poly Haven CC0) a kompozice v numpy.
- Zvukový dataset 1356 zvuků (OpenGameArt CC0/CC-BY, hlasatel Kokoro-82M, vlastní syntéza), banka 78 událostí,
  smyčky prostředí arén.
- Vývojářské nástroje: boxy (F2), zpomalení a krok (F3/F4), inspektor (F6), trénink (F7), editor spritů (F8),
  prohlížeč zvuků (F9), záznam a přehrání vstupů, panel std-shell (F10) s nastavením, ovládáním a O aplikaci.
- Přenosný obal Electron 45 (celá obrazovka, kiosk), CI na Windows s přenosným exe a kontrolním spuštěním.
- Testy: příkazy, data bojovníků, deterministická simulace dvou AI a dokončovacích pohybů, arény, zvuky,
  prohlížeč (načtení, zápas, dekódování zvuků, snímky arén).
