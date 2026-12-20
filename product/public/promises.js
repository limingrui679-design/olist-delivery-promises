// Olist, Brazilian E-Commerce Public Dataset v2. Adapted aggregates under CC BY-NC-SA 4.0.
import { measurements } from "./promises-data.js";
const { states, panel, plan, rules, guard } = measurements;
const signed = (n, d = 2) => (n > 0 ? "+" : n < 0 ? "−" : "") + Math.abs(n).toFixed(d);
const sum = (rows, j) => rows.reduce((s, r) => s + r[j], 0);
const fixedLabel = ([up, down]) =>
  !up && !down ? "No change" : "+" + up + " / " + (down == null ? "no floor" : "−" + down) + " days";
export const delivery = {
  name: "allowance",
  tab: "deliver",
  tabs: ["deliver"],
  source:
    "https://github.com/limingrui679-design/olist-delivery-promises/tree/666ede7590165255749c2a21f35a2872b8831d2b/data",
  attribution: true,
  title: "Can a delivery promise stay within its original time budget?",
  cta: "Test the budget",
  icon: '<path d="M1 19H45M5 15V5H16V15M27 15V10H40V15M10 2V18M34 7V18"/>',
  fields: [
    ["budget", "Extra days per order", guard.map((_, i) => [i, (i / 2).toFixed(1) + " days"]), 2],
    [
      "period",
      "2018 evaluation",
      [
        [0, "April to June"],
        [1, "July to August"],
      ],
      1,
    ],
    [
      "weight",
      "On-time gains",
      [
        ["orders", "Per order"],
        ["states", "Equal states"],
      ],
      "orders",
    ],
    ["reference", "Compare limits (+ / −)", rules.map((rule, j) => [j, fixedLabel(rule)]), 30],
  ],
  inspect({ budget, period, weight, reference }) {
    const b = +budget / 2;
    const idx = plan[1][budget],
      chosen = rules[idx][0];
    const train = panel[0][idx],
      hold = panel[1 + Number(period)],
      fixed = hold[reference],
      fit = hold[idx],
      cap = guard[budget][period];
    const avg = (rows, f) =>
      weight === "orders"
        ? (100 * rows.reduce((v, r) => v + f(r), 0)) / sum(rows, 0)
        : (100 * rows.reduce((v, r) => v + f(r) / r[0], 0)) / rows.length;
    const lower = (x) => x[1] - x[2] - x[4],
      upper = (x) => x[1] - x[2] + x[3];
    const days = (x) => (sum(x, 5) - sum(x, 6)) / sum(x, 0);
    const interval = (x, y) => signed(x) + " to " + signed(y);
    const intervalLabel = (x) => interval(avg(x, lower), avg(x, upper));
    const g0 = avg(cap, (x) => x[4]),
      g1 = avg(cap, (x) => x[5]);
    const n = sum(cap, 0),
      low = sum(cap, 2) / n,
      high = sum(cap, 3) / n;
    const title = days(fit) > b ? " exceeds" : " stays within";
    const restricted = low === high ? low.toFixed(3) : low.toFixed(3) + "–" + high.toFixed(3);
    return {
      symmetric: true,
      legend: "Lower bound on on-time gains (pp)",
      bars: [
        ["Fixed limits", avg(fixed, lower)],
        ["Calibrated", avg(fit, lower)],
        ["At checkout", g0],
      ].map(([a, v]) => [a, v, signed(v)]),
      caption:
        "Versus the original promise. Allowing for missing receipts and unknown arrival order gives " +
        intervalLabel(fixed) +
        " pp for fixed limits, " +
        intervalLabel(fit) +
        " for calibration and " +
        interval(g0, g1) +
        " at checkout.",
      headline: "The early rule" + title + " the " + b.toFixed(1) + "-day target.",
      note:
        "Jan–Feb selected up to " +
        chosen +
        " extra days with no shortening. Added time per order went from " +
        days(train).toFixed(3) +
        " to " +
        days(fit).toFixed(3) +
        " days. Limiting each state’s cumulative allowance at checkout gives " +
        restricted +
        " days across " +
        n.toLocaleString("en-US") +
        " orders. These are promised days. Transit times stay fixed.",
      csv: [
        [
          "state",
          "period",
          "weight",
          "budget_days",
          "orders",
          "fixed_extension",
          "fixed_shortening",
          "fixed_net_days",
          "fixed_low",
          "fixed_high",
          "calibrated_extension",
          "calibrated_net_days",
          "calibrated_low",
          "calibrated_high",
          "guard_min_days",
          "guard_max_days",
          "guard_low",
          "guard_high",
        ],
        ...states.map((s, i) => {
          const x = fixed[i],
            y = fit[i],
            z = cap[i];
          return [
            s,
            +period ? "Jul-Aug" : "Apr-Jun",
            weight,
            b,
            x[0],
            rules[reference][0],
            rules[reference][1] ?? "unbounded",
            x[5] - x[6],
            lower(x),
            upper(x),
            chosen,
            y[5] - y[6],
            lower(y),
            upper(y),
            ...z.slice(2),
          ];
        }),
      ],
    };
  },
};
