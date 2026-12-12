import {
  start,
  $,
  all,
  e,
  f,
  pct,
  delta,
  sum,
  clamp,
  valid,
  num,
  b,
  sel,
  inp,
  seg,
  stats,
  table,
  bar,
  svg,
  chart,
  intro,
  get,
  toast,
  download,
} from "./studio.js";
import { inventory, quote, rules } from "./engine.js";
const [uk, br] = await Promise.all([get("weeks.json"), get("routes.json")]),
  sim = inventory(uk);
const opt = Object.entries(rules),
  states = ["All", ...new Set(br.flatMap((x) => x.rows.map((a) => a[0])).sort())];
const initial = {
  tab: "buy",
  lead: 2,
  allowance: 100,
  penalty: 4,
  shock: 100,
  delay: 0,
  cut: 0,
  rule: "marginal",
  edits: {},
  past: [],
  sku: -1,
  page: 0,
  period: 1,
  q: 95,
  days: 3,
  state: "All",
  unseal: false,
};
const choices = {
  lead: [0, 2, 4],
  allowance: [50, 100, 150],
  penalty: [4, 19],
  shock: [100, 125, 150],
  delay: [0, 2, 4],
  cut: [0, 25, 50],
  period: [0, 1],
  q: [95, 97.5],
  days: [0, 1, 2, 3, 5, 7, 999],
};
const tabs = [
  ["buy", "Purchase desk"],
  ["book", "Cost ledger"],
  ["deliver", "Delivery promises"],
];
const capopts = choices.days.map((x) => [
  x,
  x === 999 ? "No cap" : x + " more day" + (x === 1 ? "" : "s"),
]);
function orderPlan(s) {
  return sim(s, s.rule, [...s.past, s.edits], Math.min(8, s.past.length + 1));
}
function clear(s) {
  s.edits = {};
  s.past = [];
  s.sku = -1;
  s.page = 0;
}
let visitItem = false;
function act(s, k, v) {
  if (k in choices) {
    if (!choices[k].includes(+v)) throw Error("Choose a listed scenario.");
    s[k] = +v;
    if (["period", "q", "days"].includes(k)) {
      s.unseal = false;
      return;
    }
    clear(s);
  } else if (k === "rule") {
    s.rule = valid(v, Object.keys(rules));
    clear(s);
  } else if (k === "state") s.state = valid(v, states);
  else if (k === "reveal") s.unseal = true;
  else if (k === "sku") {
    s.sku = num(v, 0, 1083);
    visitItem = true;
  } else if (k === "lookup") {
    const id = uk.codes.indexOf($("#find").value.trim().toUpperCase());
    if (id < 0) throw Error("Enter a SKU in this cohort.");
    s.sku = id;
    visitItem = true;
  } else if (k === "page") s.page = num(v, 0, 135);
  else if (k === "adjust") {
    const plan = orderPlan(s),
      n = num($("#qty").value, 0, plan.cap);
    s.edits[s.sku] = n;
    orderPlan(s);
  } else if (k === "remove") {
    delete s.edits[s.sku];
  } else if (k === "commit") {
    if (s.past.length >= 8) return;
    s.past.push(s.edits);
    s.edits = {};
    s.sku = -1;
    s.page = 0;
    if (s.past.length === 8) s.tab = "book";
    return "top";
  } else if (k === "finish") {
    s.past.push(s.edits);
    s.edits = {};
    while (s.past.length < 8) s.past.push({});
    s.tab = "book";
    return "top";
  } else if (k === "restart") {
    s.tab = "buy";
    clear(s);
    return "top";
  } else if (k === "continue") {
    s.tab = "buy";
    return "top";
  }
}
function delivery(s) {
  const run = br[s.period],
    calc = (state, cap = s.days) => quote(run.rows, s.q, cap, state),
    r = calc(s.state),
    ranges = states
      .slice(1)
      .map((t) => [t, calc(t)])
      .sort((a, b) => b[1].pp - a[1].pp);
  let html = intro(
    "Olist  /  Brazil · delivery policy",
    "How many days would you promise?",
    "Set a limit on the extra days a seller can quote. Lock it in before seeing which orders beat the original promise.",
  );
  html += `<div class="panel stack"><div class="fields">${sel("Order cohort", "period", s.period, [
    [0, "Apr–Jun 2018"],
    [1, "Jul–Aug 2018"],
  ])}${sel("Route percentile", "q", s.q, [
    [95, "95th"],
    [97.5, "97.5th"],
  ])}${sel("Extension limit", "days", s.days, capopts)}${sel("Destination state", "state", s.state, states)}</div>
 ${stats([
   ["Orders", f(r.n)],
   ["Mean quoted days", f(r.days, 2)],
   ["Change in days", delta(r.delta, 2)],
 ])}
 ${s.unseal ? "" : b("Lock promise and reveal outcomes", "reveal", "", "primary")}</div>`;
  if (s.unseal)
    html += `<section class="two"><div class="panel"><h2>On time with a known receipt</h2>${bar("Original", r.old, 1, pct(r.old, 2), "#8492a2")}${bar("Revised", r.ratio, 1, pct(r.ratio, 2))}
 <p>${f(r.gains)} improve · ${f(r.losses)} slip. The revised promise changes the classification, while the delivery dates stay fixed.</p>
 <p class="note">With ${f(r.n - r.known)} dates missing, the change across all orders lies between ${delta(r.low, 2)} and ${delta(r.high, 2)} percentage points.</p></div>
 <div class="panel"><h2>What would another day buy?</h2>${table(
   ["Extra days", "Mean days", "On time", "Change, pp"],
   capopts.map(([x]) => {
     const m = calc(s.state, x);
     return [x === 999 ? "Open" : x, f(m.days, 2), pct(m.ratio, 2), delta(m.pp, 2)];
   }),
 )}</div></section>
 <section class="panel"><h2>Which destinations gained?</h2>${table(
   ["State", "Orders", "Receipts", "Original", "Revised", "Range across all orders, pp"],
   ranges.map(([t, x]) => [
     b(t, "state", t),
     f(x.n),
     f(x.known),
     pct(x.old, 2),
     pct(x.ratio, 2),
     delta(x.low, 2) + " to " + delta(x.high, 2),
   ]),
   "short",
 )}</section>`;
  html +=
    '<section class="small">Olist · CC BY-NC-SA 4.0 · 32,783 historical orders. This Brazilian study is independent of the UK purchase ledger.</section>';
  return {
    html,
    label: "BR · " + s.state + " · " + (s.days === 999 ? "open" : s.days + "d"),
    metrics: {
      Orders: r.n,
      Days: f(r.days, 2),
      Change: s.unseal ? delta(r.pp, 2) + " pp" : "Locked",
    },
    report: s.unseal ? { region: r, states: ranges } : { orders: r.n, quote: r.days },
  };
}
function ledger(s) {
  let n = s.past.length;
  if (!n)
    return {
      html:
        intro("Cost ledger", "Your first order is still open.") +
        b("Make a purchase", "continue", "", "primary"),
      metrics: { Reviews: 0 },
    };
  const full = sim(s, s.rule, s.past, n),
    bench = opt.map(([k, title]) => [title, sim(s, k, [], n)]),
    recent = bench[0][1],
    diff = full.cost - recent.cost;
  const ranking = uk.codes
    .map((x, i) => [
      x,
      sum(full.steps.map((a) => a.costs[i])),
      sum(recent.steps.map((a) => a.costs[i])),
      sum(full.steps.map((a) => a.orders[i])),
      sum(recent.steps.map((a) => a.orders[i])),
    ])
    .sort((a, b) => Math.abs(b[1] - b[2]) - Math.abs(a[1] - a[2]));
  const rows = full.steps.map((x) => x.row);
  let html = intro(
    "Inventory reconciliation · " + n + " of 8 reviews",
    "Where did the cost change?",
    `The plan costs <strong>${delta(diff)} units</strong> relative to recent sales. Each lost unit costs ${s.penalty} and each unit left on hand costs one per review.`,
  );
  html += `<div class="actions">${n < 8 ? b("Continue purchasing", "continue", "", "primary") : ""}${b("Start a new run", "restart")}</div><section class="panel">${stats(
    [
      ["Total cost", f(full.cost)],
      ["Demand filled", pct(full.filled / full.demand)],
      ["Lost units", f(full.lost)],
      ["Purchased", f(full.purchased)],
    ],
  )}</section>
 <section class="two"><div class="panel"><h2>Same starting stock, same limits</h2>${[["Your plan", full], ...bench].map(([k, v], i) => bar(k, v.cost, Math.max(full.cost, ...bench.map((t) => t[1].cost)), f(v.cost), i ? "#7d9ca1" : "#027660")).join("")}</div>
 <div class="panel"><h2>Cost by review</h2>${chart(
   [
     [rows.map((x) => x.cost), "#047464"],
     [recent.steps.map((x) => x.row.cost), "#bc5925", true],
   ],
   rows.map((v, i) => [i, v.date.slice(5)]),
   "Cost by review",
 )}<p class="small">Solid · chosen plan &nbsp; / &nbsp; Dashed · recent sales</p></div></section>
 <section class="panel"><h2>Stock reconciliation</h2>${table(
   [
     "Order date",
     "Opening",
     "Bought",
     "Received",
     "Filled",
     "Lost",
     "Closing",
     "In transit",
     "Cost",
   ],
   rows.map((x) => [
     x.date,
     ...["opening", "purchased", "received", "filled", "lost", "ending", "pipeline", "cost"].map(
       (k) => f(x[k]),
     ),
   ]),
 )}</section>
 <section class="panel"><h2>Largest contributions by item</h2><p>Cost differences include the stock carried into later reviews. Quantities compare total purchases over the same dates.</p>${table(
   ["SKU", "Your units", "Recent units", "Your cost", "Recent cost", "Difference"],
   ranking.slice(0, 20).map(([x, y, z, q, r]) => [x, f(q), f(r), f(y), f(z), delta(y - z)]),
   "short",
 )}</section>`;
  return {
    html,
    label: n + " reviews · " + rules[s.rule],
    metrics: { Reviews: n, Cost: full.cost, Fill: pct(full.filled / full.demand), "Δ cost": diff },
    report: {
      rows,
      skuColumns: ["sku", "cost", "recentCost", "orders", "recentOrders"],
      ranking,
      policies: Object.fromEntries(bench.map(([k, v]) => [k, v.cost])),
    },
  };
}
function buy(s) {
  let n = s.past.length;
  if (n === 8) return ledger(s);
  let run = orderPlan(s),
    step = run.steps[n],
    t = 36 + n * 2,
    free = run.cap - step.row.purchased;
  const sorted = uk.codes
    .map((x, i) => i)
    .sort((a, b) => step.suggested[b] - step.suggested[a] || a - b);
  if (s.sku === -1) s.sku = sorted[0];
  const z = s.sku,
    q = step.orders[z],
    recent = uk.sales[z].slice(t - 12, t),
    last = run.steps[n - 1]?.row;
  const html = `<div class="apart deskintro">${intro("UK wholesale · " + uk.dates[t] + " / Review " + (n + 1) + " of 8", "What should we buy?", "Edit a proposed order before the next two weeks of sales are revealed.")}<div class="actions">${b("Run remaining reviews", "finish")}${b("Place order", "commit", "", "primary")}</div></div>
 <nav class="desk-path" aria-label="Order review">
  <button data-panel=".filters">Policy</button><button data-panel=".listing">Find SKU</button><button data-panel="#item">Edit draft</button>
 </nav>
 <div class="rack"><div class="rackhead"><div><small>Purchase allowance</small><h2>${f(free)} units free</h2></div><strong>${f(run.cap)} unit limit</strong></div>
 <div class="meter">${Array.from({ length: 48 }, (_, i) => '<i class="' + (i < Math.round(48 * (1 - free / run.cap)) ? "full" : "") + '"></i>').join("")}</div>
 <div class="stock">${[
   ["Opening stock", step.row.opening],
   ["Due today", s.lead || s.delay ? step.row.received : 0],
   [
     "On order before review",
     last?.pipeline ?? step.row.pipeline - step.row.purchased + step.row.received,
   ],
   ["Purchase draft", step.row.purchased],
 ]
   .map(([a, v]) => "<div><small>" + a + "</small><b>" + f(v) + "</b></div>")
   .join("")}</div></div>
 ${last ? '<section class="note">Last review · ' + f(last.filled) + " units filled, " + f(last.lost) + " lost, " + f(last.ending) + " carried forward. " + b("Inspect costs", "_tab", "book", "quiet") + "</section>" : ""}
 <section class="workspace"><div class="panel stack filters" role="region" aria-label="Buying policy"><h2>Buying policy</h2>${sel("Allocation rule", "rule", s.rule, opt)}
 ${seg("Delivery lead · weeks", "lead", s.lead, choices.lead)}${seg(
   "Purchase allowance",
   "allowance",
   s.allowance,
   choices.allowance.map((x) => [x, x + "%"]),
 )}${seg("Shortage / holding cost", "penalty", s.penalty, [
   [4, "4 to 1"],
   [19, "19 to 1"],
 ])}
 <h3>Stress test</h3>${sel("Sales multiplier", "shock", s.shock, [
   [100, "Recorded sales"],
   [125, "Demand +25%"],
   [150, "Demand +50%"],
 ])}
 ${sel("New shipment delay", "delay", s.delay, [
   [0, "On schedule"],
   [2, "Add two weeks"],
   [4, "Add four weeks"],
 ])}
 ${sel("Allowance reduction", "cut", s.cut, [
   [0, "None"],
   [25, "25% cut"],
   [50, "50% cut"],
 ])}<small>Changes restart the eight reviews. Save the current run to compare it later.</small></div>
 <div class="panel listing" role="region" aria-label="Order book"><div class="apart"><h2>Order book</h2><small>1,084 items</small></div>
 <form id="lookup" class="row"><input id="find" aria-label="Find a stock code" maxlength="18" placeholder="Find SKU" autocomplete="off"><button>Find</button></form>
 ${table(
   ["SKU", "Position", "Plan", "Draft"],
   sorted.slice(s.page * 8, s.page * 8 + 8).map((i) => {
     const r = [b(uk.codes[i], "sku", i), f(step.pos[i]), f(step.suggested[i]), f(step.orders[i])];
     r.on = i === z;
     return r;
   }),
 )}
 <div class="apart">${b("Previous", "page", s.page - 1, "", s.page ? "" : "disabled")}<small>${s.page + 1} / 136</small>${b("Next", "page", s.page + 1, "", s.page === 135 ? "disabled" : "")}</div>
 <small>Position includes stock in transit. Items are sorted by recommended units.</small></div>
 <div class="panel item" id="item" role="region" aria-label="Stock code ${uk.codes[z]}"><span class="eyebrow">Stock code · ${uk.codes[z]}</span><h2>${f(q)} units drafted</h2><figure>${svg(310, 128, recent.map((x, i) => '<rect x="' + (i * 25 + 3) + '" y="' + (103 - (x * 97) / Math.max(...recent, 1)) + '" width="19" height="' + ((x * 97) / Math.max(...recent, 1) + 1) + '" fill="' + (i > 7 ? "#077764" : "#a4bfc3") + '"><title>' + uk.dates[t - 12 + i] + " · " + x + "</title></rect>").join("") + '<text x="0" y="125">12 weeks ago</text><text x="306" y="125" text-anchor="end">Last week</text>', "Sales in the preceding 12 weeks")}<figcaption>${f(sum(recent.slice(-4)))} recorded sales in four weeks</figcaption></figure>
 ${stats([
   ["On hand", f(step.opening[z])],
   ["Position", f(step.pos[z])],
 ])}
 <p class="sku-note">Suggested <b>${f(step.suggested[z])}</b> · Draft <b>${f(q)}</b> · Free <b>${f(free)}</b></p>
 <form id="edit" class="stack"><label>Order units<input id="qty" type="number" min="0" step="1" max="${q + free}" value="${q}" required></label><button class="primary">Apply quantity</button></form><p class="small">At most ${f(q + free)} units. Reduce one quantity to free capacity for another.</p><button type="button" class="back-list" data-panel=".listing">Back to order book</button>
 ${
   Object.keys(s.edits).length
     ? "<h3>Manual edits</h3>" +
       Object.keys(s.edits)
         .map((i) => b(uk.codes[i] + " · " + s.edits[i], "sku", i))
         .join(" ") +
       b("Restore all", "undo", "", "quiet")
     : ""
 }
 </div></section><section class="small">Historical UK sales proxy demand. Stress demand is rounded to whole units for each SKU. Extra delays apply to new purchases. The policy keeps using the original historical sales features. All costs are simulated.</section>`;
  return {
    html,
    label: rules[s.rule] + " · " + uk.dates[t],
    metrics: {
      Review: n + 1,
      Allowance: run.cap,
      Draft: step.row.purchased,
      Free: free,
      "Cost to date": sum(run.steps.slice(0, n).map((x) => x.row.cost)),
    },
    report: {
      reviews: run.steps.slice(0, n).map((x) => x.row),
      draft: uk.codes.map((id, i) => [id, step.pos[i], step.suggested[i], step.orders[i]]),
      columns: ["SKU", "position", "suggestion", "draft"],
    },
  };
}
// Validate the complete public scenario before restoring a link.
function canRestore(s, int, object) {
  if (!Object.entries(choices).every(([k, options]) => options.includes(s[k]))) return false;
  if (
    !Object.hasOwn(rules, s.rule) ||
    !states.includes(s.state) ||
    !int(s.sku, -1, 1083) ||
    !int(s.page, 0, 135) ||
    typeof s.unseal !== "boolean"
  )
    return false;
  const orders = (x) =>
    object(x) &&
    Object.entries(x).every(
      ([sku, n]) => String(+sku) === sku && int(+sku, 0, 1083) && int(n, 0, 18378),
    );
  if (!orders(s.edits) || !Array.isArray(s.past) || s.past.length > 8 || !s.past.every(orders))
    return false;
  orderPlan(s);
  return true;
}
start({
  canRestore,
  defaults: initial,
  tabs,
  brand: "Replenishment Lab",
  icon: svg(
    34,
    34,
    '<rect width="34" height="34" rx="6" fill="#a7f6cf"/><path d="M6 9h22M6 17h22M6 25h22M14 9v8m7 0v8" stroke="#143438" stroke-width="3"/>',
    "Stock ledger",
  ),
  act(s, a, v) {
    if (a === "undo") {
      s.edits = {};
      return;
    }
    return act(s, a, v);
  },
  render: (s) => (s.tab === "buy" ? buy(s) : s.tab === "deliver" ? delivery(s) : ledger(s)),
  ready(s, dispatch) {
    const visit = (target) => {
      const el = $(target);
      if (!el) return;
      el.tabIndex = -1;
      el.focus({ preventScroll: true });
      el.scrollIntoView({ block: "start" });
    };
    for (const btn of all("button[data-panel]")) btn.onclick = () => visit(btn.dataset.panel);
    if (visitItem && matchMedia("(max-width:1060px)").matches && $("#item")) {
      const here = $("#item");
      requestAnimationFrame(() => {
        if (here.isConnected) visit("#item");
      });
    }
    visitItem = false;

    for (let [id, key] of [
      ["lookup", "lookup"],
      ["edit", "adjust"],
    ])
      if ($("#" + id))
        $("#" + id).onsubmit = (ev) => {
          ev.preventDefault();
          dispatch(key);
        };
  },
  method:
    "Deterministic two-week purchase reviews with lost sales and inventory carryover. Olist is evaluated separately with frozen route quantiles.",
  sources:
    '<p>Daqing Chen · <a href="https://doi.org/10.24432/C5BW33">Online Retail</a>, CC BY 4.0. The first 24 weeks fix the cohort. Six warm-up reviews seed opening stock. Recorded sales cover 52 weeks. Olist version 2 data and derived tables are adapted under <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/">CC BY-NC-SA 4.0</a> from the <a href="https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce">Brazilian E-Commerce dataset</a>. The route model was fitted before April 2018. Missing receipts contribute to the bounds according to whether each promise got shorter or longer.</p><div class="linkrow"><a href="weeks.json" download>Sales series</a><a href="uk-lead-periods.csv" download>576 reference reviews</a><a href="routes.json" download>Route inputs</a><a href="br-quote-budget.csv" download>Quote checks</a><a href="br-decision-audit.csv" download>Regional decomposition</a></div>',
});
