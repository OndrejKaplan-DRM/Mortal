// fighter.js — běhový stav bojovníka: poloha, rychlost, animace, boxy ve světě, vstup a historie příkazů.
// Souřadnice světa: x po poli (0–STAGE_W), y výška nad zemí (nahoru kladně). Boxy spritů jsou v px vůči kotvě, y nahoru.

import { BTN, DIR, RULES } from '../config.js';
import { createHistory, matchCommand } from '../core/commands.js';
import { initMech } from './mechanics.js';

export class Fighter {
  constructor(data, side, { palette = 0 } = {}) {
    this.data = data;
    this.side = side;
    this.palette = palette;
    this.reset(side === 0 ? -110 : 110);
  }

  /** Nové kolo: poloha, zdraví, stav; keepMatch = fury a jednorázové věci zápasu zůstanou (smrtící rána). */
  reset(offsetX = 0, centerX = 800, keepMatch = false) {
    this.x = centerX + offsetX;
    this.y = 0;
    this.vx = 0;
    this.vy = 0;
    this.facing = offsetX < 0 ? 1 : -1;
    this.hp = RULES.health;
    this.state = 'stand';
    this.st = {};
    this.t = 0;
    this.animName = '';
    this.anim = null;
    this.fi = 0; // index snímku v animaci
    this.ft = 0; // snímky simulace v aktuálním snímku animace
    this.animDone = false;
    this.move = null;
    this.moveT = 0;
    this.hitsDone = new Set();
    this.connected = false;
    this.hitstop = 0;
    this.stun = 0;
    this.juggle = 0;
    this.combo = { hits: 0, dmg: 0 };
    this.recent = []; // [jméno pohybu, snímek] pro penalizaci opakování
    this.input = 0;
    this.prevInput = 0;
    this.bufPress = 0; // stisky během hitstopu
    this.hist = createHistory();
    this.invuln = 0;
    this.flash = 0;
    this.tint = null;
    this.airAttackUsed = false;
    this.chainNext = null;
    this.ko = false;
    this.lastHitBy = null;
    this.lastHitKind = null;
    this.scale = 1; // Infantality: zmenšený
    this.belowFloor = false;
    this.events = [];
    initMech(this, keepMatch);
  }

  get def() { return this.data.def; }
  get grounded() { return this.y <= 0 && this.vy <= 0; }
  get frameId() { return this.anim ? this.anim.frames[Math.min(this.fi, this.anim.frames.length - 1)] : 0; }
  get frame() { return this.data.sprites.frames[this.frameId]; }

  /** Přehraj animaci. opts: { loop, restart, from, speed } */
  play(name, opts = {}) {
    const anim = this.data.sprites.anims[name];
    if (!anim) return false;
    if (this.animName === name && !opts.restart) return true;
    this.animName = name;
    this.anim = anim;
    this.fi = opts.from ?? 0;
    this.ft = 0;
    this.animLoop = opts.loop ?? anim.loop;
    this.animTicks = opts.ticks || anim.ticks;
    this.animSpeed = opts.speed || 1;
    this.animReverse = !!opts.reverse;
    if (this.animReverse) this.fi = anim.frames.length - 1;
    this.animDone = false;
    return true;
  }

  stepAnim() {
    if (!this.anim || this.animDone) return;
    this.ft += this.animSpeed;
    const dur = this.animTicks[this.fi] || 4;
    if (this.ft >= dur) {
      this.ft -= dur;
      const n = this.anim.frames.length;
      const next = this.fi + (this.animReverse ? -1 : 1);
      if (next >= n || next < 0) {
        if (this.animLoop) this.fi = this.animReverse ? n - 1 : 0;
        else this.animDone = true;
      } else {
        this.fi = next;
      }
    }
  }

  setFrame(i) {
    if (!this.anim) return;
    this.fi = Math.max(0, Math.min(this.anim.frames.length - 1, i));
    this.ft = 0;
  }

  // ---- vstup ----
  feed(bits) {
    this.prevInput = this.input;
    this.input = bits;
    this.hist.push(bits, this.facing);
  }

  get rel() {
    const b = this.input;
    const fwd = this.facing > 0 ? b & DIR.RIGHT : b & DIR.LEFT;
    const back = this.facing > 0 ? b & DIR.LEFT : b & DIR.RIGHT;
    const pressed = (b & ~this.prevInput) | (this.bufPress || 0);
    const p = this.prevInput;
    const pf = this.facing > 0 ? p & DIR.RIGHT : p & DIR.LEFT;
    const pb = this.facing > 0 ? p & DIR.LEFT : p & DIR.RIGHT;
    return { fwd: !!fwd, back: !!back, up: !!(b & DIR.UP), down: !!(b & DIR.DOWN), held: b, pressed,
      block: !!(b & BTN.BL), run: !!(b & BTN.RUN), tapF: !!fwd && !pf, tapB: !!back && !pb };
  }

  /** První splněný příkaz ze seznamu bojovníka, který projde podmínkou ctx. */
  matchCommands(cond) {
    for (const c of this.data.commands) {
      if (!cond(c)) continue;
      if (matchCommand(this.hist, c.parsed) >= 0) return c;
    }
    return null;
  }

  // ---- boxy ve světě ----
  toWorld(b) {
    if (!b) return null;
    const x0 = this.facing > 0 ? this.x + b[0] : this.x - b[2];
    const x1 = this.facing > 0 ? this.x + b[2] : this.x - b[0];
    return [x0, this.y + b[1], x1, this.y + b[3]];
  }

  hurtBoxes() {
    if (this.invuln > 0) return [];
    const fr = this.frame;
    return fr ? Object.values(fr.hurt).map((b) => this.toWorld(b)) : [];
  }

  pushBox() {
    const fr = this.frame;
    return fr ? this.toWorld(fr.push) : [this.x - 15, 0, this.x + 15, 150];
  }

  /** Zásahový box končetiny; grow = [dozadu, dolů, dopředu, nahoru] v px (delší dosah než samotná pěst). */
  hitBox(name, grow) {
    const fr = this.frame;
    const b = fr && fr.hit[name];
    if (!b) return null;
    return this.toWorld(grow ? [b[0] - grow[0], b[1] - grow[1], b[2] + grow[2], b[3] + grow[3]] : b);
  }

  emit(type, data = {}) {
    this.events.push({ type, side: this.side, ...data });
  }
}
