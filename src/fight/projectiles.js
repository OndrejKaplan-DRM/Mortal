// projectiles.js — střely speciálních pohybů (oštěp, rázová vlna po zemi). Střet dvou střel = obě zmizí.

import { STAGE_W } from '../config.js';
import { enter } from './states.js';
import { overlap } from './combat.js';

export function createProjectiles() {
  const list = [];
  return {
    list,
    clear() { list.length = 0; },
    spawn(owner, spec) {
      list.push({
        owner, kind: spec.kind, x: owner.x + owner.facing * (spec.x ?? 50), y: spec.y ?? 100, vx: owner.facing * spec.speed,
        vy: spec.vy ?? 0, dir: owner.facing, w: spec.w ?? 36, h: spec.h ?? 16, hit: spec.hit, t: 0, life: spec.life ?? 160, dead: false,
      });
      owner.emit('projectile', { kind: spec.kind });
    },
    update(g) {
      for (const p of list) {
        p.t++;
        p.x += p.vx;
        p.y += p.vy;
        if (p.kind === 'wave') g.fxApi.dust(p.x, 0, 1);
        if (p.t > p.life || p.x < -50 || p.x > STAGE_W + 50) p.dead = true;
      }
      for (let i = 0; i < list.length; i++) {
        for (let j = i + 1; j < list.length; j++) {
          const a = list[i];
          const b = list[j];
          if (a.owner !== b.owner && overlap(box(a), box(b))) { a.dead = b.dead = true; g.fxApi.spark((a.x + b.x) / 2, a.y); }
        }
      }
      for (const p of list) {
        if (p.dead) continue;
        const def = g.other(p.owner);
        const hb = box(p);
        if (def.hurtBoxes().some((h) => overlap(hb, h))) {
          p.dead = true;
          g.projectileHit(p, def);
        }
      }
      for (let i = list.length - 1; i >= 0; i--) if (list[i].dead) list.splice(i, 1);
    },
  };
}

export function box(p) {
  return [p.x - p.w / 2, p.y - p.h / 2, p.x + p.w / 2, p.y + p.h / 2];
}

export { enter };
