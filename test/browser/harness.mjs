// harness.mjs — spuštění hry v headless Chromiu (Playwright + SwiftShader) nad místním serverem dist/.
import { serve } from '../../tools/serve.mjs';

const PW = process.env.PLAYWRIGHT_MODULE || '/opt/npm-tools/node_modules/playwright/index.mjs';

export async function launch({ hash = '#dev', width = 1280, height = 720 } = {}) {
  const { chromium } = await import(PW);
  const srv = await serve('dist', 0);
  const port = srv.address().port;
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'] });
  const page = await browser.newPage({ viewport: { width, height } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(`pageerror: ${e.message}`));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(`console: ${m.text()}`); });
  await page.goto(`http://localhost:${port}/${hash}`);
  await page.waitForFunction(() => window.__mortal && window.__mortal.app && window.__mortal.app.screen, null, { timeout: 60000 });
  return {
    page, errors,
    async close() { await browser.close(); srv.close(); },
    /** Zastaví smyčku a krokuje simulaci ručně (deterministicky, nezávisle na fps swiftshaderu). */
    async manual() { await page.evaluate(() => { window.__mortal.pause(true); }); },
    async steps(n, inputs) {
      return page.evaluate(([n2, inp]) => {
        const M = window.__mortal;
        const app = M.app;
        for (let i = 0; i < n2; i++) {
          if (inp) app.input.sample = () => inp.slice();
          M.loop.step(1);
        }
        return true;
      }, [n, inputs || null]);
    },
  };
}
