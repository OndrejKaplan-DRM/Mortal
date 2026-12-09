// settings.js — jediné schéma uživatelských nastavení (std-core createSettings). Nikdo jiný nečte localStorage.

import { AUDIO_SCHEMA, createSettings } from './std/std-core.js';

export const SCHEMA = {
  ...AUDIO_SCHEMA,
  'audio.voice': { type: 'number', default: 1, min: 0, max: 1, step: 0.05, label: 'Hlasatel a hlasy', group: 'Zvuk' },
  'audio.ambient': { type: 'number', default: 0.8, min: 0, max: 1, step: 0.05, label: 'Prostředí (vodopád, vítr)', group: 'Zvuk' },
  'game.difficulty': { type: 'number', default: 2, min: 0, max: 4, step: 1, label: 'Obtížnost (0–4)', group: 'Hra' },
  'game.blood': { type: 'enum', default: 'comic', options: [{ value: 'comic', label: 'komiksová' }, { value: 'mild', label: 'střídmá' }, { value: 'off', label: 'žádná' }], label: 'Krev', group: 'Hra' },
  'game.timer': { type: 'bool', default: true, label: 'Časovač kola', group: 'Hra' },
  'input.mode': { type: 'enum', default: 'single', options: [{ value: 'single', label: 'jeden hráč (obě sady kláves)' }, { value: 'versus', label: 'dva hráči na klávesnici' }], label: 'Klávesnice', group: 'Ovládání' },
  'video.scale': { type: 'enum', default: 'integer', options: [{ value: 'integer', label: 'ostré (celé násobky)' }, { value: 'fill', label: 'přes celou obrazovku' }], label: 'Zvětšení obrazu', group: 'Obraz', scope: 'device' },
  'video.fbScale': { type: 'number', default: 1, min: 1, max: 3, step: 1, label: 'Vnitřní rozlišení (×640×360)', group: 'Obraz', scope: 'device', restart: true },
  'dev.enabled': { type: 'bool', default: false, label: 'Vývojářský režim', group: 'Vývojář', scope: 'dev' },
};

export function makeSettings() {
  return createSettings({ schema: SCHEMA, key: 'mortal.settings', version: 1 });
}
