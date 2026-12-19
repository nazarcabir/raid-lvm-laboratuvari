"""Record guest-wide busy CPU time between experiment result lines."""

import os
from pathlib import Path
import re
import subprocess
import sys


def busy_ticks():
    with Path("/proc/stat").open() as stream:
        _, user, nice, system, _, _, irq, softirq, *_ = stream.readline().split()
    return sum(map(int, (user, nice, system, irq, softirq)))


def main(command):
    ticks_per_second = os.sysconf("SC_CLK_TCK")
    previous = None
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as runner:
        for line in runner.stdout:
            sys.stdout.buffer.write(line)
            sys.stdout.buffer.flush()
            if line.startswith(b"EVIDENCE="):
                previous = busy_ticks()
            match = re.match(rb"^(RAID[015]|LVM),([1-5]),", line)
            if match and previous is not None:
                current = busy_ticks()
                condition, trial = (value.decode("ascii") for value in match.groups())
                print(f"CPU,{condition},{trial},{(current - previous) / ticks_per_second:.6f}", flush=True)
                previous = current
        return runner.wait()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
