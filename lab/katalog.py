#!/usr/bin/env python3
"""Run catalog 003 only on the four verified DepoLab Hyper-V disks."""

import argparse
from contextlib import ExitStack, contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time


MIB = 1024 ** 2
MARKER = 192 * MIB


def run(*command):
    return subprocess.run(command, check=True, stdout=subprocess.PIPE, text=True).stdout.strip()


def inventory():
    data = json.loads(run("lsblk", "-bJpo", "NAME,TYPE,SIZE,HCTL,MODEL,MOUNTPOINTS"))
    disks = [d for d in data["blockdevices"] if d["type"] == "disk"]
    system = [d for d in disks if d["size"] == 24 * 1024 ** 3 and d["hctl"] == "0:0:0:0"]
    if len(disks) != 5 or len(system) != 1:
        raise RuntimeError("Expected the system disk and exactly four dedicated lab disks")
    if not any("/" in (c.get("mountpoints") or []) for c in system[0].get("children", [])):
        raise RuntimeError("Expected the active Ubuntu root on the dedicated 24 GiB system disk")
    selected = []
    for index in range(1, 5):
        matches = [d for d in disks if d["hctl"] == f"0:0:0:{9 + index}" and
                   d["size"] == (2048 + 64 * index) * MIB and d["model"].strip() == "Virtual Disk"]
        if len(matches) != 1:
            raise RuntimeError(f"Lab disk {index} identity mismatch")
        disk = matches[0]
        holders = Path("/sys/class/block", Path(disk["name"]).name, "holders")
        if disk.get("children") or any(disk.get("mountpoints") or []) or any(holders.iterdir()):
            raise RuntimeError(f"Lab disk {index} is already in use")
        signatures = json.loads(run("wipefs", "--json", "--output", "TYPE,LABEL", disk["name"]))["signatures"]
        label = f"BMU003LAB{index}"
        if signatures and signatures != [{"type": "ext4", "label": label}]:
            raise RuntimeError(f"Unexpected signature on lab disk {index}")
        selected.append((disk["name"], label, bool(signatures)))
    return selected


def mounts(stack, scratch, initialize):
    disks = inventory()
    if not initialize and not all(ready for _, _, ready in disks):
        raise RuntimeError("For the first run, use --initialize after verifying all four Hyper-V slots")
    for device, label, ready in disks:
        if not ready:
            if (device, label, False) not in inventory():
                raise RuntimeError("Disk identity changed before formatting")
            run("mkfs.ext4", "-qF", "-L", label, device)
    roots = []
    for device, label, ready in inventory():
        if not ready:
            raise RuntimeError(f"Missing expected ext4 signature: {label}")
        mount = scratch / label
        mount.mkdir()
        run("mount", "-o", "nodev,nosuid,noexec", device, str(mount))
        stack.callback(run, "umount", str(mount))
        root = Path(tempfile.mkdtemp(prefix="run-", dir=mount))
        stack.callback(root.rmdir)
        roots.append(root)
    return roots


def loop(stack, parent, name, size=512):
    path = parent / f"{name}.img"
    with path.open("xb") as stream:
        stream.truncate(size * MIB)
    def remove_image():
        run("udevadm", "settle")
        if run("losetup", "-j", str(path)):
            raise RuntimeError(f"Image still attached; retained for cleanup: {path}")
        path.unlink()

    stack.callback(remove_image)
    device = run("losetup", "--find", "--show", "--nooverlap", str(path))
    if not re.fullmatch(r"/dev/loop\d+", device) or run("losetup", "-nO", "BACK-FILE", device) != str(path):
        raise RuntimeError("Loop device ownership mismatch")
    stack.callback(run, "losetup", "-d", device)
    return device


def record(path, *command):
    with path.open("a", encoding="utf-8") as out:
        print(datetime.now(timezone.utc).isoformat(), *command, file=out)
        out.write(run(*command) + "\n")


def fio(out, device, direction, recovery=None):
    command = ("fio", "--name=catalog003", f"--filename={device}", f"--rw={direction}",
               "--direct=1", "--ioengine=libaio", "--iodepth=8", "--numjobs=1", "--bs=128k",
               "--size=128m", "--time_based=1", "--runtime=8", "--refill_buffers=1",
               "--output-format=json", f"--output={out}")
    if recovery is None:
        run(*command)
        return
    state, trace = recovery
    progress = []
    with subprocess.Popen(command) as job:
        try:
            while job.poll() is None:
                equals((state / "sync_action").read_text().strip(), "recover", "Recovery finished during fio")
                sample = recovery_progress(state)
                if sample is None:
                    raise RuntimeError("Unavailable active recovery progress in /proc/mdstat")
                progress.append(sample[0])
                time.sleep(0.25)
            if job.returncode:
                raise subprocess.CalledProcessError(job.returncode, command)
        finally:
            if job.poll() is None:
                job.terminate()
    if len(progress) < 2 or any(b < a for a, b in zip(progress, progress[1:])) or progress[-1] <= progress[0]:
        raise RuntimeError("No advancing recovery observed during fio")
    with trace.open("a", encoding="utf-8") as stream:
        print(f"fio-recovery {direction} samples={len(progress)} first={progress[0]} last={progress[-1]}", file=stream)
        print(f"fio-recovery {direction} mdstat-blocks={','.join(map(str, progress))}", file=stream)


def wait_for(predicate, seconds=180):
    deadline = time.monotonic() + seconds
    while not predicate():
        if time.monotonic() >= deadline:
            raise RuntimeError("Timed out waiting for expected RAID state")
        time.sleep(0.1)


def recovery_progress(state):
    # sync_completed is a checkpoint counter. mdstat reports live completed I/O.
    name = re.escape(state.parent.name)
    status = Path("/proc/mdstat").read_text()
    array = re.search(rf"^{name}\s*:[^\n]*\n((?:[ \t]+[^\n]*\n)*)", status, re.M)
    if array:
        progress = re.search(r"\brecovery\s*=.*?\((\d+)\s*/\s*(\d+)\)", array[1])
        if progress:
            return int(progress[1]), int(progress[2])


def recovery_started(state):
    counters = recovery_progress(state)
    return counters is not None and 0 < counters[0] < counters[1]


def read_marker(device):
    return subprocess.check_output(["dd", f"if={device}", "iflag=direct", "bs=4096",
                                    f"skip={MARKER // 4096}", "count=1", "status=none"])


def write_marker(device, marker):
    subprocess.run(["dd", f"of={device}", "oflag=direct", "conv=notrunc,fsync", "bs=4096",
                    f"seek={MARKER // 4096}", "status=none"], input=marker, check=True)


def equals(actual, expected, message):
    if actual != expected:
        raise RuntimeError(message)


def settled(*command, attempts=5):
    """Run a command that needs exclusive access after udev's post-write blkid probe has closed the device."""
    for attempt in range(attempts):
        run("udevadm", "settle")
        try:
            return run(*command)
        except subprocess.CalledProcessError:
            if attempt == attempts - 1:
                raise
            time.sleep(1)


def raid(roots, output, level, trial):
    count = {0: 2, 1: 2, 5: 3, 10: 4}[level]
    tag = f"raid{level}-{trial}"
    trace = output / f"{tag}.txt"
    with ExitStack() as resources:
        members = [loop(resources, root, tag) for root in roots[:count]]
        spare = loop(resources, roots[0], f"{tag}-spare") if level else None
        name = f"/dev/md/b{output.name[-6:]}{level}t{trial}"
        if os.path.lexists(name):
            raise RuntimeError("RAID device name is already in use")
        layout = ["--layout=n2"] if level == 10 else []
        record(trace, "mdadm", "--create", name, "--metadata=1.2", "--homehost=any",
               f"--level={level}", f"--raid-devices={count}", *layout, "--run", *members)
        resources.callback(settled, "mdadm", "--stop", name)
        run("udevadm", "settle")
        md = Path("/sys/block", Path(name).resolve().name)
        equals({str(Path("/dev", p.name)) for p in (md / "slaves").iterdir()}, set(members), "RAID members differ")
        state = md / "md"
        action = lambda: (state / "sync_action").read_text().strip()
        degraded = lambda: (state / "degraded").read_text().strip()
        if level:
            wait_for(lambda: action() == "idle" and degraded() == "0")
        size = int(run("blockdev", "--getsize64", name))
        expected = {0: 2, 1: 1, 5: 2, 10: 2}[level] * 512 * MIB
        if not expected - 16 * MIB <= size <= expected:
            raise RuntimeError("Unexpected array capacity")
        marker = b"A" * 4096
        write_marker(name, marker)
        record(trace, "blockdev", "--getsize64", name)
        record(trace, "mdadm", "--detail", name)
        # Allocate the work region before timing either healthy or rebuilding I/O.
        fio(output / f"{tag}-warmup.json", name, "write")
        fio(output / f"{tag}-healthy-write.json", name, "write")
        fio(output / f"{tag}-healthy-read.json", name, "read")
        if level:
            record(trace, "mdadm", "--manage", name, "--fail", members[0])
            record(trace, "mdadm", "--manage", name, "--remove", members[0])
            equals(degraded(), "1", "Expected one failed member")
            equals(read_marker(name), marker, "Data mismatch after disk failure")
            record(trace, "mdadm", "--detail", name)
            # Limit only this array. 512 MiB at <= 8 MiB/s leaves time for both fio windows.
            for option in ("sync_speed_min", "sync_speed_max"):
                (state / option).write_text("8192\n")
            record(trace, "mdadm", "--manage", name, "--add", spare)
            # md can advertise "recover" before the recovery thread publishes sector counters.
            wait_for(lambda: action() == "recover" and recovery_started(state), 12)
            for direction in ("write", "read"):
                equals(action(), "recover", "Recovery did not overlap fio start")
                record(trace, "cat", str(state / "sync_completed"), "/proc/mdstat")
                fio(output / f"{tag}-rebuild-{direction}.json", name, direction, recovery=(state, trace))
                equals(action(), "recover", "Recovery finished during fio; reject the trial")
                record(trace, "cat", str(state / "sync_completed"), "/proc/mdstat")
            for option in ("sync_speed_min", "sync_speed_max"):
                (state / option).write_text("system\n")
            wait_for(lambda: action() == "idle" and degraded() == "0")
            record(trace, "mdadm", "--detail", name)
        equals(read_marker(name), marker, "Data mismatch after measurements")
        record(trace, "echo", "Data integrity verified")
    record(trace, "echo", "Temporary array and loop devices removed")


def snapshot(roots, output, trial):
    tag = f"snap-{trial}"
    trace = output / f"{tag}.txt"
    vg = f"b{output.name[-6:]}s{trial}"
    with ExitStack() as resources:
        device = loop(resources, roots[0], tag, 1024)
        lvm = ["--devices", device, "--config", "backup { backup=0 archive=0 }"]
        run("pvcreate", *lvm, device)
        run("vgcreate", *lvm, vg, device)
        resources.callback(settled, "vgremove", "-f", *lvm, vg)
        run("lvcreate", *lvm, "-L", "384m", "-n", "origin", vg)
        origin = f"/dev/{vg}/origin"
        copy = f"/dev/{vg}/old"
        a, b = b"A" * 4096, b"B" * 4096
        write_marker(origin, a)
        # Establish the same allocated write region for both measured conditions.
        fio(output / f"{tag}-warmup.json", origin, "write")
        if trial % 2:
            fio(output / f"{tag}-base-write.json", origin, "write")
        run("lvcreate", *lvm, "-s", "-L", "256m", "-n", "old", origin)
        fio(output / f"{tag}-cow-write.json", origin, "write")
        write_marker(origin, b)
        equals(read_marker(origin), b, "Origin data mismatch")
        equals(read_marker(copy), a, "Snapshot did not preserve old data")
        percent = run("lvs", *lvm, "--noheadings", "-o", "data_percent", f"{vg}/old")
        if not 0 < float(percent) < 100:
            raise RuntimeError("Snapshot COW usage invalid")
        record(trace, "lvs", *lvm, "-o", "lv_name,origin,lv_size,data_percent,lv_attr", vg)
        record(trace, "echo", "Origin B; snapshot A. Both blocks verified.")
        # A udev probe opening the origin right after a write would defer the merge to the next activation.
        run("udevadm", "settle")
        record(trace, "lvconvert", *lvm, "--merge", copy)
        refreshed = [float("-inf")]
        def merged():
            if run("lvs", *lvm, "--noheadings", "-o", "lv_name", vg).split() == ["origin"]:
                return True
            # Deferred merge: reload the closed origin so the merge starts now, then at most every 10 s.
            if time.monotonic() - refreshed[0] >= 10:
                run("udevadm", "settle")
                run("lvchange", *lvm, "--refresh", f"{vg}/origin")
                refreshed[0] = time.monotonic()
            return False
        try:
            wait_for(merged, 60)
        except RuntimeError:
            raise RuntimeError("Snapshot merge did not complete") from None
        equals(read_marker(origin), a, "Snapshot merge did not restore origin data")
        record(trace, "echo", "Snapshot merged; origin block A restored and verified.")
        if not trial % 2:
            fio(output / f"{tag}-base-write.json", origin, "write")
    record(trace, "echo", "Temporary VG and loop device removed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--initialize", action="store_true", help="format only the four verified blank lab VHDX disks")
    args = parser.parse_args()
    if os.geteuid() != 0 or run("systemd-detect-virt") != "microsoft" or run("hostname", "-s") != "depolab-ubuntu":
        parser.error("Run with administrator approval in the dedicated DepoLab-Ubuntu Hyper-V guest")
    if not run("fio", "--version").startswith("fio-"):
        parser.error("Install Ubuntu's fio package first")
    output = Path(tempfile.mkdtemp(prefix="bmu003-evidence.", dir="/var/tmp"))
    print(f"EVIDENCE={output}", flush=True)
    record(output / "inventory.txt", "lsblk", "-b", "-o", "NAME,TYPE,SIZE,HCTL,MODEL,FSTYPE,MOUNTPOINT")
    record(output / "inventory.txt", "fio", "--version")
    with tempfile.TemporaryDirectory(prefix="bmu003-mounts.", dir="/var/tmp") as scratch, ExitStack() as stack:
        roots = mounts(stack, Path(scratch), args.initialize)
        for trial in range(1, 6):
            for level in (0, 1, 5, 10):
                raid(roots, output, level, trial)
            snapshot(roots, output, trial)
    record(output / "inventory-after.txt", "lsblk", "-b", "-o", "NAME,TYPE,SIZE,HCTL,MODEL,FSTYPE,MOUNTPOINT")
    record(output / "inventory-after.txt", "cat", "/proc/mdstat")
    record(output / "inventory-after.txt", "dmsetup", "ls")


if __name__ == "__main__":
    import fcntl
    os.environ.update(LC_ALL="C", PATH="/usr/sbin:/usr/bin:/sbin:/bin")
    if os.geteuid() != 0:
        raise SystemExit("Ubuntu administrator required")
    with open("/run/lock/depolab.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        main()
