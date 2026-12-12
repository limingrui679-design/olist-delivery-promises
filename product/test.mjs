import "./check-comparison.mjs";
import { inventory, quote } from "./public/engine.js";
import fs from "node:fs";
import assert from "node:assert/strict";
const read = (file) => fs.readFileSync(new URL("public/" + file, import.meta.url), "utf8"),
  csv = (path) => {
    let [h, ...a] = read(path)
      .trim()
      .split(/\r?\n/)
      .map((x) => x.split(","));
    return a.map((r) => Object.fromEntries(h.map((k, i) => [k, r[i]])));
  };
let sim = inventory(JSON.parse(read("weeks.json"))),
  cache = {},
  n = 0;
for (let row of csv("uk-lead-periods.csv")) {
  let { lead_weeks, cap_percent, penalty, rule, date } = row,
    k = [lead_weeks, cap_percent, penalty, rule].join(".");
  const run = (cache[k] ??= sim(
      { lead: +lead_weeks, allowance: +cap_percent, penalty: +penalty },
      rule,
    )),
    v = run.steps.find((r) => r.row.date === date).row;
  for (let key of Object.keys(v))
    assert.equal(String(v[key]), row[key], key + " " + k + " " + date);
  n++;
}
console.log("Full UK stock parity", n);
let br = JSON.parse(read("routes.json"));
let m = 0;
for (const r of csv("br-quote-budget.csv")) {
  let v = quote(
    br.find((t) => t.period === r.period).rows,
    Number(r.quantile) * 100,
    r.allowance === "open" ? 999 : Number(r.allowance),
  );
  for (let [k, vv] of Object.entries({
    orders: v.n,
    verified: v.known,
    observed_on_time: v.ratio * 100,
    low_pp: v.low,
    high_pp: v.high,
    change_days: v.delta,
  }))
    assert(Math.abs(vv - r[k]) < 0.0000051, k);
  m++;
}
console.log("Olist bound checks", m);
for (let lead of [0, 2, 4])
  for (let cut of [0, 25, 50])
    for (let shock of [100, 125])
      for (let delay of [0, 2]) {
        let r = sim({ lead, cut, shock, delay }, "marginal", [{ 0: 0 }]);
        for (const { row: x } of r.steps) {
          assert(x.purchased <= r.cap);
          assert(x.opening + x.received === x.ending + x.filled);
          assert(x.demand === x.lost + x.filled);
        }
      }
assert.throws(() => sim({}, "marginal", [{ 0: -1 }]));
console.log("Order validation and stock balance passed");
