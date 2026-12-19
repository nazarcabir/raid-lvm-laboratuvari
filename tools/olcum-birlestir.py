"""Combine measured console CPU times and terminal capacity evidence with raw rows."""

import csv
from pathlib import Path
import re
import sys


def combine(folder):
    original = folder / "ham-olcumler-konuk.csv"
    output = folder / "ham-olcumler.csv"
    if not original.exists():
        output.replace(original)
    console = (folder / "verified-series-console.txt").read_text(encoding="utf-8")
    cpu = {
        (condition, trial): value
        for condition, trial, value in re.findall(r"^CPU,(RAID[015]|LVM),([1-5]),([\d.]+)$", console, re.M)
    }
    with original.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        columns = [*reader.fieldnames, "guest_cpu_seconds"]
        rows = list(reader)
    for row in rows:
        condition, trial = row["condition"], row["trial"]
        row["guest_cpu_seconds"] = cpu.get((condition, trial), "")
        if condition == "LVM" and row["exit_code"] == "0":
            terminal = (folder / f"LVM_{trial}.txt").read_text(encoding="utf-8")
            values = re.search(r"^LV bayt: (\d+) →\s+(\d+) \| ext4 bayt:\s+(\d+) →\s+(\d+)$", terminal, re.M)
            if values:
                row.update(zip(("lv_before_bytes", "capacity_bytes", "ext4_before_bytes", "ext4_after_bytes"), values.groups()))
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    combine(Path(sys.argv[1]))
