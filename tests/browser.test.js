const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require(process.env.PLAYWRIGHT_CORE || "playwright-core");

const backup = path.resolve(__dirname, "../DEMO_YEDEK");
const lines = [];
const scenarios = [
  {level: 0, count: 2, size: 256, layout: [["A","C","E"],["B","D","F"]], result: /Veri okunamaz/},
  {level: 1, count: 2, size: 128, layout: [["A","B","C"],["A","B","C"]], result: /Disk 2/},
  {level: 5, count: 3, size: 256, layout: [["A","C","P3"],["B","P2","E"],["P1","D","F"]], result: /6 XOR 3 = 5/},
];

async function verify(browser, label, url, offline) {
  const context = await browser.newContext({offline, viewport:{width:1050,height:920}});
  const page = await context.newPage();
  const errors = [];
  const external = [];
  page.on("pageerror", error => errors.push(error.message));
  await context.route(/^https?:/, route => {
    if (!offline && new URL(route.request().url()).origin === new URL(url).origin) return route.continue();
    external.push(route.request().url());
    return route.abort();
  });

  try {
    const response = await page.goto(url);
    if (!offline) assert.equal(response.status(), 200);
    for (const {level, count, size, layout, result} of scenarios) {
      const button = page.locator(`[data-level="${level}"]`);
      await button.click();
      assert.equal(await button.getAttribute("aria-pressed"), "true");
      assert.match(await page.locator("#capacity").textContent(), new RegExp(`${size} MiB teorik`));
      assert.equal(await page.locator("#disks > div").count(), count);
      const columns = await page.locator("#disks > div").evaluateAll(cards =>
        cards.map(card => Array.from(card.querySelectorAll(".block"), block => block.textContent.split(" · ")[1])));
      assert.deepEqual(columns, layout);
      assert.match(await page.locator("#result").textContent(), /Tüm üyeler etkin/);
      await page.locator("#fail").click();
      const observed = await page.locator("#result").textContent();
      assert.match(observed, result);
      assert.equal(await page.locator(".offline").count(), 3);
      assert.equal(await page.locator("#fail").isDisabled(), true);
      if (offline) await page.screenshot({path:path.join(backup, `RAID_${level}.png`), fullPage:true});
      await page.locator("#reset").click();
      assert.equal(await page.locator(".offline").count(), 0);
      assert.equal(await page.locator("#reset").isDisabled(), true);
      lines.push(`${label} | RAID ${level} | ${size} MiB | ${observed} | Sıfırlama geçti.`);
    }
    await page.locator("#fail").click();
    await page.locator('[data-level="0"]').click();
    assert.equal(await page.locator(".offline").count(), 0);
    assert.match(await page.locator("#lv").textContent(), /64 MiB → Şu an 64 MiB/);
    assert.match(await page.locator("#vg").textContent(), /192 MiB boş/);
    await page.locator("#extend").click();
    const size = await page.locator("#lv").textContent();
    const vg = await page.locator("#vg").textContent();
    assert.match(size, /64 MiB → Şu an 128 MiB/);
    assert.match(vg, /128 MiB boş/);
    assert.equal(await page.locator("#extend").isDisabled(), true);
    if (offline) await page.screenshot({path:path.join(backup, "LVM.png"), fullPage:true});
    await page.locator("#undo").click();
    assert.match(await page.locator("#vg").textContent(), /192 MiB boş/);
    assert.match(await page.locator("#lv").textContent(), /Şu an 64 MiB/);
    assert.equal(await page.locator("#undo").isDisabled(), true);
    for (const width of [320, 390, 1050]) {
      await page.setViewportSize({width, height:850});
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    }
    assert.deepEqual(errors, []);
    assert.deepEqual(external, []);
    lines.push(`${label} | LVM | ${size} | ${vg} | Sıfırlama, 320/390/1050 px ve dış ağ isteği kontrolleri geçti.`);
  } finally {
    await context.close();
  }
}

(async () => {
  const browser = await chromium.launch({channel:"msedge"});
  try {
    await verify(browser, "Flask (yalnızca yerel HTTP)", process.argv[2] || "http://127.0.0.1:5000", false);
    await verify(browser, "Yerel HTML (tarayıcı çevrimdışı)", pathToFileURL(path.join(backup,"SIMULASYON.html")).href, true);
    const output = ["Tarayıcıda gözlenen simülasyon sonuçları. Linux ölçümü içermez.", ...lines].join("\n");
    fs.writeFileSync(path.join(backup,"DOGRULANMIS_SIMULASYON.txt"), output + "\n");
    console.log(output);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });

