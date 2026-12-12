# Changelog

Formát podle Keep a Changelog, verze podle SemVer (MAJOR rozbije uložené hry nebo formát, MINOR přidá, PATCH opraví).

## [Nevydáno]

### Přidáno (sešna 2026-12-11/12)
- **12 nových arén** ze 3D scén po pásech hloubky (`tools/arenas/scene3d.py`, recepty `tools/arenas/scenes/`):
  The Chasm (most nad propastí, smrt v aréně), Acid Vat (kyselina, smrt v aréně), Ash Cathedral (gotický chrám),
  Silent Temple, Emerald Jungle, Red Plains (Mars), Sunward Rim (Merkur), Venus Furnace, Scrapyard, Old Harbor,
  Frozen Taiga (Sibiř), Dune Sea (Sahara). Pohyb po renderu (`tools/arenas/motion.py`): dýchající mlha, kmitání
  vegetace, třpyt hvězd, polární záře. Arény se načítají až pro zápas (VS obrazovka), v paměti GPU nejvýš 3.
- **Hloubkový redesign postav**: sada kostýmů `tools/fighters/costume.py` (kožešina částicemi, pásy po povrchu,
  cvočky, třásně, nárameníky, okovy, řetězy, vlasy z trubic), materiály s hrboly a drsností, 124 barev palety
  v 7 skupinách (kůže, vlasy, látka A/B, kůže, kov, doplněk), barvy kostýmů v sRGB, kontrastnější světla.
- **Nové pohyby** (klíčované v `movelib.py`): zásahy vysoko, do těla, v podřepu, hod, vítězství, úvod, posměch,
  omráčení, blok a zásah do bloku, vyhození a pád, úklona, odraz; otočka s kopem jako nízká MK2 otočka po zemi.
  Behemoth se do úderů předklání (jinak by pěst přeletěla nad hlavou běžného soupeře).
- **52 mechanik z MK a SF (parafráze)**, seznam a testy v `docs/MECHANIKY.md`: counter, punish, deflect, únik z hodu,
  úskoky, běh, fury a zesílené speciály, breaker, bloodlust, omráčení, rozbití krytu, pancíř, odrazy od zdi a země,
  smrtící rána, dial-a-kombo, reversal, drtivý úder, první krev, hod ve vzduchu, posměch, Overkill, Mercy,
  Infantality, Truce, smrt v aréně, medailony, vytrvalostní kolo, Prove Your Strength, runové kódy, Continue,
  Challenger, stínový soupeř, trénink s frame daty.
- **Forge** – interní dílna (dev režim, F1; `docs/FORGE.md`): frame data změřená simulací s úpravou zásahů živě
  a exportem, náhled arény kódem hry (vrstvy, kamera, částice, zvuky, paměť), konstanty mechanik živě, spouštění
  továren (`tools/forge/forge.py`, `npm run forge`). `docs/FRAMEDATA.md` z `npm run frames`.
- Zvuky prostředí syntézou (`tools/sfx/ambgen.py`, 63 zvuků): vítr, vánice, vlny, řeka, hmyz, ptáci, racci, vrány,
  vlci, psi, zvony, sbor, kapky, řetězy, bublání, hučení, praskání ledu a kovu; tiché smyčky + občasné zvuky.
- 27 nových hlášek hlasatele (Overkill, Mercy, Truce, Infantality, Bone Breaker, First Blood, …) a 20 zvuků mechanik.
- Testy: `t_mech` (56), `t_mech2` (20), `t_framedata` (každý pohyb zasáhne, nízké jde vykrýt v podřepu, výhoda
  na blok v mezích), `test/browser/forge.mjs`, prohlížečový test arén s pamětí GPU.

### Opraveno (sešna 2026-12-11/12)
- Smrtící rána minula stojícího soupeře (zásah jen na vrcholu háku) – odhalilo měření frame dat.
- Behemothovy údery LP2, HP a HP2 přelétly nad hlavou běžného soupeře.
- Prostředí: starší smyčky o 30 % tišší; zvuky prostředí se nenačítají při startu (start rychlejší).
- Runy na VS obrazovce, šipky ve výpisu vstupů tréninku a „≤“ v seznamu pohybů se kreslily jako „?“ (písmo je
  nemá): runy a šipky se kreslí čarami do atlasu písma, test hlídá znaky i z dat bojovníků.
- Seznam pohybů v pauze se s novými povely (15 řádků) nevešel nad patičku.

### Přidáno
- Dzich: nový bojovník (vesnický buran se zdůrazněnými slovanskými rysy, pivním břichem, dlouhými mastnými vlasy
  a knírem): Jug Toss (džbán jako střela, při zásahu střepy), Headbutt Rush, Fatality Skull Crusher, Animality medvěd.
- Behemoth: boss na konci turnaje (nehratelný), rohatý obr 2,5 m s žhnoucíma očima a kly; Quake Stomp, Bull Rush,
  nejde hodit, dostává 72 % poškození, rozdává 130 %. Na VS ho hlasatel ohlásí a zařve. `roster.json` → `bosses`.
- Aréna Behemoth's Lair: doupě v hoře s hořícím nebem, lávovým jezerem, stalaktity, trůnem s býčí hlavou,
  sochami, řetězy, ohništi a lávovými žilami v podlaze; stoupající jiskry (nový druh částic `ember`).
- Animality s 3D šelmami (kanec, vlčice, medvěd) místo siluet: továrna `tools/beasts` – tělo jako SDF
  z anatomických primitiv (lebka, čenich, otevírací čelist, uši, hrb, ocas, nohy po článcích; medvěd chodí
  celým chodidlem), síť přes marching cubes, srst v Cycles s délkou po částech těla (límec, hřeben, ocas),
  žhnoucí oči, kly a zuby; snímky řev / skok / trhání, nasvícení podle arény. Šelma dopadne tlamou na oběť.
- Továrna postav: vlasové prameny a knír jako zploštělé trubky (`build.tube`), lesk `coat`, žhnutí `emit`, kov,
  zvětšení těla (`scale`) a větší plátno pro obra (`canvas`), boty bez prstů (prostorové vyhlazení oblasti).
- Žebříček turnaje: příčky se zhušťují, aby se s bossem vešly pod nadpis.
- Testy `t_beasts` (i hlídání přesahu plátna), rozšířený `t_data` (boss, hratelní ≥ 3, dosah háku), prohlídka s Dzichem, žebříčkem a bossem.
- Hlášky hlasatele: jména bojovníků, vítěz jménem („Bigot Attila Devast wins!“), Behemoth, „Blood of the Realms!“
  (Dzich vyslovený přes IPA).
- `tools/qa/tour.mjs`: prohlídka obrazovek se snímky (titul, menu, volby, výběr, VS, boj, hák, Fatality,
  Animality, nápis vítěze, výsledky), deterministická (semínko 7).
- Test `t_hud`: časovače HUD na krocích simulace, nahrazování nápisů, šířka dlouhých jmen, anglické texty.

### Změněno
- Interní id: `bivoj` → `attila` (sprity, továrna, hlasatel); kopiňačka (id `sarka`) se ve hře jmenuje Vesna.
- Spodní hák dosáhne dál (~78 px mezi středy místo ~50): zásahový box ruky má `grow` (nové pole zásahu
  `[dozadu, dolů, dopředu, nahoru]`) a je aktivní už od snímku peak-2.
- Krev jako realistický komiks a víc (×2,2): tušový obrys, dva tóny s ostrým přechodem, proudy, které se trhají
  na kapky, korunka výstřiku v místě zásahu, rána po těžkém zásahu ještě krvácí; kaluže se už nemažou jako první.
- Téma: vlastní fantasy „Blood of the Realms“ místo českých pověstí. Bojovníci Bigot Attila Devast (dřív Bivoj)
  a Dzich (dřív Šárka), arény The Weeping Falls a Frost Citadel (složky `weeping-falls`, `frost-citadel`).
- Celá hra anglicky: menu, volby, panel F10, vývojářské nástroje, nápisy, seznam pohybů, popisy bojovníků, credits.
- Krev polorealistická a přehnaná místo komiksové: přechody barvy, drobné kapky a šmouhy, mlha z rány,
  kaluže, které tmavnou, kusy masa, zlomené kosti a žebra; volba Blood full / mild / off (dřív comic).

- Pohyby podle Ondřejovy kritiky (2026-12-10): otočka s vysokým kopem je točený kop ve výskoku ze skutečného
  akrobata (CMU 88_06), salta vpřed i vzad ze skutečného salta (CMU 87_03, vpřed = pozpátku), spodní hák má tělo
  z výskoku (podřep → odraz na špičky) a pěst jde obloukem s ohnutým loktem a protočením ramen, podmet je zadní
  noha nízkým obloukem zezadu dopředu s oporou ruky; skok jen ve vzduchu (bez dřepu uprostřed letu).
- Prostředí arén: tichý podklad (šum vodopádu a větru o ~20 dB tišší, přes dolní propust, vítr v poryvech)
  a občasné vzdálené zvuky – hrom u vodopádů, gong v citadele, řev v doupěti; výchozí hlasitost prostředí 0,6.
- Chůze pomalejší o ~20 % a přehrává se tak rychle, aby kroky stíhaly posun (bez klouzání).

### Opraveno
- Chůze vpřed šla dozadu a chůze vzad dopředu (prohozené úseky mocapu, „moonwalk“); hlídá t_data.
- Vstávání ze země trvalo ~3× déle, než má: ležení 26 → 8 snímků, vstávání 51 → 24 snímků (rychlejší výběr
  z CMU 140_08, začíná na zádech jako pád).
- Nápisy (FIGHT!, FATALITY, … WINS) se už nepřekrývají, nový nahradí starý.
- Časovače HUD (nápisy, dozvuk zdraví, combo) běžely na vykreslených snímcích: na 144 Hz monitoru zmizely
  2,4× dřív, při pauze krokováním vůbec. Teď běží na krocích simulace.
- Šipky hodnot ve Volbách (‹ ›) chyběly v atlasu písma (zobrazoval se „?“).
- Dlouhá jména se zmenší, aby se vešla do nápisu, na VS a do výsledků.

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
