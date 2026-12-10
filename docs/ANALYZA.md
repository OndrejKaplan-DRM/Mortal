# MORTAL – rozbor před stavbou

2026-12-09, Kristína. Přemýšlení před prvním řádkem enginu: co hru dělá hrou ve stylu MK, kde jsou
technické pasti a slepé uličky. Jistota tvrzení: ★ (1–5). Zdroje na konci.

## 1. Co jsem si ověřila (rešerše a pokusy)

| Zjištění | Jistota | Důsledek |
|---|---|---|
| MK1 má 5 tlačítek: HP, BLOK, HK nahoře, LP, LK dole | ★★★★★ | rozložení na numerické klávesnici |
| Každá postava MK1 má spodní hák (D+HP, vysoký) a podmet (B+LK, nízký) | ★★★★★ | univerzální pohyby pro všech 16 |
| V MK se při bloku ubírá malé poškození („chip“), v MK1 aspoň 3 body z 1000 | ★★★★ | zdraví 1000, chip 3–12 |
| MK2: blízký HP = speciální úder, blízký LP = hod, blízký HK/LK = koleno | ★★★★ | blízké útoky jako přepínač podle vzdálenosti |
| MK2 má žonglovací komba, hra je nepočítá | ★★★★ | počítadlo komba přidám jako volbu |
| MK3 přidal tlačítko běhu a „dial-a-combo“ | ★★★★★ | běh a řetězy úderů beru z MK3 |
| MUGEN/IKEMEN: Clsn1 = útok, Clsn2 = zranitelná oblast, HitDef = parametry zásahu | ★★★★★ | stejný model boxů a dat zásahu |
| OpenMortal (GPL) dělá parodii MK se skutečnými lidmi, logika postav v Perlu | ★★★★ | inspirace, nic nepřebírám (GPL, cizí lidé) |
| bpy 5.3.1 z PyPI běží v sandboxu; Cycles CPU 2,2–2,6 s na snímek postavy 640×512 | ★★★★★ (měřeno) | tovární výroba spritů je reálná |
| Eevee v sandboxu 65 s na snímek (softwarové EGL) | ★★★★★ (měřeno) | slepá ulička, jen Cycles |
| MakeHuman hm08 + kostra cmu_mb + váhy jsou CC0 v repu MPFB2 | ★★★★★ | realistické tělo zdarma |
| CMU mocap: karate (135: mae-geri, mawashi-geri, oi-zuki, yoko-geri, gedan-barai), box (14), akrobacie (90: salto, pády), vstávání (114) | ★★★★★ | skutečný lidský pohyb = digitalizovaný dojem |
| Retarget BVH → MakeHuman přes delty od T-pózy fungoval napoprvé (snímky v deníku) | ★★★★★ (měřeno) | pipeline postav stojí |
| OpenGameArt jde stahovat ze sandboxu; je tam 512 CC0 zvuků (Juhani Junkala), hlasatel Kenney CC0 (Fight, Round 1–5, Flawless victory…), CC0 údery qubodup | ★★★★★ | dataset zvuků |
| kenney.nl, freesound, sourceforge ze sandboxu neprojdou (403) | ★★★★★ | Kenney brát z OpenGameArt |

## 2. #ExpertiKonzilium

**Účastníci:** Herní designérka bojovek (HD), Programátor enginu (PE), Technický artista (TA),
Zvukový designér (ZD), Testovací inženýrka (TI). Každý 20 let praxe.

**HD:** MK nevyhrálo hloubkou, ale dramatem: digitalizovaní herci, obří spodní hák, krev, Fatality.
Hratelnost byla tuhá. Nechci kopírovat tuhost – chci ten dojem. Klíčové: čitelné sprity (silueta),
silný „zásah“ (hitstop 8–14 snímků, otřes obrazovky u háku), pět tlačítek bez složitých kombinací pro
začátečníka a speciály s krátkými vstupy (←→+HP). Combo omezit škálováním, jinak zabíjí zábavu.

**PE:** Bojovka stojí na snímcích, ne na animacích. Pevný krok 60 Hz, deterministická simulace, vstup
čtený na začátku kroku, buffer 8–10 snímků pro speciály. Variabilní dt by rozbilo frame data – to je
nejčastější amatérská chyba. WebGL 2 s dávkováním: dva bojovníci + 10 vrstev + částice jsou do 40
kreslení. T460 to zvládne s rezervou, pokud nebudu v každém snímku alokovat (GC záškuby).

**TA:** 16 bojovníků × 256+ spritů = přes 4 000 snímků. Ručně nereálné, takže továrna: tělo MakeHuman,
mocap CMU, kostým z materiálů, render Cycles, kvantizace do palety. Výhoda, kterou žádné kreslení nedá:
boxy a kotvy jdou spočítat z kostry. Riziko: mocap nemá všechno (podmet, zásahy, Fatality) – doplním
procedurální vrstvou (aditivní rotace kostí, pózy) a ruční korekcí v editoru.

**ZD:** Úder musí mít tři vrstvy: švih (whoosh), dopad (impact), hlas (výkřik). Každá kategorie aspoň
4–6 variant, jinak „kulometný efekt“. Hlasitost normalizovat (LUFS), jinak hlasatel přeřve hudbu.
512 zvuků je dost, když jsou kategorizované a mají metadata; jinak je to hromada.

**TI:** Pokud nepůjde zápas přehrát ze záznamu vstupů, nepůjde ho testovat. Determinismus = záznam
vstupů = regresní testy (stejný záznam → stejné zdraví a stejný stav po 3 000 snímcích). Druhá věc:
na Windows se to bude chovat jinak (zvuk, celá obrazovka, GPU) – zkouška v CI na `windows-latest`.

**Spor 1 – rozlišení.** HD chce VGA dojem (hrubé pixely), TA chce detail (FullHD). Shoda: logických
640 × 360 se zvětšením ×3 na FullHD; sprity jdou vyrenderovat i 2× (HD režim) beze změny logiky.

**Spor 2 – Electron (100+ MB) vs. Neutralino (2 MB, systémový WebView2).** PE: Neutralino je lehčí.
TI: WebView2 se liší verzí podle stroje a fullscreen bez gesta se v něm hůř hlídá. Shoda: Electron pro
vydání (stejný Chromium všude), běh v prohlížeči pro vývoj, Neutralino jako záložní cesta.

**Spor 3 – mocap vs. ruční pózy.** HD: mocap je „měkký“, MK je ostré. TA: z mocapu beru klíčové
snímky (6–12 na pohyb), ne plynulý pohyb – výsledek je ostrý jako MK, ale s lidskou váhou těla.

**Závěr konzilia:** (1) frame data jsou zdroj pravdy, animace je pohled; (2) továrna spritů s boxy
z kostry; (3) determinismus a záznam vstupů od prvního dne; (4) zvuk ve vrstvách s variantami;
(5) zkouška na Windows v CI.

## 3. #5Why – proč amatérské bojovky „nesedí v rukou“

1. **Proč** hráč cítí, že úder „nereaguje“? – Útok přijde o 2–5 snímků později, než čeká, a nekonzistentně.
2. **Proč** nekonzistentně? – Logika běží s proměnným dt podle fps, vstup se čte až při vykreslení.
3. **Proč** s proměnným dt? – Engine je postavený kolem přehrávání animací v čase, ne kolem snímků.
4. **Proč** kolem animací? – Pohyb je definovaný jako animace s „událostmi“, ne jako frame data.
5. **Proč** jako animace? – Autor začal od grafiky (sprity), ne od pravidel (snímky startu, aktivity,
   zotavení, hitstun, blockstun).

**Kořen:** datový model, kde animace řídí hru. **Náprava:** pohyb = frame data (snímky + boxy + zásahy),
animace jen ukazuje aktuální snímek; simulace na pevném kroku; vstupní buffer.

### Druhý řetěz – proč by selhala výroba spritů

1. Proč by postavy vypadaly nekonzistentně? – Každá z jiného zdroje (různé světlo, měřítko, styl).
2. Proč z jiných zdrojů? – Volné sprity bojovníků jsou pixel art, ne digitalizace; skuteční herci nejsou.
3. Proč nenatočit herce? – Bez studia a herců to v sandboxu nejde; Ondřej může později (viz FAQ 8).
4. Proč tedy ne ruční kreslení? – 4 000 snímků, k tomu ruční boxy.
5. Proč ruční boxy? – Protože sprity nemají kostru.

**Kořen:** chybí společný zdroj tvaru a pohybu. **Náprava:** jedna továrna (tělo + kostra + mocap + světlo),
boxy z kostry, jednotná kvantizace.

## 4. #MentalModels

**Occamova břitva.** Nejjednodušší cesta k MK vzhledu jsou předrenderované 2D sprity, ne 3D engine za
běhu. Three.js nepotřebuji: vlastní dávkování spritů je ~300 řádků a dělá přesně to, co je potřeba
(palety, ostré zvětšení).

**První principy.** Co je MK1? (a) realistické postavy, (b) čitelné siluety ze strany, (c) 5 tlačítek,
(d) dramatický zásah (zastavení, krev, zvuk, otřes), (e) rituál kola (Round 1, Fight, Finish him,
Fatality). Všechno ostatní je řemeslo. Měřítka kvality: reakce na vstup ≤ 3 snímky, hitstop 8–14,
čitelnost postavy na 165 px.

**Inverzní myšlení – jak projekt zaručeně zabít:**
1. vlastní kreslení 4 000 snímků → *továrna*;
2. logika závislá na fps → *pevný krok*;
3. ruční boxy → *boxy z kostry + editor jen na korekce*;
4. převzaté sprity a zvuky MK → *jen CC0/CC-BY a vlastní výroba*, repo je veřejné;
5. monolit o 8 000 řádcích → *moduly do 600 řádků, mapa projektu*;
6. žádné testy → *záznam vstupů, headless testy, CI na Windows*;
7. 16 postav naráz → *2 hotové do konce, pak po jedné stejnou továrnou*.

**Druhý řád důsledků.**
- Mocap → omezená slovní zásoba pohybů → potřebuji editor klipů a procedurální vrstvy → postavy
  sdílejí knihovnu pohybů → *odliš je tělem, kostýmem, časováním a speciály*.
- Paletové sprity → levné alternativní kostýmy (zrcadlový zápas) → ale efekty s plynulou průhledností
  jdou mimo paletu → *krev a jiskry jako zvláštní RGBA částice*.
- Electron → 100+ MB → ale nulová instalace a jistá celá obrazovka → *velikost hlídat v CI*.
- Veřejné repo → každý soubor je publikovaný → *původ a licence od prvního commitu* (`credits.json`,
  manifest zvuků).

## 5. #ELI20 – jak to uvnitř funguje (pro chytrého laika)

Hra běží jako **přesný metronom**: 60× za sekundu udělá jeden krok. V každém kroku přečte, co hráči
mačkají, a každý bojovník se podle toho posune ve svém **stavovém automatu** – to je seznam situací
(stojím, jdu, krčím se, útočím, dostal jsem ránu, ležím…) a pravidel, kdy se z jedné do druhé přejde.

Každý úder je **tabulka**: kolik snímků se nápřah chystá, kolik snímků může zasáhnout, kolik snímků
se z něj útočník vzpamatovává. Zásah se pozná tak, že **červený obdélník** útoku (pěst, noha) překryje
**modrý obdélník** soupeře (hlava, trup, nohy). Pak se obě postavy na zlomek sekundy zastaví (to dodá
ráně „váhu“), odečte se zdraví, vystříkne krev a zahraje se zvuk.

Postavy nejsou kreslené: ve 3D programu je **virtuální člověk**, kterého rozpohybují záznamy skutečných
karatistů a boxerů. Z každého pohybu se vyfotí 6–12 snímků, zredukuje se na 64 barev (jako u
digitalizovaných her z 90. let) a ze 3D kostry se rovnou spočítají obdélníky zásahů.

Pozadí je **10 průhledných fólií za sebou**. Vzdálené se posouvají pomalu, blízké rychle – oko to čte
jako hloubku. Některé fólie mají pohyblivé části: tekoucí vodu, mraky, padající sníh, listí ve větru.

## 6. Slepé uličky a pasti (předem)

| Past | Proč selže | Co místo toho |
|---|---|---|
| Eevee render v sandboxu | 65 s/snímek bez GPU | Cycles CPU, 2–3 s |
| Fullscreen API v prohlížeči hned po startu | vyžaduje gesto uživatele | Electron `fullscreen`+`kiosk`; v prohlížeči klik na „Start“ |
| Canvas 2D a palety | přebarvení po pixelech v JS | WebGL 2 shader s paletou |
| Logika v `requestAnimationFrame` s dt | nekonzistentní frame data | pevný krok s akumulátorem |
| Kopie Kenney z kenney.nl | 403 ze sandboxu | stejné balíčky na OpenGameArt |
| GPL data (OpenMortal) | nakazí licenci a jsou to skuteční cizí lidé | jen inspirace |
| Jména a vzhled postav MK | ochranné známky, autorské právo | vlastní postavy z pověstí |
| `Math.random` v logice | nejde přehrát záznam | `rng.js` se semínkem |
| Alokace v každém snímku | záškuby GC na T460 | předalokované pole, pooly částic |
| Esc pro menu | prohlížeč si ho bere (fullscreen) | menu na Enter/Backspace, panel F10 |

## 7. Programátorské výzvy

1. **Parser příkazů** se shovívavostí: ↓↘→+HP rozpoznat i při 1–2 snímcích šumu, „negative edge“ (puštění).
2. **Pořadí zásahů**: obě strany zasáhnou ve stejném snímku → výměna (trade), oba hitstop.
3. **Tlačení těl u stěny a přeskok** (cross-up): přepnutí směru jen na zemi, korekce pushboxu u okraje pole.
4. **Žonglování**: hurtbox ve vzduchu, počítadlo, gravitace v hitstunu.
5. **Hitstop a zpomalení** jako globální čas, efekty a zvuk mimo něj.
6. **AI**: 5 úrovní bez podvádění na nízkých (reakční doba 30 → 6 snímků, chyby, čtení vstupu jen na 5).
7. **Atlas a paleta**: balení obdélníků, index 0 = průhledná, palety po materiálech.
8. **Perspektivní podlaha**: posun po řádcích (shader), aby kamera „jela“ po zemi.
9. **Zvuk**: dekódování předem, pool zdrojů, ducking hudby pod hlasatelem, latence.
10. **Přenositelnost**: Electron bez instalace, nastavení vedle exe (portable), fallback do %APPDATA%.

## 8. #FAQ

1. **Proč ne skuteční herci jako v MK?** Nemám studio ani herce. Továrna je ale připravená: kdyby
   Ondřej natočil sebe nebo kamarády na zelenou stěnu, stačí nahradit render krokem „klíčování videa“.
2. **Jak dlouho trvá jeden bojovník?** Render ~300 snímků × 2,5 s ≈ 13 min v sandboxu; ladění kostýmu
   a pohybů hodiny. Engine je stejný pro všech 16.
3. **Proč 640 × 360, a ne FullHD?** Ostré pixely retro vzhledu, výkon a velikost dat. HD sprity jdou
   doplnit bez změny logiky (`pxPerUnit: 2`).
4. **Poběží to na T460 v 60 fps?** Odhad ano (≤ 40 kreslení, 640×360); ověření jen na skutečném
   stroji (`#bench`, záznam do atestace F2). Ve sandboxu se výkon neměří.
5. **Jak přidám hudbu ze Suno?** Ogg/MP3 do `assets/music/`, záznam do `credits.json` (tarif, datum),
   aréna odkazuje na skladbu v `arena.json`.
6. **Jak přidám postavu?** `tools/fighters/<id>.json` (tělo, kostým, výběr klipů, speciály) →
   `make fighter ID=<id>` → `assets/fighters/<id>/`, pohyby doladit v editoru.
7. **Je krev vypínatelná?** Ano, volba Blood: full / mild / off (od 2026-12-10 polorealistická).
8. **Proč Electron?** Celá obrazovka bez kliknutí, žádná instalace, stejný prohlížeč na každém stroji.
9. **Jak se testuje bez člověka?** Záznam vstupů → přehrání → kontrola stavu; snímky obrazovky
   v headless Chromiu; na Windows v GitHub Actions.
10. **Co když se mi nebude líbit vzhled postav?** Kostým, tělo a světlo jsou parametry v JSON; render
    běží znovu jedním příkazem. Pohyb lze vyměnit za jiný klip nebo upravit v editoru.

## Zdroje

- SuperCombo Wiki, Mortal Kombat 1 Offense / Defense (uppercut, sweep, chip): https://srk.shib.live/w/Mortal_Kombat_1/Offense
- arcade-history.com, Mortal Kombat (5 tlačítek): https://www.arcade-history.com/game/1674/
- SuperCombo Wiki, Mortal Kombat II System (blízké útoky): https://srk.shib.live/w/Mortal_Kombat_II/System
- Hardcore Gaming 101, Mortal Kombat II (žonglování): https://www.hardcoregaming101.net/mortal-kombat-ii/
- GamesRadar, Historie MK (MK3 běh, dial-a-combo): https://gamesradar.com/the-history-of-mortal-kombat/5
- Elecbyte MUGEN docs (HitDef, Clsn): https://elecbyte.com/mugendocs/tutorial4.html
- OpenMortal: https://openmortal.sourceforge.net/ , GitHub zrcadlo https://github.com/KAMI911/openmortal
- MPFB2 / MakeHuman (CC0 data): https://github.com/makehumancommunity/mpfb2
- CMU Graphics Lab Motion Capture Database: http://mocap.cs.cmu.edu/ ; BVH převod (cgspeed) https://github.com/sfd158/cmu-mocap
- OpenGameArt: 512 Sound Effects (Juhani Junkala, CC0), Voiceover Pack: Fighter (Kenney, CC0), Punch (qubodup)
