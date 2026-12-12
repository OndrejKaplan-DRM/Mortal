// mechfx.js — jak se systémy z mechanics.js projeví hráči: nápis (malý u strany útočníka, nebo velký uprostřed),
// hlasatel, zvuk a efekt. Události { type: 'mech', kind, side, … } posílá simulace (game.events).

const C = { gold: [1, 0.85, 0.25], red: [1, 0.22, 0.12], blue: [0.45, 0.75, 1], white: [1, 1, 1], green: [0.4, 1, 0.45], violet: [0.85, 0.5, 1] };

// kind → [nápis, barva, velký?, hlasatel, zvuk]
export const MECH_FX = {
  counter: ['COUNTER', C.gold, false, 'counter', null],
  punish: ['PUNISH', C.red, false, 'punish', null],
  reversal: ['REVERSAL', C.blue, false, 'reversal', null],
  enhanced: ['ENHANCED', C.violet, false, null, 'magic_pop'],
  firstBlood: ['FIRST BLOOD', C.red, true, 'first_blood', null],
  boneBreaker: ['BONE BREAKER', C.white, true, 'bone_breaker', 'bone_crack'],
  deflect: ['DEFLECT', C.white, false, 'deflect', 'deflect_clang'],
  escape: ['ESCAPE', C.green, false, 'escape', 'escape'],
  guardCrush: ['GUARD CRUSH', C.blue, true, 'guard_crush', 'guard_crush'],
  dizzy: ['DIZZY', C.gold, false, 'dizzy', null],
  bloodlust: ['BLOODLUST', C.red, true, 'bloodlust', 'bloodlust'],
  breaker: ['BREAKER', C.blue, true, 'breaker', 'breaker'],
  deathBlow: ['DEATH BLOW', C.red, true, 'death_blow', 'death_blow'],
  deathBlowHit: [null, null, false, null, 'bone_crack'],
  wallBounce: ['WALL BOUNCE', C.gold, false, null, 'body_slam'],
  groundBounce: ['GROUND BOUNCE', C.gold, false, null, 'body_slam'],
  armor: ['ARMOR', C.white, false, null, 'armor_clank'],
  quickRise: ['QUICK RISE', C.green, false, null, null],
  airThrow: ['AIR THROW', C.gold, false, null, 'throw'],
  taunt: ['TAUNT', C.violet, false, null, null],
  string: [null, C.gold, false, 'kombo', null],
  mercy: ['MERCY', C.green, true, 'mercy', null],
  endurance: ['ENDURANCE', C.gold, true, 'endurance', null],
  baby: [null, null, false, null, 'baby_cry'],
  acidSplash: [null, null, false, null, 'acid_splash'],
  chasmImpact: [null, null, false, null, 'gore_big'],
  sizzle: [null, null, false, 'sizzle', 'sizzle'],
};

/** Zpracuje událost systému: nápis do HUD, hlasatel, zvuk, efekt na scéně. */
export function mechEvent(app, g, e) {
  const spec = MECH_FX[e.kind];
  if (!spec) return;
  const [text, color, big, line, sfx] = spec;
  const { hud, fx } = app;
  if (e.kind === 'string') {
    if (e.n >= 3) hud.popup(e.side, `${e.n}-HIT KOMBO`, color);
    if (e.n >= 4) app.say('kombo');
    return;
  }
  if (e.kind === 'sizzle') hud.sizzle(e.side);
  if (text) {
    if (big) hud.banner(text, { color, t: 80 });
    else hud.popup(e.side, text, color);
  }
  if (line) app.say(line);
  if (sfx) app.sfx(sfx);
  const f = g.fighters[e.side];
  switch (e.kind) {
    case 'deflect': if (e.point) fx.spark(e.point.x, e.point.y); app.renderer.fx.flash = 0.25; break;
    case 'boneBreaker': case 'deathBlowHit': app.renderer.fx.flash = 0.8; app.renderer.fx.flashColor = [1, 1, 1]; app.renderer.fx.shake = 12; break;
    case 'deathBlow': app.renderer.fx.flash = 0.5; app.renderer.fx.flashColor = [0.9, 0.05, 0.02]; break;
    case 'guardCrush': fx.spark(f.x, 100); app.renderer.fx.shake = 5; break;
    case 'bloodlust': app.renderer.fx.flash = 0.35; app.renderer.fx.flashColor = [0.8, 0, 0]; break;
    case 'acidSplash': fx.acid?.(e.x, 0, 40); break;
    case 'chasmImpact': fx.blood(e.x, 0, 1, 20); break;
    default: break;
  }
}
