# Frame data (změřeno simulací)

Vyrábí `node tools/forge/framedata.mjs` z `src/dev/framelab.js`: útočník spustí pohyb na stojícího, pak na blokujícího
soupeře z nejbližší vzdálenosti, ze které zasáhne. Snímky po 1/60 s. **Výhoda** = o kolik snímků dřív může útočník znovu
jednat než soupeř (záporná = trest). KD = soupeř leží, launch = vyhozen do vzduchu (žonglování).

Ručně neupravovat; po změně `fighter.json` nebo `common.json` spustit znovu (Forge → Moves totéž ukáže živě).

## attila

| Pohyb | Výška | Start | Aktivní | Zotavení | Poškození | Na zásah | Na blok | Chip | Vzdál. |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| LP | high | 5 | 4 | 10 | 47 | -1 | -5 | 3 | 40 |
| LP2 | high | 13 | 3 | 3 | 47 | +7 | +3 | 3 | 40 |
| HP | high | 10 | 5 | 8 | 74 | +3 | -2 | 5 | 40 |
| HP2 | high | 15 | 4 | 4 | 74 | +8 | +3 | 5 | 40 |
| LK | mid | 11 | 9 | 11 | 74 | -3 | -7 | 5 | 40 |
| HK | high | 9 | 10 | 21 | 100 | -13 | -18 | 6 | 40 |
| roundhouse | high | 11 | 5 | 19 | 131 | KD | -12 | 8 | 40 |
| sweep | low | 14 | 13 | 6 | 105 | KD | -6 | 6 | 40 |
| uppercut | high | 9 | 9 | 18 | 189 | launch | -15 | 12 | 40 |
| crouchPunch | mid | 5 | 4 | 8 | 42 | 0 | -3 | 3 | 40 |
| crouchKick | low | 9 | 4 | 8 | 53 | +1 | -2 | 3 | 40 |
| knee | mid | 13 | 3 | 0 | 100 | +17 | +9 | 6 | 40 |
| throw | throw | 4 | 7 | 23 | 150 | throw | throw | 150 | 40 |
| deathBlow | mid | 12 | 9 | 20 | 273 | launch | -17 | 20 | 40 |
| special1 | mid | 8 | 12 | 8 | 116 | KD | -8 | 9 | 40 |

## dzich

| Pohyb | Výška | Start | Aktivní | Zotavení | Poškození | Na zásah | Na blok | Chip | Vzdál. |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| LP | high | 5 | 4 | 10 | 47 | -1 | -5 | 3 | 40 |
| LP2 | high | 13 | 3 | 3 | 47 | +7 | +3 | 3 | 40 |
| HP | high | 10 | 5 | 8 | 74 | +3 | -2 | 5 | 40 |
| HP2 | high | 15 | 4 | 4 | 74 | +8 | +3 | 5 | 40 |
| LK | mid | 11 | 9 | 11 | 74 | -3 | -7 | 5 | 40 |
| HK | high | 9 | 10 | 21 | 100 | -13 | -18 | 6 | 40 |
| roundhouse | high | 11 | 5 | 19 | 131 | KD | -12 | 8 | 40 |
| sweep | low | 14 | 13 | 6 | 105 | KD | -6 | 6 | 40 |
| uppercut | high | 9 | 9 | 18 | 189 | launch | -15 | 12 | 40 |
| crouchPunch | mid | 9 | 4 | 4 | 42 | +4 | +1 | 3 | 40 |
| crouchKick | low | 9 | 4 | 8 | 53 | +1 | -2 | 3 | 40 |
| knee | mid | 13 | 3 | 0 | 100 | +17 | +9 | 6 | 40 |
| throw | throw | 4 | 7 | 23 | 150 | throw | throw | 150 | 40 |
| deathBlow | mid | 12 | 9 | 20 | 273 | launch | -17 | 20 | 40 |
| special2 | mid | 8 | 12 | 8 | 121 | KD | -8 | 9 | 40 |

## sarka

| Pohyb | Výška | Start | Aktivní | Zotavení | Poškození | Na zásah | Na blok | Chip | Vzdál. |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| LP | high | 5 | 4 | 10 | 47 | -1 | -5 | 3 | 40 |
| LP2 | high | 5 | 4 | 10 | 47 | -1 | -5 | 3 | 40 |
| HP | high | 10 | 5 | 8 | 74 | +3 | -2 | 5 | 40 |
| HP2 | high | 15 | 4 | 4 | 74 | +8 | +3 | 5 | 40 |
| LK | mid | 11 | 9 | 11 | 74 | -3 | -7 | 5 | 40 |
| HK | high | 9 | 10 | 21 | 100 | -13 | -18 | 6 | 40 |
| roundhouse | high | 11 | 5 | 19 | 131 | KD | -12 | 8 | 40 |
| sweep | low | 14 | 13 | 6 | 105 | KD | -6 | 6 | 40 |
| uppercut | high | 9 | 9 | 18 | 189 | launch | -15 | 12 | 40 |
| crouchPunch | mid | 9 | 4 | 4 | 42 | +4 | +1 | 3 | 40 |
| crouchKick | low | 9 | 4 | 8 | 53 | +1 | -2 | 3 | 40 |
| knee | mid | 13 | 3 | 0 | 100 | +17 | +9 | 6 | 40 |
| throw | throw | 4 | 7 | 23 | 150 | throw | throw | 150 | 40 |
| deathBlow | mid | 12 | 9 | 20 | 273 | launch | -17 | 20 | 40 |

## behemoth

| Pohyb | Výška | Start | Aktivní | Zotavení | Poškození | Na zásah | Na blok | Chip | Vzdál. |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| LP | high | 5 | 4 | 10 | 61 | -1 | -5 | 3 | 40 |
| LP2 | high | 9 | 4 | 6 | 61 | +3 | -1 | 3 | 40 |
| HP | high | 10 | 5 | 8 | 96 | +3 | -2 | 5 | 40 |
| HP2 | high | 15 | 4 | 4 | 96 | +8 | +3 | 5 | 40 |
| LK | mid | 11 | 9 | 11 | 96 | -3 | -7 | 5 | 40 |
| HK | high | 9 | 10 | 21 | 130 | -13 | -18 | 6 | 40 |
| roundhouse | high | 11 | 5 | 19 | 171 | KD | -12 | 8 | 40 |
| sweep | low | 14 | 13 | 6 | 137 | KD | -6 | 6 | 40 |
| uppercut | high | 9 | 9 | 18 | 246 | launch | -15 | 12 | 40 |
| crouchPunch | mid | 5 | 4 | 8 | 55 | 0 | -3 | 3 | 40 |
| crouchKick | low | 9 | 4 | 8 | 68 | +1 | -2 | 3 | 40 |
| knee | mid | 13 | 3 | 0 | 130 | +17 | +9 | 6 | 40 |
| throw | throw | 4 | 7 | 23 | 150 | throw | throw | 150 | 40 |
| deathBlow | mid | 12 | 9 | 20 | 355 | launch | -17 | 20 | 40 |
| special2 | mid | 9 | 12 | 9 | 164 | launch | -9 | 10 | 40 |
