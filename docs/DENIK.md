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

## 2026-12-10 – vlastní fantasy, angličtina, polorealistická krev (Kristína)

**Zadání (Ondřejovy tři volby):** téma b) vlastní fantasy se jmény „Bigot Attila Devast“, „Behemoth“, „Dzich“;
krev a) přehnaná, ale polorealistická; jazyk: všechno anglicky včetně hlasatele.

**Vzniklo:**
- Název „MORTAL – Blood of the Realms“. Bigot Attila Devast na těle Bivoje, Dzich na těle Šárky (výchozí
  mapování, čeká na potvrzení), Behemoth zatím jen jméno a hlášky hlasatele. Nové popisy a jména pohybů.
- Arény přejmenované na The Weeping Falls a Frost Citadel (i složky a továrna).
- Celé UI anglicky (menu, volby, panel F10, dev nástroje, pauza, seznam pohybů, credits). Hlasatel hlásí
  jména a vítěze jménem; „Dzich“ jde přes IPA `dzˈɪx`, jinak ho Kokoro četl „dí-zič“.
- Krev: tmavé přechody bez komiksového obrysu, víc drobných kapek, šmouhy rychlých kapek, mlha z rány,
  kaluže, které se slévají a tmavnou; Fatality s kusy masa, zlomenými kostmi a žebry.
- Oprava HUD: nápisy a dozvuk zdraví běžely na vykreslených snímcích, nápisy se překrývaly; šipky ve Volbách
  chyběly v písmu. Nový test `t_hud`, prohlídka `tools/qa/tour.mjs`.

**Naučila jsem se:**
- Časovač v `draw()` je chyba, kterou hra na 60 Hz monitoru neukáže; odhalí ji až krokování nebo jiný monitor.
- Prohlídka se snímky musí mít pevné semínko zápasu (`app.matchSeed`), jinak každé spuštění ukáže jiný boj.
- Spodní hák zasáhne jen do ~45 px mezi středy; v prohlídce proto postavy stojí na 42 px.

## 2026-12-10 večer – Dzich, Behemoth, Behemoth's Lair, 3D šelmy (Kristína)

**Zadání (Ondřejovy odpovědi 20:11):** postavy 2/5, pozadí 3/5, písmo 2/5 (grafika později); Attila = silák,
Dzich = buran se slovanskými rysy a mastnými vlasy; Behemoth = nehratelný boss na konci turnaje; krve víc a jako
realistický komiks; delší hák; dál Behemoth, třetí aréna, 3D Animality; dodat herní zip.

**Vzniklo:**
- Hák dosáhne ~78 px (box ruky `grow`, aktivní od peak-2), krev ×2,2 s tuší, proudy, korunkou a krvácením.
- První zip (lokální electron-builder `--win zip` bez úprav exe, 145 MB) poslaný hned po háku a krvi.
- Dzich: MakeHuman s 30 cíli obličeje a těla, 15 pramenů vlasů a převislý knír z trubek, rudý nos, strniště,
  tílko, boty bez prstů. Behemoth: obr (macro výška 1,0), rohy a kly z trubek, žhnoucí oči, suknice, železo.
- Id `bivoj` → `attila`; hlasatel: Attila, Dzich (IPA), Vesna (prozatímní jméno kopiňačky).
- Behemoth's Lair z karet Poly Haven (rock_face, namaqualand_cliff, bull_head, gothic_statue, stone_fire_pit)
  a HDRI the_sky_is_on_fire; částice `ember`.
- Šelmy: první verze z kostry hran (Skin + dělení) vypadala jako chlupaté klobásy bez hlavy (1–2/5), přestavěla
  jsem je na SDF z anatomických primitiv (marching cubes, srst s délkou po částech těla). Vlk, kanec i medvěd
  jsou teď poznat na první pohled; medvěd se nevešel na plátno → širší plátno a hlídání přesahu.
- Šelma dopadá tlamou na oběť (kotva atlasu je pod plecí, tlama ~40 px před ní).
- Žebříček s bossem (6 příček) přetékal přes nadpis → rozestup příček podle počtu.
- Prohlídka: Animality všech tří šelem (medvěd ve sněhu, kanec v doupěti, vlčice u vodopádu), žebříček,
  VS s bossem, boj s Behemothem; testy 10/10, CI a druhý zip po commitu.

**Sebehodnocení:** šelmy ~3/5 (tvar sedí, srst světlá kvůli zadnímu světlu; v tmavé aréně působí bledě),
Dzich a Behemoth jsou čitelní, ale render postav zůstává ~2/5 podle Ondřeje – grafiku řešíme později.

**Naučila jsem se:**
- Boty přes bosou nohu MakeHuman: Laplace ani Taubin po hranách prsty nesmažou (jsou to nízké frekvence sítě);
  prostorový průměr v kouli 5 cm ano.
- Srst v Blenderu: `factor_random` u vlasů je absolutní (m/s), ne podíl délky. Při `hair_length` 0,05 m dělá
  0,25 metrové chlupy (vlk jako mrak); násobit `normal_factor`. Stejně drsnost `roughness_1` je v metrech.
- Render jednoho bojovníka (266 snímků, 24 vzorků, 640×512) trvá ~7,5 min, obr na větším plátně ~15 min.
- Tvor z kostry se Skin modifikátorem nemá hlavu (větvení uzlů dělá konvexní obal); SDF z kuželů a elipsoidů
  s hladkým sjednocením dá anatomii za stejnou práci. Tvar ladit nejdřív v hlíně (Workbench, 2 s/snímek),
  srst až potom (s 12 vzorky ~6 s/snímek).

## 2026-12-11 noc – pohyby a prostředí podle Ondřejovy kritiky (Kristína)

**Ondřej (2026-12-10 23:28):** bojovníci chodí pozpátku; salta a skoky nepřirozené; otočka bojovnice „jako
uklízečka v invalidním důchodu“; prostředí hlučné a rušivé; zvuky bojovníků 3/5; postavy nudné, pohyby
dotáhnout (Blender); spodní hák hrůza; otočka s vysokým kopem ostuda; vstávání 3× déle, než má. Oceňuje počet
spritů (4/5), menu a velikost arén.

**Příčiny (změřené):**
- Chůze vpřed měla v datech posun −42 px/s (úseky 14_01 prohozené) a hra posouvala 2,4× rychleji, než kroky stíhaly.
- Vstávání: ležení 26 snímků + 9 spritů po ~39 snímcích (5 s mocapu, přehrávání 1,6×) = ~4 s na zemi.
- Hák, podmet a salta byly ručně skládané pózy (podřep + IK ruky, rotace celého těla o 300–360°), otočka kata
  mawashi geri bez otočky.
- Prostředí: šum vodopádu a silného větru −17 až −18 dBFS, těžiště 1,9–2,6 kHz, na 35–45 % a bez hudby.

**Vzniklo:**
- `posing.py` (póza každého spritu bez bpy, sdílená renderem) a `preview.py` (kostra postavy za sekundy):
  pohyby se ladí v náhledu, render až potom. Nové volby animace: výslovné snímky mocapu, `blend_in/out` do střehu
  (slerp kostí), `airborne`, `lift`, navržené časování `ticks` (pack je bere z movelib, stačí přebalit).
- Chůze: smyčky boxerského přísunu vybrané hledáním švu (< 7 cm) a stálé rychlosti (14_02 2667–2731 vpřed,
  14_01 3901–4007 vzad); hra přehrává chůzi tak, aby kroky stíhaly posun (`walkRate`), chůze o ~20 % pomalejší.
- Otočka s kopem = tornádo kop (CMU 88_06), salta ze skutečného salta vzad (87_03, vpřed pozpátku), hák = tělo
  z výskoku (118_01) + klíčovaná dráha pěsti s ohnutým loktem a protočením ramen (Catmull-Rom), podmet klíčovaný
  (zadní noha obloukem po zemi, opora ruky, předklon), vstávání ze zad (140_08) za 33 snímků + ležení 14.
- Prostředí: podklad přes dolní propust (vodopád 700 Hz, vítr 900 Hz s poryvy) o ~20 dB tišší, občasný hrom /
  gong / hluboký řev; výchozí hlasitost prostředí 0,6.
- Testy: směr chůze, klouzání ±15 %, čas na zemi 30–51 snímků, prostředí tiché a s občasnými zvuky.
- `tools/qa/anim_gif.py` (GIF před / po v herním čase) a `tools/qa/moves.mjs` (pohyby ve hře po snímcích).

**Slepé uličky:** breakdance (CMU 85_12, 85_14) jako podmet vypadá jako sezení na zemi; boxer v CMU 14 nemá
čitelný hák (detekované „háky“ byly direkty); výskok s natažením (14_08, 13_10) má malý odraz bez nápřahu.


## 2026-12-11/12 – redesign postav, 12 arén, 52 mechanik, Forge (Kristína)

**Ondřej (2026-12-11 02:35):** otočka s kopem (b), chůze (a), další kolo pohybů (d) všechno, prostředí (b)+(c);
„pokračuj mnohem, mnohem dál; hloubkový redesign postav“, 12 dalších arén (seznam témat), vlastní interní editor
na generování spritů, povrchů, kulis, pohybů, předmětů, animací, útoků, efektů; aspoň 40 technik a principů
z MK a SF jako parafráze, do hloubky a otestované. 2026-12-11 08:24 a 2026-12-12 17:50: „pokračuj“.

**Vzniklo:**
- Postavy: sada kostýmů `costume.py` (skořepina z kůže, kožešina částicemi, pásy po povrchu se cvočky, třásně,
  nárameníky s hroty, okovy a řetězy, vlasy z trubic), materiály s hrboly, 124 barev ve 7 skupinách, sRGB barvy,
  kontrastnější světla, `lookdev.py` (náhled kostýmu z více úhlů). Nové klíčované pohyby: zásahy (vysoko, do těla,
  v podřepu), blok a zásah do bloku, vyhození a pád, hod, vítězství, úvod, posměch, omráčení, úklona, odraz.
- 12 arén ze 3D scén po pásech hloubky (`scene3d.py` + `kit_geo.py`, `kit_mat.py`, `polyhaven.py`), pohyb po renderu
  (`motion.py`: mlha s `pulse`, `sway`, třpyt hvězd, dýchání záře). Líné načítání arén (VS obrazovka, v GPU ≤ 3).
- 52 mechanik z MK a SF (`docs/MECHANIKY.md`), `mechanics.js` + `states2.js`, konstanty `MECH`, události `mechfx.js`.
- Forge (F1): Moves (frame data simulací, úprava zásahů, export), Arena (náhled kódem hry), Mechanics, Factory
  (`tools/forge/forge.py`, `server.mjs`, `npm run forge`); `docs/FRAMEDATA.md` (`npm run frames`), `docs/FORGE.md`.
- Zvuky prostředí syntézou (`ambgen.py`, 63), tišší staré smyčky, prostředí se nenačítá při startu, 27 hlášek.
- Testy: `t_mech` 56, `t_mech2` 20, `t_framedata` 177, `test/browser/forge.mjs`, arény s pamětí GPU.

**Chyby nalezené měřením frame dat:** smrtící rána minula stojícího soupeře (zásah jen na vrcholu háku);
Behemothovy údery LP2, HP, HP2 přelétly 15–45 px nad Dzichovou hlavou → IK pěsti na 1,58 m + `hitMod` (delší dosah).

**Slepé uličky:** předklon trupu jako jediná oprava úderů obra (pěst níž jen o 10–25 px); modely stromů Poly Haven
914 a 465 MB (pád Blenderu); řetězy přes Skin; skály `rock_face` (visely); sudá tloušťka Solidify (jehly).

## 2026-12-24 – uzavření sešny (Kristína)

**Ondřej (12:38):** „Proveď shrnutí: session-handoff“, dodržovat SW STANDARDS, zapsat do logu, doporučit, co učesat,
další kroky a co prověřit, aktualizace skillů, paměť v repu, startovní prompt; „Tuto sešnu uzavřeme.“

**Stav:** repo beze změny od 8e96d3c (12 dní), CI Windows bez chyb. Audit std S1: průměr plnění 1,00 po doplnění
podmínek ke dvěma neúspěchům (J2) a čerstvé statistice (H4); bez regrese. Do repa přibyl `shell/HRAJ.txt`
(dřív jen v zipu; opravený popis režimu Versus).

**Doporučení (TODO.md → Další):** 1. prověřit hraním a na T460, 2. učesat bez nových funkcí (balení zipu jedním
příkazem, ai.js 105 ř., testy továren místo odkazů na zdroj, profily kvality, klávesy z jedné tabulky),
3. obsah (8 arén ze seznamu, mimino, Forge s boxy).

**Ze STANDARDS od minula (lekce jiných projektů, týkají se MORTALu):** otisk partií před přestavbou deterministické
simulace (Dinferno); klávesy a nápověda z jedné tabulky (Dinferno); stejné jméno souboru + jiný obsah → stará
verze z paměti prohlížeče (Dinferno); očekávané hodnoty v testech brát z dat (Soustava 200).
