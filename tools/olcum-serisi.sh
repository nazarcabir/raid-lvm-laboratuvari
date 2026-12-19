#!/usr/bin/env bash
set -Eeuo pipefail
export LC_ALL=C
[[ $# == 0 && $EUID == 0 && $(systemd-detect-virt) == microsoft ]]
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
exec 8>/run/lock/depolab-series.lock
flock -n 8
output=$(mktemp -d /var/tmp/depolab-evidence.XXXXXXXX)
chmod 755 "$output"
echo "EVIDENCE=$output"
exec > >(tee "$output/runner.txt") 2>&1
inventory() {
    date -Is
    cat /etc/os-release
    uname -r
    systemd-detect-virt
    lsblk -o NAME,TYPE,SIZE,MODEL
    ls -l /dev/loop-control /dev/mapper/control
    mdadm --version
    lvm version
    cat /proc/mdstat
    dmsetup ls
    losetup -l
    findmnt -rn -o TARGET,SOURCE
}
for m in loop raid0 raid1 raid456 dm_mod; do modprobe "$m"; done
inventory > "$output/ortam-once.txt" 2>&1
printf 'condition,trial,capacity_bytes,duration_seconds,lv_before_bytes,ext4_before_bytes,ext4_after_bytes,exit_code,cleanup_ok\n' > "$output/ham-olcumler.csv"
overall=0
for trial in {1..5}; do
    for condition in RAID0 RAID1 RAID5 LVM; do
        log="$output/${condition}_${trial}.txt"
        if [[ $condition == LVM ]]; then
            args=(lab/lvm.sh)
        else
            args=(lab/raid.sh "${condition#RAID}")
        fi
        status=0
        /usr/bin/time -f '%e' -o "$log.time" bash "${args[@]}" > "$log" 2>&1 || status=$?
        elapsed=$(tail -n1 "$log.time")
        capacity= lv_before= fs_before= fs_after=
        if [[ $condition == LVM ]]; then
            data=$(sed -nE 's/^LV bayt:[[:blank:]]+([0-9]+)[[:blank:]]+→[[:blank:]]+([0-9]+) \| ext4 bayt:[[:blank:]]+([0-9]+)[[:blank:]]+→[[:blank:]]+([0-9]+)[[:blank:]]*$/\1 \2 \3 \4/p' "$log")
            if [[ -n $data ]]; then read -r lv_before capacity fs_before fs_after <<< "$data"; fi
        else
            capacity=$(sed -nE 's/^RAID [015] \| Teorik: [0-9]+ bayt \| Gerçek md aygıtı: ([0-9]+) bayt$/\1/p' "$log")
        fi
        path=$(sed -n 's/^Geçici dizin: //p' "$log")
        cleanup=0
        if [[ $path =~ ^/var/tmp/depolab\.[[:alnum:]]{8}$ && ! -e $path && ! -L $path ]] &&
            grep -Fxq 'Geçici laboratuvar kaynakları temizlendi.' "$log" &&
            [[ $(losetup -lnO BACK-FILE) != *"$path/"* && $(findmnt -rn -o TARGET) != *"$path/"* ]]; then
            cleanup=1
        fi
        printf '%s,%s,%s,%s,%s,%s,%s,%s,%s\n' "$condition" "$trial" "$capacity" "$elapsed" "$lv_before" "$fs_before" "$fs_after" "$status" "$cleanup" | tee -a "$output/ham-olcumler.csv"
        if [[ $status != 0 || $cleanup != 1 || -z $capacity ]]; then
            overall=1
            tail -45 "$log"
            if [[ $cleanup != 1 ]]; then exit "$overall"; fi
        fi
    done
done
inventory > "$output/ortam-sonra.txt" 2>&1
echo "EVIDENCE=$output"
exit "$overall"
