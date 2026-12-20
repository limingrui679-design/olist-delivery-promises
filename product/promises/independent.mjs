// Refit quotes by sorting the orders of other destinations. Check sharp day-order
// bounds by allocating the larger allowances to sorted marginal gains.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { measurements as data } from "../public/promises-data.js";
const gz = readFileSync(new URL("../../data/orders.csv.gz", import.meta.url));
const day = (s) => Date.parse(s) / 86400000;
const rows = gunzipSync(gz)
  .toString()
  .trim()
  .split("\n")
  .slice(1)
  .map((line) => {
    const [p, , s, q, y, z] = line.split(",");
    return { p, s, q: day(q) - day(p), t: day(y) - day(p), y, z };
  });
assert.equal(rows.length, 99441);
const dates = ["2018-01-01", "2018-04-01"];
const periods = [
  ["2018-01-01", "2018-03-01"],
  ["2018-04-01", "2018-07-01"],
  ["2018-07-01", "2018-09-01"],
];
const states = [...new Set(rows.map((r) => r.s))].sort();
assert.deepEqual(states, data.states);
const fits = dates.map((cut) => {
  const train = rows
    .filter((r) => r.p >= "2017-01-01" && day(cut) - day(r.p) >= 60 && r.y < cut && r.t >= 0)
    .sort((a, b) => a.t - b.t);
  return states.map((s) => {
    const pool = train.filter((r) => r.s !== s);
    return pool[Math.ceil((pool.length * 19) / 20) - 1].t;
  });
});
assert.deepEqual(fits, data.fits);
const sum = (xs) => xs.reduce((x, y) => x + y, 0);
const groups = periods.map(([a, b]) => {
  const eligible = rows.filter((r) => a <= r.p && r.p < b && r.q >= 0);
  return states.map((s) => eligible.filter((r) => r.s === s));
});
const rules = Array.from({ length: 36 }, (_, j) => [Math.floor(j / 9), j % 9 === 8 ? null : j % 9]);
assert.deepEqual(rules, data.rules);
function counts(group, k, block, up, down) {
  let wins = 0,
    losses = 0,
    pendingPlus = 0,
    pendingMinus = 0,
    add = 0,
    cut = 0;
  for (const r of group) {
    const known = r.t >= 0 && (block === 0 ? r.y < dates[1] : r.z === "delivered");
    const delta = fits[Number(block > 0)][k] - r.q;
    const step = delta > 0 ? Math.min(up, delta) : -Math.min(down ?? Infinity, -delta);
    if (step > 0) add += step;
    else if (step < 0) cut -= step;
    if (known) {
      const score = Number(r.t <= r.q + step) - Number(r.t <= r.q);
      wins += Number(score > 0);
      losses += Number(score < 0);
    } else {
      pendingPlus += Number(step > 0);
      pendingMinus += Number(step < 0);
    }
  }
  return [group.length, wins, losses, pendingPlus, pendingMinus, add, cut];
}
const panel = groups.map((gs, t) => rules.map(([a, b]) => gs.map((g, j) => counts(g, j, t, a, b))));
assert.deepEqual(panel, data.panel);
const options = panel[0].map((r, j) => {
  const n = sum(r.map((a) => a[0]));
  const lo = r.map((x) => x[1] - x[2] - x[4]);
  const change = sum(r.map((x) => x[5] - x[6]));
  const gross = sum(r.map((x) => x[5] + x[6]));
  return { j, n, change, gross, orders: sum(lo) / n, states: sum(lo.map((v, i) => v / r[i][0])) / 27 };
});
for (const mode of [0, 1]) {
  const metric = (v) => (mode ? Math.min(v.orders, v.states) : v.orders);
  for (let b = 0; b <= 6; b++) {
    const match = options
      .filter((v) => 2 * v.change <= b * v.n)
      .sort((x, y) => metric(y) - metric(x) || x.gross - y.gross || x.j - y.j)[0];
    assert.equal(match.j, data.plan[mode][b]);
  }
}
for (let b = 0; b <= 6; b++) {
  const [max, shrink] = data.rules[data.plan[1][b]];
  assert.equal(shrink, 0);
  for (let j = 0; j < 27; j++) {
    let count = 0,
      spent = 0;
    for (let w = 1; w <= 2; w++) {
      const slots = groups[w][j];
      const days = Object.groupBy(slots, (r) => r.p);
      const summary = [slots.length, 0, 0, 0, 0, 0];
      for (const d of Object.keys(days).sort()) {
        const orders = days[d];
        let extras = 0;
        for (const _ of orders) {
          const allowed = Math.floor(((count + 1) * b) / 2) - Math.floor((count * b) / 2);
          count++;
          extras += Number(allowed > Math.floor(b / 2));
        }
        summary[1] += extras;
        function marginal(r, limit, axis) {
          const extension = Math.min(limit, max, Math.max(0, fits[1][j] - r.q));
          if (axis < 4) return extension;
          if (r.t >= 0 && r.z === "delivered") return Number(r.t > r.q && r.t <= r.q + extension);
          return Number(axis === 5 && extension > 0);
        }
        for (const axis of [2, 3, 4, 5]) {
          const low = orders.map((r) => marginal(r, Math.floor(b / 2), axis));
          const gains = orders.map((r, i) => marginal(r, Math.ceil(b / 2), axis) - low[i]);
          gains.sort((x, y) => (axis % 2 ? y - x : x - y));
          summary[axis] += sum(low) + sum(gains.slice(0, extras));
        }
      }
      assert.deepEqual(summary, data.guard[b][w - 1][j]);
      spent += summary[3];
      assert(2 * spent <= b * count);
    }
  }
}
console.log(
  "2,916 state-policy cells, 14 calibration decisions and 378 guarded destination windows verified.",
);
