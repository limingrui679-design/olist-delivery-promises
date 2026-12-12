const sum = (a) => a.reduce((x, y) => x + y, 0),
  add = (a, b) => a.map((v, i) => v + b[i]),
  plus = (a) => a.map((x) => Math.max(x, 0));
export const rules = {
  recent: "Recent sales",
  two_week: "Two-week quantile",
  protected: "Lead-adjusted",
  marginal: "Marginal allocation",
};
export function inventory(d) {
  const { sales, codes, dates } = d,
    empty = sales.map(() => 0),
    base = Math.floor(sum(sales.map((s) => sum(s.slice(0, 24)))) / 12),
    hist = new Map(),
    first = new Map(),
    memo = new Map();
  function move(S, t, cap, p, rule, trend, late, edits = {}) {
    let hand = S.hand.slice(),
      pipe = S.pipe.slice(),
      receipts = pipe.shift() || empty;
    const lag = S.lag,
      width = rule === "two_week" ? 2 : lag + 2,
      open = sum(hand),
      pos = pipe.reduce(add, add(hand, receipts));
    const pattern = t + "-" + width;
    if (!hist.has(pattern))
      hist.set(
        pattern,
        sales.map((row) =>
          Array.from({ length: t - width + 1 }, (_, j) => sum(row.slice(j, j + width))).sort(
            (a, b) => a - b,
          ),
        ),
      );
    const h = hist.get(pattern),
      rank = Math.floor(((t - width + 2) * p) / (p + 1)) - 1;
    const needs = plus(
      sales.map(
        (s, i) =>
          (rule === "recent" ? Math.floor((sum(s.slice(t - 4, t)) * width + 2) / 4) : h[i][rank]) -
          pos[i],
      ),
    );
    const total = sum(needs),
      budget = Math.min(total, cap);
    let orders = needs.slice();
    if (total > budget) {
      if (rule === "marginal") {
        const units = [];
        for (let i = 0; i < h.length; i++) {
          let x = pos[i],
            end = x + needs[i];
          for (let j = 0; j < h[i].length && x < end; j++)
            if (h[i][j] > x) {
              let upper = Math.min(end, h[i][j]);
              units.push([j, i, upper - x]);
              x = upper;
            }
        }
        units.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
        let left = budget;
        orders = empty.slice();
        for (const [, i, q] of units) {
          let n = Math.min(left, q);
          orders[i] += n;
          left -= n;
          if (!left) break;
        }
      } else {
        orders = needs.map((n) => Math.floor((n * budget) / total));
        const seq = needs
          .map((n, i) => [(n * budget) % total, i])
          .sort((a, b) => b[0] - a[0] || a[1] - b[1]);
        for (let j = 0, k = budget - sum(orders); j < k; j++) orders[seq[j][1]]++;
      }
    }
    const suggested = orders.slice();
    for (let [i, q] of Object.entries(edits)) {
      if (!Number.isInteger(q) || q < 0 || !Number.isInteger(+i) || +i < 0 || +i >= sales.length)
        throw Error("Check the order quantity.");
      orders[i] = q;
    }
    if (sum(orders) > cap) throw Error("Release more units before increasing this order.");
    const delay = (lag + late) / 2;
    if (delay === 0) receipts = add(receipts, orders);
    else {
      while (pipe.length < delay) pipe.push(empty);
      pipe[delay - 1] = add(pipe[delay - 1], orders);
    }
    const demand = sales.map((row) => Math.round((sum(row.slice(t, t + 2)) * trend) / 100)),
      avail = add(hand, receipts),
      filled = avail.map((u, i) => Math.min(u, demand[i])),
      end = avail.map((x, i) => x - filled[i]),
      costs = end.map((x, i) => x + p * (demand[i] - filled[i]));
    return {
      next: { hand: end, pipe, lag },
      opening: hand,
      pos,
      receipts,
      orders,
      suggested,
      demand,
      filled,
      costs,
      row: {
        date: dates[t],
        opening: open,
        purchased: sum(orders),
        received: sum(receipts),
        demand: sum(demand),
        filled: sum(filled),
        lost: sum(demand) - sum(filled),
        ending: sum(end),
        pipeline: sum(pipe.map(sum)),
        cost: sum(costs),
      },
    };
  }
  return function sim(
    { lead = 2, allowance = 100, penalty = 4, shock = 100, delay = 0, cut = 0 },
    rule,
    actions = [],
    count = 8,
  ) {
    const cap0 = Math.floor((base * allowance) / 100),
      key = [lead, cap0].join("-"),
      cap = Math.floor((cap0 * (100 - cut)) / 100);
    if (!first.has(key)) {
      let state = { hand: empty, pipe: [], lag: lead };
      for (let i = 24; i < 36; i += 2) state = move(state, i, cap0, 4, "recent", 100, 0).next;
      first.set(key, state);
    }
    const code = [key, cap, penalty, rule, shock, delay].join(":");
    if (!actions.length && count === 8 && memo.has(code)) return memo.get(code);
    let state = first.get(key);
    const steps = [];
    for (let j = 0; j < count; j++) {
      let m = move(state, 36 + j * 2, cap, penalty, rule, shock, delay, actions[j] || {});
      steps.push(m);
      state = m.next;
    }
    const agg = (k) => sum(steps.map((s) => s.row[k]));
    const result = {
      steps,
      cost: agg("cost"),
      filled: agg("filled"),
      demand: agg("demand"),
      lost: agg("lost"),
      purchased: agg("purchased"),
      cap,
    };
    if (!actions.length && count === 8) {
      if (memo.size > 20) memo.clear();
      memo.set(code, result);
    }
    return result;
  };
}
export function quote(rows, q, cap, state = "All") {
  let n = 0,
    known = 0,
    gains = 0,
    losses = 0,
    earlier = 0,
    later = 0,
    original = 0,
    days = 0,
    change = 0;
  for (const [dst, old, t, a, b] of rows) {
    if (state !== "All" && state !== dst) continue;
    n++;
    const promised = Math.min(q === 95 ? a : b, old + cap);
    days += promised;
    change += promised - old;
    if (t == null) {
      earlier += promised < old;
      later += promised > old;
      continue;
    }
    known++;
    original += t <= old;
    gains += t > old && t <= promised;
    losses += t <= old && t > promised;
  }
  return {
    n,
    known,
    gains,
    losses,
    ratio: (original + gains - losses) / known,
    old: original / known,
    pp: (100 * (gains - losses)) / known,
    low: (100 * (gains - losses - earlier)) / n,
    high: (100 * (gains - losses + later)) / n,
    days: days / n,
    delta: change / n,
  };
}
