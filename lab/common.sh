#!/usr/bin/env bash
set -Eeuo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
die() { echo "Hata: $*" >&2; exit 1; }
start() {
    [[ $(uname -s) == Linux && $EUID == 0 ]] || die "Ubuntu VM içinde sudo kullanın."
    local c
    for c in losetup mkfs.ext4 udevadm flock "$@"; do
        command -v "$c" >/dev/null || die "Eksik komut: $c"
    done
    umask 077
    exec 9>/run/lock/depolab.lock
    flock -n 9 || die "Laboratuvar zaten çalışıyor."
    work=$(mktemp -d /var/tmp/depolab.XXXXXXXX)
    tag="dl_${work##*.}"
    mkdir "$work/fs"
    echo "Geçici dizin: $work"
    trap finish EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM
    disks=()
}
disk() {
    # Yalnızca bu oturumun sıfırdan oluşturduğu imajı loop aygıtına bağla.
    local img="$work/disk$1.img" loop
    truncate -s 128M "$img"
    loop=$(losetup --find --show --nooverlap "$img")
    [[ $loop =~ ^/dev/loop[0-9]+$ && -b $loop &&
       $(losetup -n -O BACK-FILE "$loop") == "$img" ]] || die "Loop eşleşmedi."
    disks+=("$loop")
}
finish() {
    local status=$?
    trap - EXIT
    if ! bash "$(dirname -- "${BASH_SOURCE[0]}")/cleanup.sh" "$work"; then
        echo "Temizleme eksik. Yeniden çalıştırın: sudo bash lab/cleanup.sh $work" >&2
        exit 1
    fi
    exit "$status"
}
write_sample() {
    printf 'Laboratuvar deneme dosyası\n' > "$work/original"
    cp "$work/original" "$work/fs/mesaj.txt"
}

