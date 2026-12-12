// states2.js — stavy systémů z mechanics.js (úskoky, odraz, rozbitý kryt, závrať z omráčení, krvežíznivost,
// posměch, vymanění z hodu). Slučují se do STATES v states.js; animace jsou z knihovny pohybů (movelib).

import { MECH, PHYS } from '../config.js';

export function extraStates(enter, control) {
  return {
    dash: { // dvojité ťuknutí vpřed: rychlý přískok, na konci zpět do ovládání
      enter(f) { f.play('run', { restart: true, speed: 1.6 }); f.vx = f.facing * MECH.dashVx; },
      update(f, g) {
        f.stepAnim();
        f.x += f.vx;
        f.vx *= 0.9;
        if (f.t >= MECH.dashTicks) enter(f, g, 'stand');
      },
    },
    backdash: { // dvojité ťuknutí vzad: odskok s krátkou nezranitelností na začátku
      enter(f) { f.play('walkB', { restart: true, speed: 2.4 }); f.vx = -f.facing * MECH.backdashVx; },
      update(f, g) {
        f.stepAnim();
        f.invuln = f.t < MECH.backdashInvuln ? 1 : 0;
        f.x += f.vx;
        f.vx *= 0.88;
        if (f.t >= MECH.backdashTicks) { f.invuln = 0; enter(f, g, 'stand'); }
      },
    },
    deflect: { // odraz: krátká póza, ovládání se vrací brzy (výhoda obránce)
      enter(f) { f.play('deflect', { restart: true }); f.vx = 0; },
      update(f, g) {
        f.stepAnim();
        if (f.t >= MECH.deflectRecover) { control(f, g); if (f.state !== 'deflect') return; }
        if (f.t >= 16) enter(f, g, 'stand');
      },
    },
    guardCrush: { // rozbitý kryt: vrávorání, nejde blokovat
      hit: true,
      enter(f) { f.play('dizzy', { restart: true }); f.vx = -f.facing * 3; },
      update(f, g) {
        f.stepAnim();
        f.x += f.vx;
        f.vx *= PHYS.friction;
        if (f.t >= MECH.guardCrushTicks) enter(f, g, 'stand');
      },
    },
    stunned: { // plné omráčení: závrať, soupeř má volný úder
      hit: true,
      enter(f) { f.play('dizzy', { restart: true }); f.vx = 0; },
      update(f, g) {
        f.stepAnim();
        if (f.t >= MECH.dizzyTicks) enter(f, g, 'stand');
      },
    },
    roarUp: { // aktivace krvežíznivosti: krátký řev (zranitelný)
      enter(f) { f.play(f.data.sprites.anims.roar ? 'roar' : 'taunt', { restart: true }); f.vx = 0; },
      update(f, g) {
        f.stepAnim();
        if (f.t >= MECH.roarTicks) enter(f, g, 'stand');
      },
    },
    taunt: { // posměch: dokončený přidá fury, přerušený nic
      enter(f) { f.play('taunt', { restart: true }); f.vx = 0; f.emit('taunt'); },
      update(f, g) {
        f.stepAnim();
        if (f.animDone || f.t >= MECH.tauntTicks) {
          f.mech.fury = Math.min(MECH.furyMax, f.mech.fury + MECH.furyTaunt);
          g.events.push({ type: 'mech', kind: 'taunt', side: f.side });
          enter(f, g, 'stand');
        }
      },
    },
    techPush: { // vymanění z hodu: oba od sebe
      enter(f, g, arg) { f.play('blockHit', { restart: true }); f.vx = arg.vx; f.invuln = 0; },
      update(f, g) {
        f.stepAnim();
        f.x += f.vx;
        f.vx *= PHYS.friction;
        if (f.t >= MECH.techPushTicks) enter(f, g, 'stand');
      },
    },
  };
}
