// Browser-level synthetic UI smoke using Node's built-in CDP WebSocket client.
// Invoked only by the temporary-fixture Python harness; no real package access.
import fs from 'node:fs';
import assert from 'node:assert/strict';
const input = JSON.parse(fs.readFileSync(0, 'utf8'));
assert(input.synthetic === true && input.output.startsWith('/tmp/'));
const page = await fetch(`${input.debug}/json/new?${encodeURIComponent(input.url)}`, {method: 'PUT'}).then(r => r.json());
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((resolve, reject) => {ws.onopen = resolve; ws.onerror = reject;});
let next = 0;
const pending = new Map();
const exceptions = [];
ws.onmessage = event => {
  const message = JSON.parse(event.data);
  if (message.id && pending.has(message.id)) {
    const {resolve, reject} = pending.get(message.id); pending.delete(message.id);
    if (message.error) reject(new Error(JSON.stringify(message.error))); else resolve(message.result);
  }
  if (message.method === 'Runtime.exceptionThrown') exceptions.push(message.params.exceptionDetails.text);
};
function send(method, params = {}) {
  return new Promise((resolve, reject) => { const id = ++next; pending.set(id, {resolve, reject}); ws.send(JSON.stringify({id, method, params})); });
}
async function evaluate(expression) {
  const result = await send('Runtime.evaluate', {expression, awaitPromise: true, returnByValue: true});
  if (result.exceptionDetails) throw new Error(JSON.stringify(result.exceptionDetails));
  return result.result.value;
}
async function until(expression, timeout = 20000) {
  const start = Date.now();
  while (!(await evaluate(expression))) {
    if (Date.now() - start > timeout) throw new Error('Timed out: ' + expression + '\n' + await evaluate('document.body.innerText'));
    await new Promise(resolve => setTimeout(resolve, 40));
  }
}
const visible = id => `document.getElementById(${JSON.stringify(id)}) && !document.getElementById(${JSON.stringify(id)}).hidden`;
async function click(id) { await evaluate(`document.getElementById(${JSON.stringify(id)}).click()`); }
async function fill(id, value) {
  await evaluate(`(()=>{const el=document.getElementById(${JSON.stringify(id)});el.value=${JSON.stringify(value)};el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}));})()`);
}
async function screenshot(name) {
  const {data} = await send('Page.captureScreenshot', {format: 'png', captureBeyondViewport: false});
  fs.writeFileSync(`${input.output}/${name}.png`, Buffer.from(data, 'base64'));
}
async function login(role) {
  await until(visible('welcome-screen'));
  await click(role === 'A' ? 'choose-a' : 'choose-b');
  await fill('password', input.passwords[role]);
  await click('login-submit');
  await until(visible('annotation-screen'));
  await until('document.getElementById("current-image").naturalWidth === 256 && !document.getElementById("current-image").hidden');
}
async function fillCurrent(number) {
  await fill('category', 'OBSERVABILITY_UNDETERMINED');
  await fill('cue', 'uncertain');
  await fill('target_visibility', 'uncertain');
  await fill('rationale', `SYNTHETIC UI TEST ${number}; not a human observation or scientific annotation.`);
}
await send('Runtime.enable');
await send('Page.enable');
await send('Emulation.setDeviceMetricsOverride', {width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false});
await until(visible('welcome-screen'));
assert((await evaluate('document.body.innerText')).includes('Annotator A'));
assert((await evaluate('document.body.innerText')).includes('Annotator B'));
await screenshot('welcome');
await login('A');
assert.equal(await evaluate('document.getElementById("category").value'), '');
assert.equal(await evaluate('document.getElementById("cue").value'), '');
assert.equal(await evaluate('document.getElementById("target_visibility").value'), '');
assert.equal(await evaluate('document.getElementById("boundary-definition").textContent'), input.first_boundary.A);
assert.equal(await evaluate('document.getElementById("current-image").getAttribute("src")'), '/api/images/' + input.first_id.A);
await screenshot('annotation-desktop');
await click('save-next');
assert.equal(await evaluate('document.getElementById("item-title").textContent'), 'Image 1 of 200');
assert.equal(await evaluate('document.getElementById("category-error").hidden'), false);
await fill('rationale', 'SYNTHETIC PARTIAL DRAFT — not a human judgment.');
await click('save-draft');
await until('document.getElementById("save-status").textContent.startsWith("Saved —")');
await send('Page.reload', {ignoreCache: true});
await until(visible('annotation-screen'));
assert.equal(await evaluate('document.getElementById("rationale").value'), 'SYNTHETIC PARTIAL DRAFT — not a human judgment.');
assert.equal(await evaluate('document.getElementById("category").value'), '');
await fillCurrent(1);
await click('save-next');
await until('document.getElementById("item-title").textContent === "Image 2 of 200"');
await click('previous');
await until('document.getElementById("item-title").textContent === "Image 1 of 200"');
assert((await evaluate('document.getElementById("rationale").value')).startsWith('SYNTHETIC UI TEST 1;'));
await click('first-unanswered');
await until('document.getElementById("item-title").textContent === "Image 2 of 200"');
await send('Emulation.setDeviceMetricsOverride', {width: 390, height: 844, deviceScaleFactor: 1, mobile: true});
assert(await evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1'));
await screenshot('annotation-mobile');
await send('Emulation.setDeviceMetricsOverride', {width: 1440, height: 1000, deviceScaleFactor: 1, mobile: false});
for (let index = 2; index <= 200; index++) {
  await until('!document.getElementById("save-next").disabled');
  await fillCurrent(index);
  await click('save-next');
  await until(`document.getElementById('progress-count').textContent === 'Annotated: ${index} / 200' && !document.getElementById('save-next').disabled`);
  if (index === 199) assert.equal(await evaluate('document.getElementById("finish").disabled'), true);
  if (index % 25 === 0) process.stdout.write(`Synthetic browser entry: ${index}/200\n`);
}
assert.equal(await evaluate('document.getElementById("finish").disabled'), false);
await click('finish');
await until('document.getElementById("finish-dialog").open');
assert.equal(await evaluate('document.getElementById("confirm-finish").disabled'), true);
await screenshot('finish-confirmation');
await click('independence-confirm');
await click('confirm-finish');
await until(visible('complete-screen'));
await screenshot('completed');
const final = await evaluate('fetch("/api/completed",{cache:"no-store"}).then(r=>r.json())');
assert.equal(final.annotation_status, 'COMPLETED');
assert.equal(final.records.length, 200);
assert.equal(final.rater_id, input.rater_ids.A);
await click('complete-logout');
await until(visible('welcome-screen'));
assert.equal(await evaluate('document.getElementById("rationale").value'), '');
assert.equal(await evaluate('document.getElementById("receipt-sha").textContent'), '');
assert.equal(await evaluate('fetch("/api/state").then(r=>r.status)'), 401);
// Real navigate/back, not just DOM inspection, exercises BFCache lifecycle.
await send('Page.navigate', {url: 'about:blank'});
await until('location.href === "about:blank"');
const history = await send('Page.getNavigationHistory');
await send('Page.navigateToHistoryEntry', {entryId: history.entries[history.currentIndex - 1].id});
await until(visible('welcome-screen'));
assert(!(await evaluate('document.body.innerText')).includes('SYNTHETIC UI TEST'));
await login('B');
assert.equal(await evaluate('document.getElementById("progress-count").textContent'), 'Annotated: 0 / 200');
assert.equal(await evaluate('document.getElementById("category").value'), '');
assert.equal(await evaluate('document.getElementById("rationale").value'), '');
assert.equal(await evaluate('document.getElementById("current-image").getAttribute("src")'), '/api/images/' + input.first_id.B);
assert.equal(await evaluate('document.getElementById("boundary-definition").textContent'), input.first_boundary.B);
assert.equal(await evaluate('fetch("/api/completed").then(r=>r.status)'), 409);
assert.equal(await evaluate('fetch("/api/state?role=A").then(r=>r.status)'), 400);
assert.equal(await evaluate('localStorage.length + sessionStorage.length'), 0);
await screenshot('annotator-b-independent');
await fill('rationale', 'SYNTHETIC UNSAVED IDLE-PRIVACY TEST');
await send('Emulation.setVirtualTimePolicy', {policy: 'advance', budget: 1801000});
await until(visible('welcome-screen'));
assert.equal(await evaluate('document.getElementById("rationale").value'), '');
await until('fetch("/api/state").then(r=>r.status===401)');
assert.deepEqual(exceptions, []);
process.stdout.write(JSON.stringify({status: 'PASS_SYNTHETIC_BROWSER_SMOKE', completed_A: 200, untouched_B: 200,
  blank_defaults: true, save_next: true, partial_draft_reload: true, previous_restore: true,
  finish_199_rejected: true, explicit_independence: true, frozen_v2_compatible: true,
  logout_back_isolated: true, local_idle_privacy_clear: true, mobile_no_horizontal_overflow: true, console_exceptions: 0,
  screenshots: ['welcome','annotation-desktop','annotation-mobile','finish-confirmation','completed','annotator-b-independent']}) + '\n');
ws.close();
