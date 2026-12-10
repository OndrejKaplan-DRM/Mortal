// settings.js — jediné schéma uživatelských nastavení (std-core createSettings). Nikdo jiný nečte localStorage.

import { AUDIO_SCHEMA, createSettings } from './std/std-core.js';

export const SCHEMA = {
  ...AUDIO_SCHEMA,
  'audio.voice': { type: 'number', default: 1, min: 0, max: 1, step: 0.05, label: 'Announcer and voices', group: 'Sound' },
  'audio.ambient': { type: 'number', default: 0.8, min: 0, max: 1, step: 0.05, label: 'Ambience (water, wind)', group: 'Sound' },
  'game.difficulty': { type: 'number', default: 2, min: 0, max: 4, step: 1, label: 'Difficulty (0–4)', group: 'Game' },
  'game.blood': { type: 'enum', default: 'full', options: [{ value: 'full', label: 'full' }, { value: 'mild', label: 'mild' }, { value: 'off', label: 'off' }], label: 'Blood', group: 'Game' },
  'game.timer': { type: 'bool', default: true, label: 'Round timer', group: 'Game' },
  'input.mode': { type: 'enum', default: 'single', options: [{ value: 'single', label: 'one player (both key sets)' }, { value: 'versus', label: 'two players on one keyboard' }], label: 'Keyboard', group: 'Controls' },
  'video.scale': { type: 'enum', default: 'integer', options: [{ value: 'integer', label: 'sharp (integer multiples)' }, { value: 'fill', label: 'fill the screen' }], label: 'Scaling', group: 'Video', scope: 'device' },
  'video.fbScale': { type: 'number', default: 1, min: 1, max: 3, step: 1, label: 'Internal resolution (×640×360)', group: 'Video', scope: 'device', restart: true },
  'dev.enabled': { type: 'bool', default: false, label: 'Developer mode', group: 'Developer', scope: 'dev' },
};

export function makeSettings() {
  return createSettings({ schema: SCHEMA, key: 'mortal.settings', version: 1 });
}
