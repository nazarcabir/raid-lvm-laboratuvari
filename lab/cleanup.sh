#!/usr/bin/env bash
set -eu
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
shopt -s nullglob
work=${1:-}
if [[ $EUID != 0 || ! $work =~ ^/var/tmp/depolab\.[[:alnum:]]{8}$ ||
      ! -d $work || -L $work || $(stat -c '%u:%a' "$work") != 0:700 ||
      ! -d $work/fs || -L $work/fs ]]; then
    echo 'Kullanım: sudo bash lab/cleanup.sh /var/tmp/depolab.XXXXXXXX' >&2
    exit 1
fi
if [[ $(readlink /proc/$$/fd/9 || true) != /run/lock/depolab.lock ]]; then
    exec 9>/run/lock/depolab.lock
fi
flock -n 9
if mountpoint -q "$work/fs"; then umount "$work/fs"; fi
loops=()
for img in "$work"/disk[1-5].img; do
    [[ -f $img && ! -L $img ]] || exit 1
    listing=$(losetup -j "$img" -n -O NAME)
    for loop in $listing; do
        [[ $loop =~ ^/dev/loop[0-9]+$ && $(losetup -n -O BACK-FILE "$loop") == "$img" ]] || exit 1
        loops+=("$loop")
    done
done
if (("${#loops[@]}")); then
    # Bir md aygıtını ancak bütün üyeleri bu imajlara bağlıysa durdur.
    for md in /sys/block/md*; do
        members=("$md"/slaves/*)
        own=0
        for member in "${members[@]}"; do
            for loop in "${loops[@]}"; do
                if [[ "/dev/${member##*/}" == "$loop" ]]; then own=$((own + 1)); fi
            done
        done
        if ((own)); then
            ((own == ${#members[@]})) || exit 1
            mdadm --stop "/dev/${md##*/}"
        fi
    done
    if [[ -f $work/lvm ]]; then
        devices=$(IFS=,; echo "${loops[*]}")
        vgchange --devices "$devices" -an "dl_${work##*.}"
    fi
    for loop in "${loops[@]}"; do losetup -d "$loop"; done
    udevadm settle
fi
for img in "$work"/disk[1-5].img; do
    [[ -z $(losetup -j "$img") ]] || exit 1
    rm -- "$img"
done
rm -f -- "$work/original" "$work/lvm"
rmdir -- "$work/fs" "$work"
echo 'Geçici laboratuvar kaynakları temizlendi.'

