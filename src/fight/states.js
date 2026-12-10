// states.js — stavový automat bojovníka. Každý stav: enter(f, g, arg), update(f, g), příznaky (ctrl, air, crouch, …).
// g = kontext zápasu: other(f), rules, phys, rng, spawn(), dist(f), canAct, finish.

import { BTN, PHYS, RULES } from '../config.js';

const has = (bits, b) => (bits & b) !== 0;

export function enter(f, g, name, arg) {
  const S = STATES[name];
  if (!S) throw new Error(`Unknown state ${name}`);
  f.state = name;
  f.t = 0;
  f.st = {};
  S.enter?.(f, g, arg);
}

export function update(f, g) {
  STATES[f.state].update?.(f, g);
  f.t++;
}

export const flags = (f) => STATES[f.state];

// ---------- ovládání (stoj, chůze, podřep) ----------

function tryCommands(f, g, where) {
  if (!g.canAct) return false;
  const c = f.matchCommands((cmd) => {
    const m = f.data.moves[cmd.move];
    if (!m) return false;
    if ((m.air ? 'air' : 'ground') !== where) return false;
    if (cmd.finish && !(g.finish && g.finish.winner === f.side)) return false;
    if (!cmd.finish && g.finish) return false;
    if (cmd.range) {
      const d = g.dist(f);
      if (d < cmd.range[0] || d > cmd.range[1]) return false;
    }
    return true;
  });
  if (!c) return false;
  const m = f.data.moves[c.move];
  if (m.kind === 'finisher') {
    g.startFinisher(f, m, c);
    return true;
  }
  enter(f, g, m.air ? 'airAttack' : 'attack', m);
  return true;
}

function normalFor(f, g, r) {
  const p = r.pressed;
  const M = f.data.moves;
  const close = g.dist(f) < RULES.closeRange;
  const other = g.other(f);
  if (r.down) {
    if (has(p, BTN.HP)) return M.uppercut;
    if (has(p, BTN.LP)) return M.crouchPunch;
    if (has(p, BTN.HK | BTN.LK)) return M.crouchKick;
    return null;
  }
  if (close && has(p, BTN.LP) && other.grounded && g.throwable(other)) return M.throw;
  if (close && has(p, BTN.HK | BTN.LK) && M.knee) return M.knee;
  if (r.back && has(p, BTN.HK)) return M.roundhouse;
  if (r.back && has(p, BTN.LK)) return M.sweep;
  if (has(p, BTN.HP)) return M.HP;
  if (has(p, BTN.LP)) return M.LP;
  if (has(p, BTN.HK)) return M.HK;
  if (has(p, BTN.LK)) return M.LK;
  return null;
}

function control(f, g) {
  if (!g.canAct) {
    if (f.state !== 'stand') enter(f, g, 'stand');
    return true;
  }
  const r = f.rel;
  if (tryCommands(f, g, 'ground')) return true;
  if (r.block) {
    if (r.down) { if (f.state !== 'crouchBlock') enter(f, g, 'crouchBlock'); } else if (f.state !== 'block') enter(f, g, 'block');
    return true;
  }
  const m = normalFor(f, g, r);
  if (m) { enter(f, g, 'attack', m); return true; }
  if (r.up) { enter(f, g, 'jumpSquat', r.fwd ? 1 : r.back ? -1 : 0); return true; }
  if (r.down) { if (f.state !== 'crouch') enter(f, g, 'crouch'); return true; }
  if (r.run && r.fwd) { if (f.state !== 'run') enter(f, g, 'run'); return true; }
  if (r.fwd) { if (f.state !== 'walkF') enter(f, g, 'walkF'); return true; }
  if (r.back) { if (f.state !== 'walkB') enter(f, g, 'walkB'); return true; }
  if (f.state !== 'stand') enter(f, g, 'stand');
  return true;
}

function airControl(f, g) {
  if (!g.canAct || f.airAttackUsed) return;
  if (tryCommands(f, g, 'air')) return;
  const p = f.rel.pressed;
  const M = f.data.moves;
  const m = has(p, BTN.HP | BTN.LP) ? M.jumpPunch : has(p, BTN.HK | BTN.LK) ? M.jumpKick : null;
  if (m) enter(f, g, 'airAttack', m);
}

function airPhysics(f) {
  f.vy -= PHYS.gravity;
  f.x += f.vx;
  f.y += f.vy;
  if (f.y <= 0 && f.vy < 0) {
    f.y = 0;
    return true; // dopad
  }
  return false;
}

// ---------- útok ----------

function moveFrameAt(m, t) {
  let i = 0;
  while (i + 1 < m.start.length && m.start[i + 1] <= t) i++;
  return i;
}

function attackUpdate(f, g, air) {
  const m = f.move;
  const t = f.moveT;
  if (m.dash && t >= (m.dash.t0 ?? 0) && t < (m.dash.t1 ?? m.total)) f.vx = f.facing * m.dash.vx;
  else if (!air) f.vx *= 0.6;
  if (m.projectile && t === m.start[m.projectile.frame]) g.spawn(f, m.projectile);
  f.setFrame(moveFrameAt(m, t));
  f.invuln = m.invuln && t >= m.invuln[0] && t < m.invuln[1] ? 1 : 0;
  // řetěz (LP → LP2): stejné tlačítko v okně po aktivních snímcích
  if (m.chain && f.rel.pressed & (m.chainButton ? BTN[m.chainButton] : 0xff) && t >= m.startup && t < m.total - 2) {
    f.chainNext = m.chain;
  }
  if (m.cancel && t >= m.cancel[0] && t < m.cancel[1] && f.connected && tryCommands(f, g, air ? 'air' : 'ground')) return;
  if (air) {
    if (airPhysics(f)) { enter(f, g, 'land'); return; }
  } else {
    f.x += f.vx;
  }
  const total = m.total + (f.connected ? 0 : m.whiff || 0);
  f.moveT++;
  if (f.chainNext && f.moveT >= m.hits[m.hits.length - 1]?.t1 + 1 && f.data.moves[f.chainNext]) {
    const next = f.data.moves[f.chainNext];
    f.chainNext = null;
    enter(f, g, 'attack', next);
    return;
  }
  if (f.moveT >= total) {
    if (air) return; // ve vzduchu čeká na dopad v poslední póze
    enter(f, g, m.crouch ? 'crouch' : 'stand', { held: true });
  }
}

/** Rychlost přehrávání chůze, aby kroky odpovídaly posunu (anim.speed = px/s z mocapu, ±). */
export function walkRate(f, name, perTick) {
  const anim = f.data.sprites.anims[name];
  const natural = Math.abs(anim?.speed || 0);
  if (!natural) return 1;
  const [lo, hi] = PHYS.walkRate;
  return Math.min(hi, Math.max(lo, (perTick * 60) / natural));
}

// ---------- stavy ----------

export const STATES = {
  stand: { ctrl: true, enter(f) { f.play('stance'); f.vx = 0; }, update(f, g) { f.stepAnim(); control(f, g); } },
  walkF: {
    ctrl: true,
    enter(f) { f.play('walkF', { speed: walkRate(f, 'walkF', f.def.stats.walkF ?? PHYS.walkF) }); },
    update(f, g) {
      f.stepAnim();
      if (control(f, g) && f.state === 'walkF') f.x += f.facing * (f.def.stats.walkF ?? PHYS.walkF);
    },
  },
  walkB: {
    ctrl: true,
    enter(f) { f.play('walkB', { speed: walkRate(f, 'walkB', f.def.stats.walkB ?? PHYS.walkB) }); },
    update(f, g) {
      f.stepAnim();
      if (control(f, g) && f.state === 'walkB') f.x -= f.facing * (f.def.stats.walkB ?? PHYS.walkB);
    },
  },
  run: {
    ctrl: true,
    enter(f) { f.play('run'); },
    update(f, g) {
      f.stepAnim();
      if (control(f, g) && f.state === 'run') f.x += f.facing * (f.def.stats.run ?? PHYS.run);
    },
  },
  crouch: {
    ctrl: true, crouch: true,
    enter(f, g, arg) { f.play('crouch', { from: arg?.held ? 3 : 0 }); f.vx = 0; },
    update(f, g) {
      if (f.fi < 3) f.stepAnim(); else f.setFrame(3);
      if (!f.rel.down || !g.canAct) { enter(f, g, 'crouchUp'); return; }
      control(f, g);
    },
  },
  crouchUp: {
    enter(f) { f.play('crouch', { reverse: true, restart: true }); },
    update(f, g) {
      f.stepAnim();
      if (f.animDone || f.t > 6) { enter(f, g, 'stand'); return; }
      if (f.rel.down) enter(f, g, 'crouch', { held: true });
    },
  },
  block: {
    ctrl: true, block: 'high',
    enter(f) { f.play('block'); f.vx = 0; },
    update(f, g) {
      if (f.fi < 3) f.stepAnim();
      if (!f.rel.block || f.rel.down) { control(f, g); return; }
      tryCommands(f, g, 'ground');
    },
  },
  crouchBlock: {
    ctrl: true, crouch: true, block: 'low',
    enter(f) { f.play('crouchBlock'); f.vx = 0; },
    update(f, g) {
      if (f.fi < 2) f.stepAnim();
      if (!f.rel.block || !f.rel.down) control(f, g);
    },
  },
  blockstun: {
    block: 'any',
    enter(f, g, arg) { f.play(arg.crouch ? 'crouchBlock' : 'blockHit', { restart: true, from: arg.crouch ? 2 : 0 }); f.stun = arg.stun; f.st.crouch = arg.crouch; },
    update(f, g) {
      if (!f.st.crouch) f.stepAnim();
      f.x += f.vx;
      f.vx *= PHYS.friction;
      if (--f.stun <= 0) enter(f, g, f.st.crouch ? 'crouchBlock' : 'block');
    },
  },
  jumpSquat: {
    enter(f, g, dir) { f.st.dir = dir; f.play(dir ? (dir > 0 ? 'flipF' : 'flipB') : 'jump', { restart: true }); f.vx = 0; if (!dir) f.setFrame(1); },
    update(f, g) {
      if (f.t >= 3) enter(f, g, f.st.dir ? 'flip' : 'air', f.st.dir);
    },
  },
  air: {
    air: true,
    enter(f) { f.vy = f.def.stats.jumpVy ?? PHYS.jumpVy; f.vx = 0; f.airAttackUsed = false; f.play('jump'); f.emit('jump'); },
    update(f, g) {
      // snímky skoku podle rychlosti: stoupání 2–4, vrchol 5, pád 6–8
      const v = f.vy;
      f.setFrame(v > 6 ? 3 : v > 1.5 ? 4 : v > -1.5 ? 5 : v > -6 ? 6 : 7);
      airControl(f, g);
      if (f.state !== 'air') return;
      if (airPhysics(f)) enter(f, g, 'land');
    },
  },
  flip: {
    air: true,
    enter(f, g, dir) {
      f.vy = f.def.stats.jumpVy ?? PHYS.jumpVy;
      f.vx = dir * f.facing * (f.def.stats.flipVx ?? PHYS.flipVx);
      f.airAttackUsed = false;
      f.play(dir > 0 ? 'flipF' : 'flipB', { restart: true });
      f.st.air = 2 * f.vy / PHYS.gravity;
      f.emit('jump');
    },
    update(f, g) {
      const n = f.anim.frames.length;
      f.setFrame(Math.min(n - 1, Math.floor((f.t / f.st.air) * n)));
      airControl(f, g);
      if (f.state !== 'flip') return;
      if (airPhysics(f)) enter(f, g, 'land');
    },
  },
  land: {
    enter(f) { f.y = 0; f.vy = 0; f.vx = 0; f.play('land', { restart: true }); f.emit('land'); },
    update(f, g) {
      f.stepAnim();
      if (f.t >= 4) enter(f, g, f.rel.down ? 'crouch' : 'stand');
    },
  },
  attack: {
    attack: true,
    enter(f, g, m) {
      f.move = m;
      f.moveT = 0;
      f.hitsDone.clear();
      f.connected = false;
      f.chainNext = null;
      f.vx = 0;
      f.play(m.anim, { restart: true });
      f.emit('attack', { move: m.name });
      if (m.crouch) f.st.crouch = true;
    },
    update(f, g) { attackUpdate(f, g, false); },
  },
  airAttack: {
    air: true, attack: true,
    enter(f, g, m) {
      f.move = m;
      f.moveT = 0;
      f.hitsDone.clear();
      f.connected = false;
      f.airAttackUsed = true;
      f.play(m.anim, { restart: true });
      f.emit('attack', { move: m.name });
      if (m.airVel) { f.vx = f.facing * m.airVel[0]; f.vy = m.airVel[1]; }
    },
    update(f, g) { attackUpdate(f, g, true); },
  },
  hitstun: {
    hit: true,
    enter(f, g, arg) {
      f.stun = arg.stun;
      f.st.crouch = arg.crouch;
      f.play(arg.crouch ? 'hitCrouch' : arg.height === 'high' ? 'hitHigh' : 'hitMid', { restart: true });
    },
    update(f, g) {
      f.stepAnim();
      f.x += f.vx;
      f.vx *= PHYS.friction;
      if (--f.stun <= 0) {
        f.combo.hits = 0;
        enter(f, g, f.st.crouch && f.rel.down ? 'crouch' : 'stand', { held: true });
      }
    },
  },
  launched: {
    air: true, hit: true,
    enter(f, g, arg) {
      f.vx = arg.vx;
      f.vy = arg.vy;
      f.play('launched', { restart: true });
    },
    update(f, g) {
      f.vy -= PHYS.launchGravity;
      f.x += f.vx;
      f.y += f.vy;
      const n = f.anim.frames.length;
      f.setFrame(Math.min(n - 1, Math.floor(f.t / 5)));
      if (f.y <= 0 && f.vy < 0) {
        f.y = 0;
        f.vy = 0;
        enter(f, g, 'knockdown', { landed: true });
      }
    },
  },
  knockdown: {
    hit: true, down: true,
    enter(f, g, arg) {
      f.play('knockdown', { restart: true, from: arg?.landed ? 5 : 0 });
      f.vx = arg?.vx ?? f.vx;
      f.emit('fall');
    },
    update(f, g) {
      f.stepAnim();
      f.x += f.vx;
      f.vx *= 0.88;
      if (f.animDone) {
        f.emit('thud');
        enter(f, g, 'lie');
      }
    },
  },
  lie: {
    down: true, invuln: true,
    enter(f) { f.invuln = 1; f.vx = 0; },
    update(f, g) {
      if (f.ko || f.hp <= 0) return; // poražený zůstane ležet
      if (f.t >= PHYS.lieTicks) enter(f, g, 'getUp');
    },
  },
  getUp: {
    invuln: true,
    enter(f) { f.invuln = 1; f.play('getUp', { restart: true }); },
    update(f, g) {
      f.stepAnim();
      if (f.animDone) {
        f.invuln = 0;
        f.juggle = 0;
        f.combo.hits = 0;
        enter(f, g, 'stand');
      }
    },
  },
  thrown: {
    hit: true,
    enter(f, g, arg) { f.st.by = arg.by; f.play('thrown', { restart: true }); f.invuln = 1; },
    update(f, g) {
      const a = f.st.by;
      const u = Math.min(1, f.t / 22);
      // oběť letí přes útočníka po oblouku
      f.x = a.x + a.facing * (30 - 70 * u);
      f.y = Math.sin(u * Math.PI) * 70;
      f.setFrame(Math.min(f.anim.frames.length - 1, Math.floor(u * f.anim.frames.length)));
      if (u >= 1) {
        f.invuln = 0;
        f.facing = -a.facing;
        f.y = 0;
        enter(f, g, 'knockdown', { landed: true, vx: -a.facing * 2.5 });
        f.emit('thud');
      }
    },
  },
  dizzy: {
    enter(f) { f.play('dizzy', { restart: true }); f.vx = 0; },
    update(f) { f.stepAnim(); },
  },
  victory: {
    enter(f) { f.play('victory', { restart: true }); f.vx = 0; },
    update(f) { if (!f.animDone) f.stepAnim(); },
  },
  intro: {
    enter(f) { f.play('intro', { restart: true }); },
    update(f, g) { if (!f.animDone) f.stepAnim(); else if (g.canAct) enter(f, g, 'stand'); },
  },
  frozen: { // řízeno skriptem Fatality
    enter(f) { f.vx = 0; },
    update(f) { if (!f.animDone) f.stepAnim(); },
  },
};
