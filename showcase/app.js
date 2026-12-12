const el = (id) => document.getElementById(id);
const fmt = new Intl.NumberFormat("en-GB");
const signed = (n) => (n > 0 ? "+" : "") + Number(n).toFixed(2);
let selected = "3",
  records = [];
function draw() {
  const group = records.filter(
    (r) => r.period === el("period").value && r.quantile === el("q").value,
  );
  const active = group.find((r) => r.allowance === selected);
  const lower = Math.min(0, ...group.map((r) => +r.low_pp)),
    upper = Math.max(0, ...group.map((r) => +r.high_pp));
  const x = (v) => (100 * (v - lower)) / (upper - lower);
  const list = el("ranges");
  list.replaceChildren();
  for (const r of group) {
    const row = document.createElement("button");
    row.type = "button";
    row.className = "row" + (r === active ? " on" : "");
    row.setAttribute("aria-pressed", String(r === active));
    row.dataset.cap = r.allowance;
    const name = document.createElement("span");
    name.textContent =
      r.allowance === "open"
        ? "Uncapped"
        : r.allowance + " " + (r.allowance === "1" ? "day" : "days");
    const interval = document.createElement("span");
    interval.className = "interval";
    interval.style.setProperty("--zero", x(0) + "%");
    const band = document.createElement("span");
    band.className = "band";
    band.style.left = x(+r.low_pp) + "%";
    band.style.width = x(+r.high_pp) - x(+r.low_pp) + "%";
    interval.append(band);
    const value = document.createElement("span");
    value.className = "bounds";
    value.textContent = signed(r.low_pp) + " to " + signed(r.high_pp);
    row.append(name, interval, value);
    row.onclick = () => {
      selected = r.allowance;
      draw();
      list.querySelector('[data-cap="' + selected + '"]').focus();
    };
    list.append(row);
  }
  el("quote").textContent = (+active.average_quote).toFixed(2);
  el("change").textContent =
    signed(+active.change_days) + " days on average vs. recorded quotes";
  el("orders").textContent = fmt.format(active.orders);
  el("limited").textContent = fmt.format(active.held_to_cap);
  el("rate").textContent = (+active.observed_on_time).toFixed(2) + "%";
  el("detail").textContent =
    "Among " +
    fmt.format(active.verified) +
    " verified receipts, " +
    fmt.format(active.known_gains) +
    " changed from late to on time and " +
    fmt.format(active.known_losses) +
    " changed from on time to late. The historical on-time rate was " +
    (+active.historical_on_time).toFixed(2) +
    "%.";
}
fetch("quote-budget.csv")
  .then((r) => {
    if (!r.ok) throw Error();
    return r.text();
  })
  .then((t) => {
    const [h, ...lines] = t.trim().split(/\r?\n/),
      keys = h.split(",");
    records = lines.map((line) =>
      Object.fromEntries(line.split(",").map((v, i) => [keys[i], v])),
    );
    el("period").onchange = draw;
    el("q").onchange = draw;
    draw();
  })
  .catch(
    () =>
      (el("status").textContent =
        "Could not load the quote data. Reload the page to retry."),
  );
