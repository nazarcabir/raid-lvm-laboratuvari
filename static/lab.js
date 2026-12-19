"use strict";

// Her satır bir şerit, her sütun bir disk. P eşlik bloğunu temsil eder.
const levels = {
  "0": {rows: [["A","B"],["C","D"],["E","F"]], text: "Şeritleme: Ardışık bloklar disklere sırayla dağıtılır."},
  "1": {rows: [["A","A"],["B","B"],["C","C"]], text: "Aynalama: Her blok iki diskte de tutulur."},
  "5": {rows: [["A","B","P1"],["C","P2","D"],["P3","E","F"]], text: "Dağıtılmış eşlik: XOR eşlik bloğu şeritler arasında disk değiştirir."},
  "10": {rows: [["A","A","B","B"],["C","C","D","D"],["E","E","F","F"]], text: "Şeritler iki ayna çiftine dağılır. Her veri bloğu kendi ayna çiftinin iki diskinde tutulur."},
};

function raid(level, failed) {
  const {rows, text} = levels[level];
  const count = rows[0].length;
  const usable = {"0": count, "1": 1, "5": count - 1, "10": count / 2}[level];
  return {rows, text, count, capacity: usable * 128, accessible: !failed || String(level) !== "0"};
}

function snapshot(captured, changed) {
  return {origin: changed ? "B" : "A", copy: captured ? "A" : null,
    copiesBeforeWrite: captured && changed ? 1 : 0};
}

const sampleValues = {A: 5, B: 3, C: 9, D: 6, E: 12, F: 10};

function recoverStripe(row, failedDisk) {
  // Eğitim örneğindeki iki veri bloğundan eşlik baytını hesapla.
  const parityIndex = row.findIndex(block => block.startsWith("P"));
  const values = row.map(block => sampleValues[block]);
  const parity = values.filter(value => value !== undefined)
    .reduce((value, block) => value ^ block, 0);
  if (failedDisk === parityIndex) return null;
  const survivingData = values.find((value, i) => i !== failedDisk && i !== parityIndex);
  return {block: row[failedDisk], parity, survivingData, recovered: parity ^ survivingData};
}

function lvm(expanded) {
  const before = 64;
  const current = before + (expanded ? 64 : 0);
  return {before, current, free: 256 - current};
}

if (typeof module !== "undefined") module.exports = {raid, lvm, recoverStripe, snapshot};

// Tarayıcıda yalnızca sayfanın durumu değişir.
if (typeof document !== "undefined") {
  const el = id => document.getElementById(id);
  let level = "0";
  let failed = false;
  let rebuild = "";
  let expanded = false;
  let captured = false;
  let changed = false;
  function renderRaid() {
    const model = raid(level, failed);
    const recovery = failed && level === "5" ? recoverStripe(model.rows[0], 0) : null;
    el("description").textContent = model.text;
    el("capacity").textContent = `${model.count} × 128 MiB ham · ${model.capacity} MiB teorik kullanılabilir`;
    el("disks").replaceChildren();
    for (let i = 0; i < model.count; i++) {
      const card = document.createElement("div");
      const heading = document.createElement("strong");
      const offline = failed && i === 0;
      const state = offline ? (rebuild ? "Yeniden kuruluyor" : "Arızalı") : "Etkin";
      heading.textContent = `Disk ${i + 1} · ${state}`;
      card.append(heading);
      model.rows.forEach((row, stripe) => {
        const block = document.createElement("span");
        block.className = offline ? "block offline" : row[i].startsWith("P") ? "block parity" : "block";
        block.textContent = `Şerit ${stripe + 1} · ${offline ? "Erişilemiyor" : row[i]}`;
        card.append(block);
      });
      el("disks").append(card);
    }
    el("fail").disabled = failed;
    el("reset").disabled = !failed && rebuild !== "done";
    el("rebuild").disabled = !failed || !model.accessible || Boolean(rebuild);
    el("finish-rebuild").disabled = rebuild !== "active";
    el("result").textContent = rebuild === "active" ? "Yedek üye ekleniyor. Kalan üyelerden yeni üyeye veri yazılıyor."
      : rebuild === "done" ? "Simülasyonda yeniden kurma tamamlandı. Tüm üyeler etkin."
      : !failed ? "Tüm üyeler etkin. Veri okunabilir."
      : !model.accessible ? "Veri okunamaz. Şeritlerin bir bölümü kayıp."
      : level === "1" ? "Veri okunabilir. Kopyası Disk 2’de."
      : level === "10" ? "Veri okunabilir. Disk 1’in aynası Disk 2’de; ikinci ayna çifti etkin."
      : `Veri okunabilir. Örnek şerit 1: ${recovery.block} = P1 XOR B = ${recovery.parity} XOR ${recovery.survivingData} = ${recovery.recovered}.`;
  }
  function renderLvm() {
    const model = lvm(expanded);
    el("vg").textContent = `256 MiB toplam · ${model.free} MiB boş`;
    el("lv").textContent = `Başlangıç ${model.before} MiB → Şu an ${model.current} MiB`;
    el("bar").value = model.current;
    el("extend").disabled = expanded;
    el("undo").disabled = !expanded && !captured && !changed;
    const view = snapshot(captured, changed);
    el("capture").disabled = captured || changed;
    el("write-block").disabled = changed;
    el("snapshot-result").textContent = `Kaynak blok: ${view.origin} · Snapshot: ${view.copy ?? "Yok"} · Yazma öncesi kopyalanan blok: ${view.copiesBeforeWrite}`;
  }
  const buttons = el("levels").querySelectorAll("button");
  for (const button of buttons) {
    button.onclick = () => {
      level = button.dataset.level;
      failed = false;
      rebuild = "";
      buttons.forEach(option => option.setAttribute("aria-pressed", String(option === button)));
      renderRaid();
    };
  }
  el("fail").onclick = () => { failed = true; rebuild = ""; renderRaid(); };
  el("reset").onclick = () => { failed = false; rebuild = ""; renderRaid(); };
  el("rebuild").onclick = () => { rebuild = "active"; renderRaid(); };
  el("finish-rebuild").onclick = () => { failed = false; rebuild = "done"; renderRaid(); };
  el("extend").onclick = () => { expanded = true; renderLvm(); };
  el("undo").onclick = () => { expanded = false; captured = false; changed = false; renderLvm(); };
  el("capture").onclick = () => { captured = true; renderLvm(); };
  el("write-block").onclick = () => { changed = true; renderLvm(); };
  renderRaid();
  renderLvm();
}

