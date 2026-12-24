const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

function courseGaps(state) {
  const gaps = [];
  let end = -Infinity;
  let height = 0;
  for (const [a, b, z] of state.floor) {
    if (a - end > 94 && Number.isFinite(end)) {
      const region = state.water.find(([first,last]) => end > first - 180 && a < last + 180);
      if (region || a - end > 135) gaps.push({ start: end, end: a, height, landingHeight: z, kind: region?.[2] });
    }
    if (b > end) {
      end = b;
      height = z;
    }
  }
  return gaps.sort((a, b) => a.start - b.start);
}

function plan(state, gaps, cleared) {
  const { s, z, speed, jump, gravity } = state;
  const nearbyFloors = state.floor.filter(([a,b]) => a < s + speed * 2.6 && b > s - 650);
  const heightAt = position => {
    const ground = nearbyFloors.filter(([a,b]) => a - 12 <= position && b + 12 >= position);
    return ground.length ? Math.max(...ground.map(([, , top]) => top)) : -Infinity;
  };
  const steps = [];
  for (const [a, b, top, mesh] of nearbyFloors) {
    if (a < s + 21 || mesh.includes("slope") || mesh.includes("ramp")) continue;
    const previous = heightAt(a - 22);
    if (top > previous + 52 && top < previous + 220 && top > z + 42) {
      if (!gaps.some(g => g.start < a && a < g.end + 40)) {
        steps.push({ start: a - 42, end: a + 38, height: top, type: "step" });
      }
    }
  }
  const rocks = (state.scenery ?? []).filter(([a,b,top,name]) => {
    if (!name.startsWith("rocks_") && !name.startsWith("stones_")) return false;
    const ground = heightAt((a + b) / 2);
    return top > ground + 32 && top < ground + 180 && top > z + 25;
  });
  const pool = [
    ...gaps.map(g => ({ ...g, type: "water" })),
    ...state.traps.map(([start, end, height]) => ({ start, end, height, type: "spikes" })),
    ...steps,
    ...rocks.map(([a, b, height]) => ({ start: a - 39, end: b + 24, height, type: "rocks" })),
  ].filter(h => h.end > s - 5).sort((a, b) => a.start - b.start);
  const obstacle = pool.find(h => Math.round(h.start) !== cleared);
  if (!obstacle || obstacle.start - s > Math.max(1500, speed * 1.7)) return null;
  const before = obstacle.type === "water" ? 9 : Math.max(24, speed * 0.09);
  const latest = obstacle.start - before;
  const earliest = latest - speed * 0.84;
  const routes = [];
  const sample = Math.max(7, speed * 0.018);
  const floorAt = position => {
    const height = heightAt(position);
    if (Number.isFinite(height)) return height;
    const inGap = gaps.some(({ start, end }) => start <= position && position <= end);
    return inGap ? -Infinity : z;
  };
  for (let start = earliest; start <= latest; start += sample) {
    if (obstacle.type === "water" && gaps.some(g => g.start < start && start < g.end)) continue;
    const ground = obstacle.type === "water" ? obstacle.height : floorAt(start);
    const base = Number.isFinite(ground) ? ground : z;
    let valid = true;
    let landing = null;
    for (let t = 0.015; t <= 2 * jump / gravity + 0.27; t += 0.015) {
      const world = start + speed * t;
      const height = base + jump * t - gravity * t * t / 2;
      if (pool.some(h => h.type !== "water" && h.start - 8 < world && world < h.end + 8 && height < h.height + 20)) {
        valid = false;
        break;
      }
      const road = floorAt(world);
      if (t >= jump / gravity && height <= road + 2) {
        landing = world;
        break;
      }
      if (height < -68) {
        valid = false;
        break;
      }
    }
    if (!valid || landing === null || landing < obstacle.end - 11) continue;
    const next = pool.find(h => h.start > landing - 8);
    if (next && next.start - landing < Math.max(24, speed * 0.055)) continue;
    routes.push(start);
  }
  // Choose the middle of the widest consecutive range of viable takeoff points.
  let best = [];
  let chain = [];
  for (const start of routes) {
    if (chain.length && start - chain.at(-1) > sample * 1.2) chain = [];
    chain.push(start);
    if (chain.length > best.length) best = chain.slice();
  }
  const guess = obstacle.type === "water"
    ? obstacle.start - Math.max(27, speed * 0.055)
    : (obstacle.start + obstacle.end) / 2 - speed * jump / gravity;
  return { obstacle, aim: best.length ? best[Math.floor(best.length / 2)] : guess, planned: best.length };
}

export function makeController(game, sampleGame, { inputLead = 0.085, pollInterval = 11, progress = () => {} } = {}) {
  let shotId;
  let pendingShot;
  let lastJump = -Infinity;
  let lastMotion = 0;
  let best = 0;
  let priorPosition = 0;
  let run = 0;
  const log = [];
  const trace = [];
  let traceAt = -Infinity;
  let cleared = null;
  let lastReport = 0;

  async function observe() {
    const state = await game.getScreenshot();
    shotId = Array.isArray(state) ? state[0].id : undefined;
  }

  function prepare() {
    if (!pendingShot) {
      pendingShot = observe();
      pendingShot.catch(() => {});
    }
  }

  async function click(refresh = true) {
    if (pendingShot) await pendingShot;
    pendingShot = null;
    await game.click([1200, 340], shotId ? { screenshotId: shotId } : {});
    if (refresh) prepare();
  }

  async function start() {
    prepare();
    await click();
    run++;
    lastJump = -Infinity;
    lastMotion = performance.now();
    priorPosition = 0;
    best = 0;
    cleared = null;
    trace.length = 0;
    traceAt = -Infinity;
    lastReport = 0;
  }

  async function advance(milliseconds) {
    const until = performance.now() + milliseconds;
    while (performance.now() < until) {
      const state = await sampleGame();
      if (!state) {
        await sleep(30);
        continue;
      }
      if (state.s > priorPosition + 1) lastMotion = performance.now();
      priorPosition = state.s;
      best = Math.max(best, state.s);
      if (best >= lastReport + 5000) {
        lastReport = best;
        progress(Math.round(best / 100));
      }
      const stalled = performance.now() - lastMotion;
      if (best > 250 && (state.s < best - 170 || stalled > 1200)) {
        if (pendingShot) await pendingShot;
        pendingShot = null;
        log.push({ run, stopped: Math.round(best), state: [Math.round(state.s), Math.round(state.z), state.mode],
          near: state.floor.filter(([a,b]) => a < best + 425 && b > best - 200).map(f=>f.slice(0,3).map(Math.round)),
          scenery: state.scenery?.filter(([a,b]) => a < best + 280 && b > best - 110).map(f=>[...f.slice(0,3).map(Math.round), f[3]]),
          chunks: state.chunks?.filter(([a]) => Math.abs(best-a) < 9000),
          traps: state.traps.filter(([a,b])=>a<best+650&&b>best-100).map(f=>f.map(Math.round)),
        });
        return { run, best: Math.round(best), stopped: true, log: log.splice(0), trace };
      }
      if (best >= 501000) return { run, best: Math.round(best), reached: true, log: log.splice(0) };
      const ready = state.mode === 1 || state.mode === 2;
      if (best > 250 && ready && stalled > 95 && performance.now() - lastJump > 330) {
        await click();
        lastJump = performance.now();
        log.push({ run, jumpAt: Math.round(state.s), z: Math.round(state.z), type: "step" });
        continue;
      }
      if (state.speed >= 250) {
        const action = plan(state, courseGaps(state), cleared);
        if (state.s > traceAt + 42) {
          traceAt = state.s;
          trace.push([
            Math.round(state.s), Math.round(state.z), state.mode,
            action?.obstacle.type, Math.round(action?.obstacle.start ?? 0),
            Math.round(action?.obstacle.end ?? 0), Math.round(action?.aim ?? 0),
          ]);
          if (trace.length > 42) trace.shift();
        }
        if (action) {
          const key = Math.round(action.obstacle.start);
          if (ready && performance.now() - lastJump > 300 && state.s >= action.aim - state.speed * inputLead) {
            await click();
            const after = await sampleGame();
            lastJump = performance.now();
            if (after?.mode === 3 && after.vz > 0) cleared = key;
            log.push({
              run, jumpAt: Math.round(state.s), z: Math.round(state.z), speed: Math.round(state.speed),
              target: key, to: Math.round(action.obstacle.end), type: action.obstacle.type,
              kind: action.obstacle.kind, alternatives: action.planned,
              after: after ? [Math.round(after.s), Math.round(after.z), Math.round(after.vz), after.mode] : null,
            });
          }
        }
      }
      await sleep(pollInterval);
    }
    return { run, best: Math.round(best), log: log.splice(0) };
  }

  return { start, advance };
}
