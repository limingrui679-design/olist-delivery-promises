import { delivery } from "./promises.js";
import { measurements } from "./decision-data.js";

const signed = (n, d = 0) => (n > 0 ? "+" : n < 0 ? "−" : "") + Math.abs(n).toFixed(d);
const month = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ");
const day = (x) => month[Number(x.slice(5, 7)) - 1] + " " + Number(x.slice(8));
function node(tag, attr = {}, value = "") {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attr)) e.setAttribute(k, v);
  e.textContent = value;
  return e;
}
const source =
  "https://github.com/limingrui679-design/retail-replenishment-lab/tree/ff6e09ba37bd3746878cb120c1be7cc7fffe9a2d/tools/store_quotas";
const number = (n) => n.toLocaleString("en-US");
const { dates, caps, values, picks } = measurements;
const stock = {
  name: "orders",
  tab: "buy",
  tabs: ["buy", "book"],
  title: "Should a store change one item or rewrite its whole order?",
  cta: "Test edit limits",
  icon: '<path d="M1 20H45M5 20V13H13V20M19 20V4H27V20M33 20V9H41V20"/>',
  fields: [
    [
      "mode",
      "Purchase rule",
      [
        ["capped", "Purchase ceiling"],
        ["fixed", "Fixed quantity"],
      ],
      "capped",
    ],
    [
      "cap",
      "Edits per store per review",
      [
        ...caps.map((v, i) => [
          i,
          v === "all"
            ? "Full change"
            : v === "0"
              ? "No changes"
              : v + (v === "1" ? " unit" : " units"),
        ]),
        [9, "Past gains"],
        [10, "Past lower bounds"],
      ],
      1,
    ],
    ["end", "Orders through", dates.map((d, i) => [i, day(d) + ", " + d.slice(0, 4)]), 10],
  ],
  inspect({ mode, cap, end }) {
    const n = +end + 1;
    const panel = values[mode].slice(0, n);
    const choices = panel.map((_, i) => (+cap < 9 ? +cap : picks[mode][i][+cap - 9]));
    const selected = panel.map((r, i) => r[choices[i]]);
    const total = (j, rows = selected) => rows.reduce((s, r) => s + r[j], 0);
    const gain = total(1);
    const lower = total(2),
      upper = total(3);
    const one = total(
        1,
        panel.map((r) => r[1]),
      ),
      full = total(
        1,
        panel.map((r) => r[8]),
      );
    const moves = total(0);
    const dynamic = +cap >= 9;
    const deleted = selected.map((r) => gain - r[1]);
    const sensitivity =
      n > 1
        ? " Drop any one review from scoring and the gain ranges from " +
          signed(Math.min(...deleted)) +
          " to " +
          signed(Math.max(...deleted)) +
          "."
        : " One review scored.";
    const timing = dynamic
      ? " The rule skips the latest review and starts with two unchanged orders."
      : "";
    return {
      symmetric: true,
      series: selected.map((row) => row[1]),
      explain:
        "Selected order · change by review, starting Nov 16, 2025. Below zero means fewer units covered.",
      legend: "Extra sales units covered vs. no edits",
      bars: [
        ["One edit", one],
        ["Selected", gain],
        ["Full change", full],
      ].map(([k, x]) => [k, x, signed(x)]),
      caption:
        "40 stores · " +
        n +
        " of 11 reviews. Each edit shifts one purchase unit between items. The replay scores recorded sales above opening stock and resets stock each review." +
        timing,
      headline:
        number(moves) +
        " " +
        (moves === 1 ? "edit" : "edits") +
        " · " +
        (gain
          ? number(Math.abs(gain)) +
            (gain > 0 ? " more" : " fewer") +
            " covered " +
            (Math.abs(gain) === 1 ? "unit" : "units")
          : "unchanged coverage"),
      note:
        "Tied edits allow " +
        (upper === lower
          ? "a single result of " + signed(gain)
          : "a range from " + signed(lower) + " to " + signed(upper)) +
        " with orders and caps held fixed." +
        sensitivity,
      csv: [
        ["review", "mode", "cap", "edits", "covered_gain", "lower", "upper", "one_gain", "full_gain"],
        ...panel.map((row, i) => [
          dates[i],
          mode,
          caps[choices[i]],
          ...selected[i],
          row[1][1],
          row[8][1],
        ]),
      ],
    };
  },
};

function populate(box, card, study) {
  const q = new URLSearchParams(location.search);
  const linked = q.get("view") === study.name;
  const form = node("form", { "aria-label": study.title });
  form.addEventListener("submit", (e) => e.preventDefault());
  const plot = node("div", { class: "decision-plot" });
  const result = node("div", { class: "decision-result" });
  const text = node("div", { role: "status", "aria-atomic": "true" });
  const headline = node("strong");
  const note = node("p");
  const links = node("div", { class: "decision-links" });
  const more = node("details", { class: "decision-table" });
  const label = node("summary", {}, "View rows");
  const inner = node("div", {
    class: "decision-scroller",
    role: "region",
    tabindex: "0",
    "aria-label": "Table of results",
  });
  more.append(label, inner);
  const download = node("a", {}, "Export CSV");
  const link = node(
    "a",
    { target: "_blank", rel: "noopener", "aria-label": "Share view in a new tab" },
    "Share view ↗",
  );
  const files = node(
    "a",
    {
      href: study.source || source,
      target: "_blank",
      rel: "noopener",
      "aria-label": "Study files on GitHub in a new tab",
    },
    "Study files ↗",
  );
  links.append(download, link, files);
  text.append(headline, note);
  result.append(text, links);
  if (study.attribution) {
    const credit = node("small");
    credit.append(
      "Olist · adapted data under ",
      node(
        "a",
        { href: "https://creativecommons.org/licenses/by-nc-sa/4.0/", rel: "license" },
        "CC BY-NC-SA 4.0",
      ),
      ".",
    );
    result.append(credit);
  }
  const fields = {};
  const values = () => Object.fromEntries(new FormData(form));
  for (const [key, label, choices, initial] of study.fields) {
    const wrap = node("label", {}, label);
    const select = node("select", { name: key });
    const options = typeof choices === "function" ? choices(values()) : choices;
    for (const [v, title] of options) select.add(new Option(title, String(v)));
    const value = linked ? q.get(key) : null;
    select.value =
      value != null && [...select.options].some((o) => o.value === value) ? value : String(initial);
    fields[key] = select;
    wrap.append(select);
    form.append(wrap);
  }
  function draw(event) {
    if (study.update) study.update(fields, event?.target?.name);
    const selection = values();
    const v = study.inspect(selection);
    const chart = node("div", { class: "decision-bars" });
    const scale = Math.max(...v.bars.map((row) => Math.abs(row[1]))) || 1;
    for (const [name, x, label] of v.bars) {
      const row = node("div", { class: "decision-row" });
      const track = node("span", {
        "aria-hidden": "true",
        class: "decision-track" + (v.symmetric ? " split" : ""),
      });
      const bar = node("i", { class: x < 0 ? "loss" : "" });
      bar.style.width = (Math.abs(x) / scale) * (v.symmetric ? 50 : 100) + "%";
      track.append(bar);
      row.append(node("span", {}, name), track, node("b", {}, label));
      chart.append(row);
    }
    plot.replaceChildren(node("strong", {}, v.legend), chart, node("small", {}, v.caption));
    if (v.series?.length) {
      const trace = node("div", { class: "decision-trace", "aria-hidden": "true" });
      const largest = Math.max(...v.series.map((x) => Math.abs(x))) || 1;
      for (const [i, value] of v.series.entries()) {
        const bar = node("i", {
          class: (value < 0 ? "loss " : value === 0 ? "tie " : "") + (i === v.active ? "active" : ""),
        });
        bar.style.height = Math.max(1, (Math.abs(value) * 25) / largest) + "px";
        trace.append(bar);
      }
      plot.append(trace, node("small", {}, v.explain));
    }
    more.hidden = !v.csv?.length;
    inner.replaceChildren();
    function fill() {
      if (!more.open || !v.csv?.length || inner.childElementCount) return;
      const table = node("table");
      const header = table.createTHead().insertRow();
      for (const text of v.csv[0])
        header.append(node("th", { scope: "col" }, text.replaceAll("_", " ")));
      const body = table.createTBody();
      for (const row of v.csv.slice(1)) {
        const tr = body.insertRow();
        for (const value of row) tr.insertCell().textContent = String(value);
      }
      inner.append(table);
    }
    more.ontoggle = fill;
    fill();
    headline.textContent = v.headline;
    note.textContent = v.note;
    const dest = new URL(location.pathname, location.origin);
    dest.search = new URLSearchParams({ view: study.name, ...selection });
    dest.hash = study.tab;
    link.href = dest.href;
    // All CSV fields come from the checked ledger or a closed list of choices.
    download.hidden = !v.csv?.length;
    if (v.csv?.length) {
      download.download = [study.name, ...Object.values(selection)].join("-") + ".csv";
      download.href =
        "data:text/csv;charset=utf-8," +
        encodeURIComponent(v.csv.map((r) => r.join(",")).join("\r\n") + "\r\n");
    } else {
      download.removeAttribute("href");
      download.removeAttribute("download");
    }
  }
  form.addEventListener("change", draw);
  box.append(form, plot, result, more);
  draw();
  if (linked) card.open = true;
}
const savedCards = new Map();
export function showDecision(tab) {
  const study = tab === delivery.tab ? delivery : stock;
  const host = document.getElementById("decision");
  const related = document.getElementById("follow-up");
  if (!host || !related) return;
  // Preserve the chosen settings while exploring other tabs.
  const active = study.tabs.includes(tab);
  const position = active ? document.getElementById("work") : host;
  if (related.previousElementSibling !== position) position.after(related);
  host.hidden = !active;
  if (!active) return;
  const stored = savedCards.get(study.name);
  if (stored) {
    if (host.firstElementChild !== stored) host.replaceChildren(stored);
    return;
  }
  const card = node("details", { class: "decision-card" });
  const summary = node("summary");
  const glyph = node("span", { class: "decision-glyph", "aria-hidden": "true" });
  glyph.innerHTML =
    '<svg viewBox="0 0 46 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round">' +
    study.icon +
    "</svg>";
  summary.append(
    glyph,
    node("span", { class: "decision-question" }, study.title),
    node("span", { class: "decision-open" }, study.cta),
    node("span", { class: "decision-close" }, "Close"),
  );
  const box = node("div", { class: "decision-body" });
  card.append(summary, box);
  host.replaceChildren(card);
  savedCards.set(study.name, card);
  populate(box, card, study);
}
