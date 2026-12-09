// t_commands.mjs — rozpoznávání příkazů: pohyby, shovívavost, relativní směry, falešné shody.
import { BTN, DIR } from '../../src/config.js';
import { createHistory, matchCommand, parseCommand } from '../../src/core/commands.js';
import { check, done } from './lib.mjs';

const D = { N: 0, F: DIR.RIGHT, B: DIR.LEFT, D: DIR.DOWN, U: DIR.UP, DF: DIR.DOWN | DIR.RIGHT, DB: DIR.DOWN | DIR.LEFT };
/** Přehraje posloupnost [[směr, tlačítko, snímky], …] a vrátí historii (bojovník hledí doprava, facing = 1). */
function play(seq, facing = 1) {
  const h = createHistory();
  for (const [dir, btn, n] of seq) for (let i = 0; i < n; i++) h.push(D[dir] | (i === 0 && btn ? BTN[btn] : 0), facing);
  return h;
}
const hit = (seq, cmd, facing = 1) => matchCommand(play(seq, facing), parseCommand(cmd)) >= 0;

check(hit([['B', 0, 4], ['F', 0, 3], ['F', 'HP', 1]], 'B,F+HP'), 'B,F+HP');
check(hit([['D', 0, 3], ['DF', 0, 2], ['F', 0, 2], ['F', 'LP', 1]], 'D,DF,F+LP'), 'čtvrtkruh D,DF,F+LP');
check(hit([['D', 0, 3], ['B', 0, 3], ['N', 'LP', 1]], 'D,B+LP'), 'D,B+LP s tlačítkem po puštění');
check(hit([['F', 0, 2], ['N', 0, 2], ['F', 0, 2], ['N', 0, 2], ['F', 'HP', 1]], 'F,F,F+HP'), 'F,F,F+HP (s puštěním)');
check(!hit([['F', 0, 12], ['F', 'HP', 1]], 'F,F,F+HP'), 'držené F není F,F,F');
check(hit([['D', 'HK', 1]], 'D+HK'), 'D+HK');
check(!hit([['F', 'HK', 1]], 'D+HK'), 'F+HK není D+HK');
check(hit([['F', 0, 4], ['B', 0, 3], ['F', 0, 3], ['B', 0, 3], ['N', 'BL', 1]], 'F,B,F,B+BL'), 'animalita F,B,F,B+BL');
check(!hit([['B', 0, 3], ['N', 0, 30], ['F', 'HP', 1]], 'B,F+HP'), 'příliš dlouhá pauza mezi kroky');
// zrcadlo: bojovník hledí doleva, fyzicky vpravo = vzad
check(hit([['F', 0, 4], ['B', 0, 3], ['B', 'HP', 1]], 'B,F+HP', -1), 'směry relativně k natočení');
// tlačítko smí přijít se zpožděním, ale ne pozdě
check(hit([['B', 0, 3], ['F', 0, 3], ['N', 0, 2], ['N', 'HP', 1]], 'B,F+HP'), 'tlačítko 2 snímky po směru');
check(!hit([['B', 0, 3], ['F', 'HP', 1], ['N', 0, 6]], 'B,F+HP'), 'staré stisknutí se nepočítá');
done('příkazy');
