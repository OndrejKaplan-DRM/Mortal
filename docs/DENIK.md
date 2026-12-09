# Deník sešn MORTAL

Strojový deník (pokusy, rozhodnutí, chyby s příčinou) je `.std/journal.jsonl`, výtah `.std/digest.md`.
Tady je lidské shrnutí každé sešny: co vzniklo, co se naučilo, co zůstalo.

## 2026-12-09 – založení projektu (Kristína)

**Zadání:** mlátička ve stylu Mortal Kombat 1–2, digitalizovaní bojovníci (> 256 spritů), 10 vrstev kulis,
přenosný běh přes celou obrazovku, nástroje pro vývojáře, dataset ≥ 512 zvuků, standardy a deník.

**Vzniklo:**
- Návrh a rozbor (docs/DESIGN.md, docs/ANALYZA.md: konzilium, 5× proč, mentální modely, FAQ).
- Engine v0.1: pevný krok 60 Hz, deterministická simulace, stavový automat, frame data jako zdroj pravdy,
  příkazy s tolerancí, hitboxy/hurtboxy, kola, FINISH HIM/HER, fatality a animality, 5 úrovní AI, WebGL2
  s paletovými sprity, dev nástroje F2–F9, panel std-shell.
- Továrna bojovníků: MakeHuman (CC0) + pohyby CMU → Cycles → paletové sprity. Bivoj 266 a Šárka 264 spritů.
- Továrna arén: karty z 3D modelů Poly Haven (CC0) + kompozice v numpy. Dívčí skok (soumrak, vodopád, listí)
  a Zimní Vyšehrad (noc, měsíc, sníh, ohně), obě po 10 vrstvách, 19 volání kreslení na snímek.
- Zvukový dataset 1356 zvuků (60 balíčků OGA, CC0/CC-BY) + hlasatel Kokoro + syntéza; banka 78 událostí.
- Testy `npm test`: příkazy, data bojovníků, deterministická simulace dvou AI, arény, zvuky, prohlížeč.

**Naučila jsem se (podrobně v journal):**
- Boxer z CMU (subjekt 14) je levák – bez zrcadlení klipů ukazovala postava záda.
- Poly Haven `kloppenheim_02_puresky` je noční nebe s měsícem, ne denní obloha.
- Podlaha z dírkové kamery dává paralaxu řádku lineární v y, takže řádkový posun z MK2 je přesný.
- Ogg Opus 40 kb/s je pro zvuky asi o polovinu menší než Vorbis q2 a Chromium ho dekóduje.
- Zkracování jmen souborů musí nechat konec (číslo varianty), jinak se soubory tiše přepíšou.

**Slepé uličky:** stahování z kenney.nl (proxy 403, Kenney je zrcadlený na OGA); hlasatelé VoiceBosch
(CC-BY-SA, pravidlo repa je vylučuje); dlaždicování hradby se zbytkem ≤ 2 px (nekonečná smyčka).
