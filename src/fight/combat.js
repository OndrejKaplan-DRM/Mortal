// combat.js — zásahy (obě strany najednou), blok, poškození s penalizacemi, tlačení těl, natočení, hranice pole.

import { EDGE_MARGIN, PHYS, RULES, STAGE_W, VIEW_W } from '../config.js';
import { enter, STATES } from './states.js';

export const overlap = (a, b) => a && b && a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];

export function isCrouching(f) {
  const S = STATES[f.state];
  return !!(S.crouch || (f.state === 'attack' && f.move?.crouch) || ((f.state === 'hitstun' || f.state === 'blockstun') && f.st.crouch));
}

export function isAirborne(f) {
  return !!STATES[f.state].air || f.y > 0;
}

function canBlock(def, hit) {
  const S = STATES[def.state];
  if (!S.block) return false;
  if (hit.height === 'throw' || hit.unblockable) return false;
  const low = isCrouching(def);
  if (hit.height === 'low' && !low) return false; // nízký úder jen v podřepu
  if (hit.height === 'overhead' && low) return false; // skok jen ve stoje
  return true;
}

/** Penalizace opakování: stejný pohyb vícekrát za 2 s ubírá 15 % za každé opakování. */
function repeatScale(att, name, tick) {
  att.recent = att.recent.filter(([, t]) => tick - t < RULES.repeatWindow);
  const same = att.recent.filter(([n]) => n === name).length;
  return Math.max(0.4, 1 - same * RULES.repeatPenalty);
}

function hitPoint(hb, hurt) {
  const x0 = Math.max(hb[0], hurt[0]);
  const x1 = Math.min(hb[2], hurt[2]);
  const y0 = Math.max(hb[1], hurt[1]);
  const y1 = Math.min(hb[3], hurt[3]);
  return { x: (x0 + x1) / 2, y: (y0 + y1) / 2 };
}

/** Najde zásahy útočníka a v tomto snímku: [{ att, def, hit, point }] */
function findHits(att, def, tick) {
  if (!STATES[att.state].attack || !att.move) return [];
  const out = [];
  for (const hit of att.move.hits) {
    if (att.hitsDone.has(hit.idx)) continue;
    if (att.moveT < hit.t0 || att.moveT >= hit.t1) continue;
    if (hit.height === 'throw') {
      if (Math.abs(att.x - def.x) < RULES.throwRange && def.grounded && throwable(def)) out.push({ att, def, hit, point: { x: def.x, y: 90 } });
      continue;
    }
    const boxes = Array.isArray(hit.box) ? hit.box : [hit.box];
    for (const bn of boxes) {
      const hb = att.hitBox(bn, hit.grow);
      if (!hb) continue;
      const hurt = def.hurtBoxes().find((h) => overlap(hb, h));
      if (hurt) { out.push({ att, def, hit, point: hitPoint(hb, hurt), tick }); break; }
    }
  }
  return out;
}

/** Boss (Behemoth): útočník s dmgMul bije víc, obránce s defense dostane míň (stats v fighter.json). */
function bossScale(att, def) {
  return (att.def.stats?.dmgMul ?? 1) * (def.def.stats?.defense ?? 1);
}

export function throwable(f) {
  if (f.def.stats?.noThrow) return false; // obra nejde chytit a hodit
  const S = STATES[f.state];
  return !S.hit && !S.down && !S.invuln && f.state !== 'thrown' && !S.air && f.invuln <= 0;
}

function applyHit(g, { att, def, hit, point }) {
  att.hitsDone.add(hit.idx);
  att.connected = true;
  const m = att.move;
  if (hit.height === 'throw') {
    def.hp -= Math.max(RULES.minDamage, Math.round(hit.dmg * repeatScale(att, m.name, g.tick)));
    att.recent.push([m.name, g.tick]);
    enter(def, g, 'thrown', { by: att });
    g.fx('throw', { att, def, point });
    return;
  }
  if (canBlock(def, hit)) {
    const chip = hit.chip ?? Math.max(3, Math.round(hit.dmg * 0.06));
    def.hp -= chip;
    def.vx = att.facing * (hit.push ?? 4) * 0.9;
    if (Math.abs(def.x - g.wall(def)) < 4) att.vx -= att.facing * 3; // u stěny odskočí útočník
    enter(def, g, 'blockstun', { stun: hit.blockstun ?? 12, crouch: isCrouching(def) });
    att.hitstop = def.hitstop = Math.max(4, Math.round((hit.hitstop ?? 8) * 0.6));
    g.fx('block', { att, def, point, hit });
    return;
  }
  const airborne = isAirborne(def) || def.state === 'launched';
  if (airborne && def.state === 'launched' && def.juggle >= RULES.juggleMax) return; // limit žonglování
  const scale = RULES.comboScale[Math.min(def.combo.hits, RULES.comboScale.length - 1)] * repeatScale(att, m.name, g.tick) * bossScale(att, def);
  const dmg = Math.max(RULES.minDamage, Math.round(hit.dmg * scale));
  def.hp = Math.max(0, def.hp - dmg);
  def.combo.hits++;
  def.combo.dmg += dmg;
  att.recent.push([m.name, g.tick]);
  def.lastHitBy = { side: att.side, move: m.name, hit };
  att.hitstop = def.hitstop = hit.hitstop ?? 8;
  def.flash = 3;
  const dir = att.facing;
  const lethal = def.hp <= 0;
  if (hit.knock === 'launch' || (airborne && hit.knock !== 'down') || lethal && hit.knock !== 'sweep') {
    const [lvx, lvy] = hit.launch || [2.6, lethal ? 8 : 6];
    if (def.state === 'launched') def.juggle++;
    enter(def, g, 'launched', { vx: dir * lvx, vy: airborne ? Math.max(4, lvy * 0.6) : lvy });
  } else if (hit.knock === 'sweep' || hit.knock === 'down') {
    enter(def, g, 'knockdown', { vx: dir * (hit.push ?? 3) });
  } else {
    def.vx = dir * (hit.push ?? 5);
    enter(def, g, 'hitstun', { stun: hit.hitstun ?? 16, crouch: isCrouching(def), height: hit.height });
  }
  g.fx('hit', { att, def, point, hit, dmg });
}

/** Vyhodnotí zásahy obou bojovníků najednou (výměna úderů je možná) + střely. */
export function resolveHits(g) {
  const [a, b] = g.fighters;
  const hits = [...findHits(a, b, g.tick), ...findHits(b, a, g.tick)];
  for (const h of hits) applyHit(g, h);
  return hits.length;
}

export function separate(g) {
  const [a, b] = g.fighters;
  const pa = a.pushBox();
  const pb = b.pushBox();
  if (pa && pb && pa[0] < pb[2] && pb[0] < pa[2] && pa[1] < pb[3] && pb[1] < pa[3]) {
    const overlapX = Math.min(pa[2], pb[2]) - Math.max(pa[0], pb[0]);
    const left = a.x < b.x || (a.x === b.x && a.side === 0) ? a : b;
    const right = left === a ? b : a;
    let pl = overlapX / 2;
    let pr = overlapX / 2;
    if (left.x - pl < EDGE_MARGIN) { pr += pl - (left.x - EDGE_MARGIN); pl = left.x - EDGE_MARGIN; }
    if (right.x + pr > STAGE_W - EDGE_MARGIN) { pl += pr - (STAGE_W - EDGE_MARGIN - right.x); pr = STAGE_W - EDGE_MARGIN - right.x; }
    if (isAirborne(left) !== isAirborne(right)) { // vzduch se tlačí víc (přeskok přes hlavu)
      if (isAirborne(left)) { pl += pr; pr = 0; } else { pr += pl; pl = 0; }
    }
    left.x -= pl;
    right.x += pr;
  }
}

export function clampToView(g) {
  const [a, b] = g.fighters;
  for (const f of g.fighters) f.x = Math.max(EDGE_MARGIN, Math.min(STAGE_W - EDGE_MARGIN, f.x));
  const maxSep = VIEW_W - 2 * EDGE_MARGIN - 10;
  const sep = Math.abs(a.x - b.x);
  if (sep > maxSep) {
    const extra = (sep - maxSep) / 2;
    const left = a.x < b.x ? a : b;
    const right = left === a ? b : a;
    left.x += extra;
    right.x -= extra;
  }
}

export function updateFacing(g) {
  const [a, b] = g.fighters;
  for (const f of [a, b]) {
    const o = f === a ? b : a;
    const S = STATES[f.state];
    if ((S.ctrl || f.state === 'land' || f.state === 'crouchUp') && f.grounded && Math.abs(o.x - f.x) > 2) {
      const want = o.x > f.x ? 1 : -1;
      if (want !== f.facing) f.facing = want;
    }
  }
}

export function frictionGround(f) {
  if (f.grounded && !STATES[f.state].attack && f.state !== 'knockdown') f.vx *= PHYS.friction;
}

/** Zásah střelou: blok a poškození jako u úderu, bez penalizace opakování. */
export function applyProjectileHit(g, p, def) {
  const hit = p.hit;
  const att = p.owner;
  const point = { x: p.x, y: p.y };
  if (canBlock(def, hit)) {
    def.hp -= hit.chip ?? Math.max(3, Math.round(hit.dmg * 0.08));
    def.vx = p.dir * 3;
    enter(def, g, 'blockstun', { stun: hit.blockstun ?? 14, crouch: isCrouching(def) });
    g.fx('block', { att, def, point, hit });
    return;
  }
  const scale = RULES.comboScale[Math.min(def.combo.hits, RULES.comboScale.length - 1)] * bossScale(att, def);
  const dmg = Math.max(RULES.minDamage, Math.round(hit.dmg * scale));
  def.hp = Math.max(0, def.hp - dmg);
  def.combo.hits++;
  def.hitstop = hit.hitstop ?? 8;
  def.flash = 3;
  def.lastHitBy = { side: att.side, move: p.kind, hit };
  if (hit.knock === 'sweep' || hit.knock === 'down' || def.hp <= 0 || isAirborne(def)) {
    const [lvx, lvy] = hit.launch || [2.4, 5];
    if (isAirborne(def) || hit.knock === 'launch') enter(def, g, 'launched', { vx: p.dir * lvx, vy: lvy });
    else enter(def, g, 'knockdown', { vx: p.dir * 3 });
  } else {
    def.vx = p.dir * (hit.push ?? 5);
    enter(def, g, 'hitstun', { stun: hit.hitstun ?? 18, crouch: isCrouching(def), height: hit.height });
  }
  g.fx('hit', { att, def, point, hit, dmg });
}
