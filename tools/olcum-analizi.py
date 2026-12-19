import csv
import math
from pathlib import Path
from statistics import mean, stdev
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

evidence, output = map(Path, sys.argv[1:3])
output.mkdir(parents=True, exist_ok=True)
conditions = ("RAID0", "RAID1", "RAID5", "LVM")
labels = ("RAID 0", "RAID 1", "RAID 5", "LVM")
rows = []
if (evidence / "ham-olcumler.csv").is_file():
    with (evidence / "ham-olcumler.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
grouped = {}
metrics = ("capacity_bytes", "duration_seconds", "guest_cpu_seconds", "lv_before_bytes", "ext4_before_bytes", "ext4_after_bytes")
stats = []
for condition in conditions:
    trials = [row for row in rows if row["condition"] == condition and row["exit_code"] == "0" and row["cleanup_ok"] == "1"]
    grouped[condition] = trials
    for metric in metrics:
        values = [float(row[metric]) for row in trials if row[metric]]
        if not values:
            continue
        if not all(math.isfinite(v) and v > 0 for v in values):
            raise ValueError(f"Invalid {condition}/{metric}")
        stats.append({"condition": condition, "metric": metric, "n": len(values),
                      "mean": f"{mean(values):.6f}",
                      "sample_sd": f"{stdev(values):.6f}" if len(values) >= 2 else ""})
if stats:
    with (output / "olcum-ozeti.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(stats[0]))
        writer.writeheader()
        writer.writerows(stats)

blue, ink, pale = "#214e78", "#173451", "#e9f2f9"
fig, ax = plt.subplots(figsize=(8.6, 3.7), layout="constrained")
ax.set(xlim=(0, 10), ylim=(0, 6))
ax.axis("off")
def box(x, y, title, desc):
    ax.text(x, y, title + "\n" + desc, ha="center", va="center", color=ink,
            fontsize=10, linespacing=1.5, bbox=dict(boxstyle="round,pad=.65", fc=pale, ec=blue))
def arrow(x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1,y1), (x2,y2), arrowstyle="-|>", mutation_scale=15, fc=blue, ec=blue))
box(2.4, 5.1, "Windows ana makine", "Flask • localhost")
box(2.4, 3.4, "Tarayıcı", "RAID ve LVM modeli")
box(7.4, 5.1, "Hyper-V • Ubuntu", "Tek dinamik VHDX")
box(7.4, 3.4, "Bash laboratuvarı", "128 MiB imajlar → loop")
box(5.6, 1.4, "Linux md", "RAID 0 / 1 / 5 → ext4")
box(8.8, 1.4, "Device mapper", "PV → VG → LV → ext4")
arrow(2.4, 4.55, 2.4, 3.95)
arrow(7.4, 4.55, 7.4, 3.95)
arrow(7.12, 2.86, 5.9, 1.96)
arrow(7.7, 2.86, 8.55, 1.96)
fig.savefig(output / "mimari.png", dpi=180, facecolor="white")
plt.close(fig)

if len({item["condition"] for item in stats if item["metric"] == "duration_seconds" and item["n"] == 5}) == 4:
    fig, axes = plt.subplots(1, 3, figsize=(11.4, 3.5), layout="constrained")
    for ax, field, divisor, title, ylabel in (
        (axes[0], "capacity_bytes", 1048576, "Blok kapasitesi", "MiB"),
        (axes[1], "duration_seconds", 1, "Duvar saati", "s"),
        (axes[2], "guest_cpu_seconds", 1, "Konuk etkin CPU süresi", "CPU-s"),
    ):
        groups = [[float(row[field])/divisor for row in grouped[key]] for key in conditions]
        ax.bar(labels, [mean(x) for x in groups], yerr=[stdev(x) for x in groups],
               color="#bcd5ea", edgecolor=blue, capsize=4)
        for i, group in enumerate(groups):
            ax.scatter([i+(j-2)*.055 for j in range(len(group))], group, color=ink, s=14, zorder=3)
        ax.set(title=title, ylabel=ylabel)
        ax.grid(axis="y", color="#e6e9ee", linewidth=.7)
        ax.set_axisbelow(True)
        ax.spines[["right","top"]].set_visible(False)
    fig.savefig(output / "olcumler.png", dpi=180, facecolor="white")
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(7.5, 3.3), layout="constrained")
    sets = [("LV", "lv_before_bytes", "capacity_bytes"), ("ext4", "ext4_before_bytes", "ext4_after_bytes")]
    for offset, state, index, color in ((-.19, "Önce", 1, "#c3d9ed"), (.19, "Sonra", 2, "#477ca8")):
        groups = [[float(row[item[index]])/1048576 for row in grouped["LVM"]] for item in sets]
        ax.bar([offset,1+offset], [mean(x) for x in groups], width=.35, color=color,
               yerr=[stdev(x) for x in groups], capsize=4, label=state)
    ax.set(xticks=[0,1], xticklabels=["LV blok katmanı","ext4 dosya sistemi"], ylabel="MiB", title="LVM ve ext4 kapasite değişimi")
    ax.legend(frameon=False)
    ax.spines[["right","top"]].set_visible(False)
    fig.savefig(output / "lvm-buyume.png", dpi=180, facecolor="white")
    plt.close(fig)
print("Valid observations per condition:", {name: len(items) for name, items in grouped.items()})
