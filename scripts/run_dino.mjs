import { spawn } from 'node:child_process';
import { appendFileSync, writeFileSync } from 'node:fs';
import { createInterface } from 'node:readline';
import { setTimeout as sleep } from 'node:timers/promises';
import { fileURLToPath } from 'node:url';
import { makeController } from './dino_controller.mjs';

const python = process.env.DINO_PYTHON || 'python';
const timeLimit = Number(process.argv[2] ?? 1320) * 1000;
const attemptLimit = Number(process.argv[3] ?? 12);
const logPath = process.argv[4];
if (!(Number.isFinite(timeLimit) && timeLimit > 0 && Number.isInteger(attemptLimit) && attemptLimit > 0)) {
  console.error('Usage: node run_dino.mjs [seconds] [attempts] [new-log-path]');
  process.exit(2);
}
if (logPath) {
  try {
    writeFileSync(logPath, '', { flag: 'wx' });
  } catch {
    console.error('Could not create a new Dino run log.');
    process.exit(1);
  }
}

const started = performance.now();
const samplerErrors = new Set([
  'game_process_count', 'unsupported_game_build', 'game_access_failed', 'controller_already_running',
  'stop_requested', 'game_not_foreground', 'pointer_moved', 'unknown_command', 'sampler_exited', 'python_not_found',
]);

const sampler = spawn(python, ['-B', '-u', fileURLToPath(new URL('./sample_course.py', import.meta.url)), '--play'], {
  windowsHide: true,
  stdio: ['pipe', 'pipe', 'ignore'],
});
const lines = createInterface({ input: sampler.stdout })[Symbol.asyncIterator]();
let error;
sampler.on('error', failure => { error = failure; });
sampler.stdin.on('error', failure => { error = failure; });

async function request(command) {
  if (error) throw error;
  sampler.stdin.write(`${command}\n`);
  const response = await lines.next();
  if (response.done) throw error ?? new Error('sampler_exited');
  const value = JSON.parse(response.value);
  if (value?.error) throw new Error(value.error);
  return value;
}

function report(event, details) {
  const record = JSON.stringify({ elapsedMs: Math.round(performance.now() - started), event, ...details });
  if (logPath) appendFileSync(logPath, `${record}\n`);
  else console.log(record);
}

async function waitForMenu(deadline) {
  while (performance.now() < deadline) {
    const state = await request('s');
    if (state && Math.abs(state.s) < 5 && state.speed < 1) return true;
    await sleep(150);
  }
  return false;
}

try {
  await request('arm');
  const controller = makeController({ getScreenshot: async () => undefined, click: () => request('click') },
    () => request('s'), { inputLead: 0.02, pollInterval: 5, progress: meters => report('distance', { meters }) });
  const deadline = performance.now() + timeLimit;
  for (let attempt = 1; attempt <= attemptLimit && performance.now() < deadline; attempt++) {
    if (!await waitForMenu(deadline)) break;
    report('start', { attempt });
    await controller.start();
    const result = await controller.advance(deadline - performance.now());
    report('end', { attempt, meters: Math.round(result.best / 100), ...result });
    if (result.reached) {
      await waitForMenu(performance.now() + 40000);
      break;
    }
  }
} catch (failure) {
  const code = failure.code === 'ENOENT' ? 'python_not_found' : failure.message;
  const reason = samplerErrors.has(code) ? code : 'controller_error';
  report('stop', { reason });
  process.exitCode = 1;
} finally {
  sampler.stdin.end('stop\n');
}
