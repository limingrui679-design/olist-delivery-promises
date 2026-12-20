// Exercise every supported selection and follow a non-default case into the evidence.
const assert = require("node:assert/strict");
const { chromium } = require("playwright");
const fs = require("node:fs");
const http = require("node:http");
const path = require("node:path");
const release = require("../release.json");
const root = path.resolve(__dirname, "../public");
const live = process.argv.includes("--live");
const mime = {
  js: "text/javascript",
  html: "text/html",
  css: "text/css",
  json: "application/json",
  wasm: "application/wasm",
  png: "image/png",
  svg: "image/svg+xml",
  csv: "text/csv",
};
const server = http.createServer((req, res) => {
  const file = new URL(req.url, "http://localhost").pathname.slice(1) || "index.html";
  if (!Object.hasOwn(release.assets, file) || !/^[\w.-]+$/.test(file)) {
    res.writeHead(404);
    return res.end();
  }
  res.setHeader("Content-Type", mime[file.split(".").pop()] || "application/octet-stream");
  res.end(fs.readFileSync(path.join(root, file)));
});

async function exercise() {
  const { measurements: d } = await import("./promises-data.js");
  const panel = document.getElementById("decision");
  const get = (key) => panel.querySelector('[name="' + key + '"]');
  let n = 0,
    empty = 0;
  function check(inputs, expected, rows, needle) {
    const last = Object.keys(inputs).at(-1);
    for (const [key, value] of Object.entries(inputs)) get(key).value = String(value);
    get(last).dispatchEvent(new Event("change", { bubbles: true }));
    const visible = [...panel.querySelectorAll(".decision-row b")].map((x) => x.textContent);
    const link = panel.querySelector("a[download]");
    const csv = link
      ? decodeURIComponent(link.getAttribute("href").split(",")[1]).trim().split("\r\n")
      : [];
    const text = panel.querySelector(".decision-result").textContent;
    if (!rows) empty++;
    const dest = new URL(panel.querySelector("a[target]").href);
    const ok = Object.entries(inputs).every(([k, v]) => dest.searchParams.get(k) === String(v));
    if (
      !ok ||
      JSON.stringify(visible) !== JSON.stringify(expected) ||
      !text.includes(needle) ||
      csv.length !== (rows ? rows + 1 : 0)
    )
      throw Error(
        JSON.stringify({ inputs, visible, expected, text, needle, lines: csv.length, rows }),
      );
    n++;
    return csv.slice(1).map((r) => r.split(","));
  }
  const sign = (v, decimal) => (v < 0 ? "−" : v > 0 ? "+" : "") + Math.abs(v).toFixed(decimal);
  for (let budget = 0; budget <= 6; budget++)
    for (let period = 0; period < 2; period++)
      for (const weight of ["orders", "states"])
        for (let reference = 0; reference < d.rules.length; reference++) {
          const all = d.panel[1 + period];
          const source = all[d.plan[1][budget]];
          const n = source.reduce((a, x) => a + x[0], 0);
          function metric(rows, guarded = false) {
            const increments = rows.map((r) => (guarded ? r[4] : r[1] - r[2] - r[4]));
            const val =
              weight === "orders"
                ? (100 * increments.reduce((a, x) => a + x)) / n
                : (100 * increments.map((s, i) => s / rows[i][0]).reduce((a, x) => a + x)) / 27;
            return sign(val, 2);
          }
          const msg =
            source.reduce((a, x) => a + x[5] - x[6], 0) * 2 > budget * n ? "exceeds" : "stays within";
          const csv = check(
            { budget, period, weight, reference },
            [metric(all[reference]), metric(source), metric(d.guard[budget][period], true)],
            27,
            msg,
          );
          if (
            csv.some(
              (r) => r.length !== 18 || Number(r[14]) > Number(r[15]) || Number(r[16]) > Number(r[17]),
            ) ||
            csv.reduce((s, r) => s + Number(r[4]), 0) !== n
          )
            throw Error("Export range");
        }
  return { n, empty };
}
async function audit(b, origin, width) {
  const p = await b.newPage({ viewport: { width, height: 900 }, reducedMotion: "reduce" });
  p.setDefaultNavigationTimeout(60000);
  // The retail entry module waits for stock and route data after the DOM is parsed.
  // Hold one response in the local run so the real startup sequence is exercised.
  if (!live && width === 1280) {
    await p.route(
      "**/weeks.json",
      async (route) => {
        await new Promise((resolve) => setTimeout(resolve, 250));
        await route.continue();
      },
      { times: 1 },
    );
  }
  const errors = [];
  p.on("pageerror", (e) => errors.push(String(e)));
  const tab = "deliver";
  await p.goto(origin + "#" + tab, { waitUntil: "domcontentloaded" });
  const summary = p.locator("#decision .decision-card > summary");
  await summary.waitFor({ state: "visible", timeout: 45000 });
  // Stress the transition between the stacked and inline disclosure.
  // Wider glyphs on Linux can overflow a flex item before the body scrolls.
  if (width === 1280) {
    const stress = await p.addStyleTag({
      content: "#decision summary span {letter-spacing:1px;font-weight:750;}",
    });
    for (const w of [320, 390, 590, 620, 621, 640, 710, 750, 768, 830, 900, 920, 1024, 1280]) {
      await p.setViewportSize({ width: w, height: 900 });
      const ok = await p.evaluate(() => {
        const action = document.querySelector("#decision .decision-open");
        return (
          action.clientWidth > 0 &&
          action.scrollWidth <= action.clientWidth + 1 &&
          document.documentElement.scrollWidth <= innerWidth
        );
      });
      assert(ok, "Disclosure exceeds the available width at " + w);
    }
    await stress.evaluate((s) => s.remove());
  }
  await summary.press("Enter");
  const forms = p.locator("#decision form");
  await forms.waitFor();
  const score = await p.evaluate(exercise);
  assert.equal(score.n, 1008);
  const state = p.locator("#decision .decision-links a[target]").first();
  const mode = await state.getAttribute("href");
  const screen = await p.locator("#decision .decision-result strong").textContent();
  await p.goto(mode);
  await p.reload();
  await forms.waitFor();
  assert.equal(await p.locator("dialog[open]").count(), 0);
  assert.equal(await p.locator("#decision .decision-result strong").textContent(), screen);
  assert.equal(await state.getAttribute("href"), mode);
  assert.equal(await p.locator('#decision [rel="license"]').count(), 1);
  await p.locator('nav [data-v="buy"]').click();
  await p.locator('#decision [name="cap"]').waitFor({ state: "attached" });
  assert.equal(await p.locator("#decision .decision-card").evaluate((x) => x.open), false);
  await p.locator('nav [data-v="deliver"]').click();
  await forms.waitFor();
  assert.equal(await state.getAttribute("href"), mode);
  const source = await p.locator("#decision a[target]").last().getAttribute("href");
  assert.match(source, /^https:\/\/github\.com\/limingrui679-design\/[\w-]+\/tree\/[0-9a-f]{40}\//);
  await p.locator("#decision .decision-table summary").press("Enter");
  await p.locator("#decision tbody tr").first().waitFor();
  const rows = await p
    .locator("#decision table tr")
    .evaluateAll((all) => all.map((r) => [...r.cells].map((c) => c.textContent).join(",")));
  const link = p.locator("#decision [download]");
  const [dl] = await Promise.all([p.waitForEvent("download"), link.click()]);
  const lines = fs
    .readFileSync(await dl.path(), "utf8")
    .trim()
    .split("\r\n");
  assert.equal(lines[0].replaceAll("_", " "), rows[0]);
  assert.deepEqual(lines.slice(1), rows.slice(1));
  assert.equal(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
  const bad = new URL(mode);
  for (const k of [...bad.searchParams.keys()]) if (k !== "view") bad.searchParams.set(k, "__proto__");
  await p.goto(bad.href);
  await forms.waitFor();
  assert.equal((await state.getAttribute("href")).includes("__proto__"), false);
  const legacy = JSON.parse(fs.readFileSync(path.join(root, "evidence.json"), "utf8")).views[0].id;
  await p.goto(origin + "?study=" + encodeURIComponent(legacy));
  await p.locator('dialog[open] [data-set="close"]').waitFor();
  assert.equal(await p.locator(".decision-card").evaluate((el) => el.open), false);
  await p.keyboard.press("Escape");
  await p.locator("dialog[open]").waitFor({ state: "hidden" });
  assert.deepEqual(errors, []);
  await p.close();
  console.log(
    release.key,
    width,
    JSON.stringify(score),
    "settings checked with share, table and export",
  );
}
(async () => {
  let b;
  try {
    if (!live) await new Promise((done) => server.listen(0, "127.0.0.1", done));
    const origin = live ? release.live + "/" : "http://127.0.0.1:" + server.address().port + "/";
    b = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || "chrome" });
    for (const width of [320, 1280]) await audit(b, origin, width);
  } finally {
    await b?.close();
    if (server.listening) server.close();
  }
})().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
