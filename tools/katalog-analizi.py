"""Summarize only a complete, verified series of catalog fio trials."""

import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import re
from statistics import mean, stdev


METRICS = ("mib_s", "iops", "mean_latency_us")


def load_one(folder, group, condition, direction, trial):
    tag = f"{group}-{trial}"
    trace = (folder / f"{tag}.txt").read_text(encoding="utf-8")
    required = ("Origin B; snapshot A. Both blocks verified.", "Snapshot merged; origin block A restored and verified.",
                "Temporary VG and loop device removed") if group == "snap" else (
        "Data integrity verified", "Temporary array and loop devices removed")
    if any(marker not in trace for marker in required):
        raise ValueError(f"Missing verification in {tag}")
    if condition == "rebuild":
        marker = re.search(rf"^fio-recovery {direction} samples=(\d+) first=(\d+) last=(\d+)$", trace, re.M)
        if not marker or int(marker[1]) < 2 or int(marker[2]) >= int(marker[3]) or trace.count("recovery =") < 4:
            raise ValueError(f"Missing rebuild overlap evidence in {tag} ({direction})")
        observed = re.search(rf"^fio-recovery {direction} mdstat-blocks=(\d+(?:,\d+)+)$", trace, re.M)
        if not observed:
            raise ValueError(f"Missing kernel progress samples in {tag} ({direction})")
        blocks = [int(value) for value in observed[1].split(",")]
        if (len(blocks), blocks[0], blocks[-1]) != tuple(map(int, marker.groups())) or blocks != sorted(blocks):
            raise ValueError(f"Inconsistent kernel progress samples in {tag} ({direction})")
    raw = json.loads((folder / f"{tag}-{condition}-{direction}.json").read_text(encoding="utf-8"))
    job, = raw["jobs"]
    if job["error"] or job["jobname"] != "catalog003":
        raise ValueError(f"Unexpected fio job in {tag}")
    io = job[direction]
    values = (io["bw_bytes"] / 1048576, io["iops"], io["lat_ns"]["mean"] / 1000)
    if any(value <= 0 for value in values) or io["runtime"] < 7500:
        raise ValueError(f"Incomplete observation in {tag}")
    return {"group": group, "condition": condition, "direction": direction, "trial": trial,
            **dict(zip(METRICS, values))}


def write(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    (args.evidence / "inventory-after.txt").read_text(encoding="utf-8")
    groups = {}
    for level in (0, 1, 5, 10):
        for direction in ("read", "write"):
            groups[f"raid{level}", direction] = ("healthy", "rebuild") if level else ("healthy",)
    groups["snap", "write"] = ("base", "cow")
    rows = [load_one(args.evidence, group, condition, direction, trial)
            for (group, direction), conditions in groups.items() for condition in conditions for trial in range(1, 6)]
    rows_by_group = defaultdict(list)
    for row in rows:
        rows_by_group[row["group"], row["direction"], row["condition"]].append(row)
    summary = []
    for (group, direction, condition), sample in rows_by_group.items():
        for metric in METRICS:
            values = [row[metric] for row in sample]
            baseline = groups[group, direction][0]
            reference = mean(row[metric] for row in rows_by_group[group, direction, baseline])
            summary.append(dict(group=group, direction=direction, condition=condition, metric=metric,
                                n=len(values), mean=mean(values), sample_sd=stdev(values),
                                change_pct=100 * (mean(values) / reference - 1)))
    args.output.mkdir(parents=True, exist_ok=True)
    write(args.output / "fio-ham.csv", rows)
    write(args.output / "fio-ozet.csv", summary)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    for metric in METRICS:
        figure, ax = plt.subplots(figsize=(11, 6), layout="constrained")
        values = [row for row in summary if row["metric"] == metric]
        ax.barh(range(len(values)), [row["mean"] for row in values],
                xerr=[row["sample_sd"] for row in values], capsize=3)
        ax.set_yticks(range(len(values)), [f"{r['group']} {r['direction']} {r['condition']}" for r in values])
        ax.invert_yaxis()
        ax.set_xlabel({"mib_s": "MiB/s", "iops": "IOPS", "mean_latency_us": "µs, ortalama gecikme"}[metric])
        figure.savefig(args.output / f"fio-{metric}.png", dpi=160)
        plt.close(figure)


if __name__ == "__main__":
    main()
