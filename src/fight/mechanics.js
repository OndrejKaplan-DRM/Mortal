// mechanics.js — systémy bojového jádra převzaté v parafrázi z Mortal Kombat a Street Fighter (2026-12-11).
// Každý systém má jméno, pravidlo a háček: zásah (classify/scale/after), blok, snímek zápasu, vstup v ovládání.
// Přehled a zdroje inspirace: docs/MECHANIKY.md. Konstanty: MECH v config.js. Deterministické (náhoda jen g.rng).

import { BTN, MECH, PHYS, RULES } from '../config.js';
// stavový automat dodá states.js (bindStates), aby moduly na sebe neodkazovaly v kruhu
let STATES = {};
let enter = () => {};
/** states.js předá tabulku stavů a přechod mezi nimi (jednou při načtení modulu). */
export function bindStates(table, enterFn) {
  STATES = table;
  enter = enterFn;
}

const has = (bits, b) => (bits & b) === b;
const say = (g, kind, side, extra = {}) => g.events.push({ type: 'mech', kind, side, ...extra });

/** Měřáky a příznaky bojovníka; volá Fighter.reset (kolo) – fury a jednorázové věci zápasu drží matchReset. */
export function initMech(f, keepMatch = false) {
  const old = f.mech;
  f.mech = {
    fury: keepMatch && old ? old.fury : 0, // super měřák (3 díly po MECH.furySeg)
    run: 100, // MK3 běh
    stun: 0, // SF omráčení
    stunIdle: 0,
    guard: 0, // SF Alpha stráž
    guardIdle: 0,
    parryT: 0, // okno odrazu po ťuknutí BL
    parryCool: 0,
    lastTap: { dir: 0, t: -99 }, // dvojité ťuknutí = úskok
    recoverTick: -99, // kdy naposledy skončil zásah/blok/vstávání (reversal)
    bloodlust: 0, // zbývající snímky krvežíznivosti
    bloodlustUsed: false,
    deathBlowUsed: keepMatch && old ? old.deathBlowUsed : false,
    boneBreaker: false, // jednou za kolo
    bounceWall: false, // v rámci komba jen jednou
    bounceGround: false,
    armorUsed: 0,
    enhanced: false,
    string: 0, // délka řetězu (dial-a-kombo)
    tauntDone: false,
  };
}

// ---------------------------------------------------------------- klasifikace a škálování zásahu

/** Druh zásahu podle stavu obránce v okamžiku dopadu (counter, punish), odraz, pancíř. */
export function classify(g, att, def, hit) {
  const c = { counter: false, punish: false, deflect: false, armor: false, reversal: false, enhanced: !!att.mech?.enhanced };
  const dm = def.move;
  if ((def.state === 'attack' || def.state === 'airAttack') && dm) {
    const lastActive = dm.hits.length ? dm.hits[dm.hits.length - 1].t1 : 0;
    if (def.moveT < lastActive) c.counter = true;
    else c.punish = true;
    // pancíř (Behemoth): těžké útoky snesou jeden zásah bez přerušení
    if ((dm.armor || 0) > (def.mech.armorUsed || 0) && hit.height !== 'throw') c.armor = true;
  }
  if (def.mech.parryT > 0 && hit.height !== 'throw' && !hit.unblockable && !STATES[def.state].hit && def.grounded) c.deflect = true;
  if (att.mech?.reversal && att.move?.kind === 'special') c.reversal = true; // speciál začal do 3 snímků po vzpamatování
  return c;
}

/** Násobek poškození od systémů. */
export function damageScale(g, att, def, hit, c) {
  let k = 1;
  if (c.counter) k *= MECH.counterDmg;
  if (c.punish) k *= MECH.punishDmg;
  if (c.enhanced) k *= MECH.enhancedDmg;
  if (att.mech?.bloodlust > 0) k *= MECH.bloodlustDmg;
  if (!g.firstBlood) k *= MECH.firstBloodDmg;
  if (c.boneBreaker) k *= MECH.boneBreakerDmg;
  if (c.armor) k *= MECH.armorDmg;
  return k;
}

/** Drtivý úder (Bone Breaker): hák jako counter, podmet jako punish – jednou za kolo, zpomalení a praskot. */
export function boneBreaker(att, m, c) {
  if (!att.mech || att.mech.boneBreaker) return false;
  return (m.name === 'uppercut' && c.counter) || (m.name === 'sweep' && c.punish) || (m.name === 'roundhouse' && c.counter);
}

/** Po zásahu: měřáky, omráčení, události (hláška, zvuk, efekt). */
export function afterHit(g, att, def, hit, c, dmg) {
  const am = att.mech;
  const dm = def.mech;
  if (am) am.fury = Math.min(MECH.furyMax, am.fury + dmg * MECH.furyDeal);
  if (dm) {
    dm.fury = Math.min(MECH.furyMax, dm.fury + dmg * MECH.furyTake);
    dm.stun += dmg * MECH.stunPerDmg + MECH.stunPerHit + def.combo.hits * MECH.stunPerCombo;
    dm.stunIdle = 0;
  }
  if (!g.firstBlood) { g.firstBlood = true; say(g, 'firstBlood', att.side); }
  if (c.boneBreaker) { am.boneBreaker = true; g.slowmo = Math.max(g.slowmo, MECH.slowmoCrit); say(g, 'boneBreaker', att.side); }
  else if (c.counter) say(g, 'counter', att.side);
  else if (c.punish) say(g, 'punish', att.side);
  if (c.reversal) say(g, 'reversal', att.side);
  if (c.enhanced) say(g, 'enhanced', att.side);
  if (att.move?.name === 'uppercut' && def.hp > 0 && (g.sizzleAlways || g.mods?.sizzle || g.rng.next() < MECH.sizzleChance)) say(g, 'sizzle', att.side);
  // omráčení plné → závrať (ne ve FINISH, ne vzduchem – až po dopadu)
  if (dm && dm.stun >= MECH.stunMax && def.hp > 0 && g.phase === 'fight') {
    dm.stun = 0;
    dm.dizzyNext = true; // v měřácích, ne ve stavu (zásah stav přepíše)
  }
}

/** Blok: měřák stráže, fury obránce, rozbití krytu. */
export function afterBlock(g, att, def, hit) {
  const dm = def.mech;
  if (!dm) return false;
  dm.guard += (hit.dmg || 20) * MECH.guardPerDmg + MECH.guardPerHit;
  dm.guardIdle = 0;
  dm.fury = Math.min(MECH.furyMax, dm.fury + MECH.furyBlock);
  if (att.mech) att.mech.fury = Math.min(MECH.furyMax, att.mech.fury + MECH.furyBlock * 0.5);
  if (dm.guard >= MECH.guardMax) {
    dm.guard = 0;
    enter(def, g, 'guardCrush');
    say(g, 'guardCrush', att.side);
    return true;
  }
  return false;
}

/** Odraz (Deflect): zásah se nepočítá, útočník ztratí rytmus. */
export function deflect(g, att, def, point) {
  def.mech.parryT = 0;
  def.mech.parryCool = 0;
  enter(def, g, 'deflect');
  att.hitstop = MECH.deflectHitstop;
  def.hitstop = 4;
  att.st.stagger = (att.st.stagger || 0) + MECH.deflectStagger;
  def.mech.fury = Math.min(MECH.furyMax, def.mech.fury + MECH.furyDeflect);
  say(g, 'deflect', def.side, { point });
}

// ---------------------------------------------------------------- snímek zápasu

export function tick(g) {
  for (const f of g.fighters) {
    const m = f.mech;
    if (!m) continue;
    if (m.parryT > 0) { m.parryT--; if (m.parryT === 0) m.parryCool = MECH.parryCooldown; } else if (m.parryCool > 0) m.parryCool--;
    if (f.state === 'run' && !g.mods?.infiniteRun) m.run = Math.max(0, m.run - MECH.runDrain);
    else m.run = Math.min(100, m.run + MECH.runRegen);
    if (++m.stunIdle > MECH.stunDelay) m.stun = Math.max(0, m.stun - MECH.stunDecay);
    if (++m.guardIdle > MECH.guardDelay) m.guard = Math.max(0, m.guard - MECH.guardDecay);
    if (m.bloodlust > 0 && --m.bloodlust === 0) f.tint = null;
    if (g.mods?.infiniteFury) m.fury = MECH.furyMax;
    // závrať až na zemi a mimo zásah
    if (m.dizzyNext && STATES[f.state].ctrl && f.grounded) { m.dizzyNext = false; enter(f, g, 'stunned'); say(g, 'dizzy', 1 - f.side); }
    // tep srdce v nebezpečí (≤ 20 % zdraví), jen hráč 1 a během boje
    if (f.hp > 0 && f.hp <= RULES.health * MECH.dangerHp && g.phase === 'fight' && g.tick % MECH.heartbeatEvery === 0) {
      g.events.push({ type: 'sfx', name: 'heartbeat' });
    }
  }
}

// ---------------------------------------------------------------- vstup v ovládání (stoj, chůze, blok)

/** Speciální vstupy jádra; vrací true, když převezme ovládání. Volá control() před normálními útoky. */
export function controlHooks(f, g) {
  const r = f.rel;
  const m = f.mech;
  if (!m) return false;
  // odraz: ťuknutí BL (stisk) otevře krátké okno, opakované mačkání jen po vychladnutí
  if (has(r.pressed, BTN.BL) && m.parryCool === 0 && m.parryT === 0) m.parryT = MECH.parryWindow;
  // krvežíznivost: HP + HK najednou, při zdraví ≤ polovina, jednou za kolo
  if (has(f.input, BTN.HP | BTN.HK) && (r.pressed & (BTN.HP | BTN.HK)) && !m.bloodlustUsed && f.hp <= RULES.health * MECH.bloodlustHp) {
    m.bloodlustUsed = true;
    m.bloodlust = MECH.bloodlustTicks;
    f.tint = [1, 0.15, 0.1, 0.28];
    enter(f, g, 'roarUp');
    say(g, 'bloodlust', f.side);
    return true;
  }
  // úskok vpřed a vzad: dvojité ťuknutí směrem
  const tapF = r.tapF;
  const tapB = r.tapB;
  if (tapF || tapB) {
    const dir = tapF ? 1 : -1;
    if (m.lastTap.dir === dir && g.tick - m.lastTap.t <= MECH.dashWindow && f.grounded) {
      m.lastTap.t = -99;
      enter(f, g, dir > 0 ? 'dash' : 'backdash');
      return true;
    }
    m.lastTap = { dir, t: g.tick };
  }
  return false;
}

/** Průlom komba (Breaker): v zásahu F + BL, stojí dva díly fury. */
export function tryBreaker(f, g) {
  const m = f.mech;
  if (!m || m.fury < MECH.breakerCost || f.combo.hits < 2 || f.hp <= 0 || !g.canAct) return false;
  const r = f.rel;
  if (!(r.fwd && (r.pressed & BTN.BL))) return false;
  m.fury -= MECH.breakerCost;
  const att = g.other(f);
  enter(att, g, 'knockdown', { vx: -att.facing * 4.5 }); // útočník odletí od obránce
  f.combo.hits = 0;
  f.y = 0;
  f.vy = 0;
  enter(f, g, 'stand');
  f.invuln = 0;
  say(g, 'breaker', f.side);
  return true;
}

/** Zesílený speciál: speciál s drženým BL, stojí jeden díl fury. */
export function enhanceSpecial(f, m) {
  const me = f.mech;
  me.enhanced = false;
  if (m.kind === 'special' && (f.input & BTN.BL) && me.fury >= MECH.furySeg) {
    me.fury -= MECH.furySeg;
    me.enhanced = true;
  }
  return me.enhanced;
}

// ---------------------------------------------------------------- odrazy od stěny a země (v letu)

export function airBounces(f, g, wallX) {
  const m = f.mech;
  if (!m) return;
  if (!m.bounceWall && Math.abs(f.vx) >= MECH.wallBounceVx && Math.abs(f.x - wallX) < MECH.wallBounceDist && f.y > 20) {
    m.bounceWall = true;
    f.vx = -f.vx * 0.55;
    f.vy = Math.max(f.vy, 5);
    g.events.push({ type: 'shake', s: 5 });
    say(g, 'wallBounce', 1 - f.side, { x: f.x, y: f.y });
  }
}

export function groundBounce(f, g) {
  const m = f.mech;
  if (!m || !f.st.groundBounce || m.bounceGround) return false;
  m.bounceGround = true;
  f.st.groundBounce = false;
  f.y = 1;
  f.vy = MECH.groundBounceVy;
  f.st.vy0 = MECH.groundBounceVy;
  g.events.push({ type: 'shake', s: 6 });
  say(g, 'groundBounce', 1 - f.side, { x: f.x });
  return true;
}

/** Při skončení komba (obránce se vzpamatuje) vynuluje jednorázové odrazy. */
export function comboEnded(f, g) {
  if (!f.mech) return;
  f.mech.bounceWall = false;
  f.mech.bounceGround = false;
  f.mech.recoverTick = g.tick;
}

export { PHYS };
