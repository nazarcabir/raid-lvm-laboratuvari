#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
level=${1:-}
rebuild=${2:-}
[[ $# -le 2 && ( -z $rebuild || $rebuild == --rebuild ) ]] || die 'Kullanım: sudo bash lab/raid.sh 0|1|5|10 [--rebuild]'
layout=()
case "$level" in
    0) count=2; factor=2 ;;
    1) count=2; factor=1 ;;
    5) count=3; factor=2 ;;
    10) count=4; factor=2; layout=(--layout=n2) ;;
    *) die 'Kullanım: sudo bash lab/raid.sh 0|1|5|10 [--rebuild]' ;;
esac
[[ $level != 0 || -z $rebuild ]] || die 'RAID 0 eksik üyeden yeniden kurulamaz.'
start mdadm
for ((i=1; i<=count; i++)); do disk "$i"; done
array="/dev/md/$tag"
[[ ! -e $array && ! -L $array ]] || die "RAID adı kullanımda."
mdadm --create "$array" --metadata=1.2 --homehost=any --data-offset=1M \
    --level="$level" --raid-devices="$count" "${layout[@]}" --run "${disks[@]}"
udevadm settle
[[ -b $array ]] || die "RAID aygıtı oluşmadı."
md=$(basename "$(readlink -f "$array")")
# mkfs öncesinde dizinin bütün üyelerinin kendi loop'larımız olduğunu doğrula.
[[ $md =~ ^md[0-9]+$ ]] || die "Aygıt bir md dizisi değil."
members=("/sys/block/$md"/slaves/*)
(( ${#members[@]} == count )) || die "Dizi üye sayısı beklenenden farklı."
for member in "${disks[@]}"; do
    [[ -e /sys/block/$md/slaves/${member##*/} ]] || die "Diziye yabancı bir aygıt bağlandı."
done
if [[ $level != 0 ]]; then
    # İlk eşitleme tamamlanmadan disk çıkarmıyoruz.
    timeout 90 bash -c 'while [[ $(< "$1") != idle ]]; do sleep 1; done' _ "/sys/block/$md/md/sync_action"
    [[ $(< "/sys/block/$md/md/degraded") == 0 ]] || die "Dizi sağlıklı başlamadı."
fi
ideal=$((factor * 128 * 1024 * 1024))
actual=$(blockdev --getsize64 "$array")
printf 'RAID %s | Teorik: %s bayt | Gerçek md aygıtı: %s bayt\n' "$level" "$ideal" "$actual"
((actual <= ideal && actual >= ideal - factor * 4 * 1024 * 1024)) || die "Kapasite beklenen aralıkta değil."
mkfs.ext4 -q "$array"
mount "$array" "$work/fs"
write_sample
cmp "$work/original" "$work/fs/mesaj.txt"
umount "$work/fs"
mdadm --detail "$array"
if [[ $level == 0 ]]; then
    # RAID 0 eksik üyeyle çevrimdışı yeniden başlatılmaya çalışılır.
    mdadm --stop "$array"
    losetup -d "${disks[0]}"
    udevadm settle
    [[ -z $(losetup -j "$work/disk1.img") ]] || die "İlk disk ayrılamadı."
    # Kalan üyenin RAID metadata bilgisi okunabiliyor olmalı.
    mdadm --examine "${disks[1]}" >/dev/null
    if mdadm --assemble --run "$array" "${disks[1]}"; then
        die "Dizi beklenmedik biçimde başlatıldı."
    fi
    if [[ -b $array ]] && mount -o ro,noload "$array" "$work/fs"; then
        die "Dosya sistemi beklenmedik biçimde bağlandı."
    fi
    echo 'SONUÇ: Eksik üyeyle RAID 0 başlatılamadı; dosya erişilemez.'
else
    mdadm --manage "$array" --fail "${disks[0]}"
    mdadm --manage "$array" --remove "${disks[0]}"
    [[ $(< "/sys/block/$md/md/degraded") == 1 ]] || die "Tek üye kaybı görülmedi."
    mdadm --detail "$array"
    mount -o ro,noload "$array" "$work/fs"
    cmp "$work/original" "$work/fs/mesaj.txt"
    cat "$work/fs/mesaj.txt"
    echo 'SONUÇ: Tek üye kaybından sonra dosya bayt bayt aynı.'
    if [[ $rebuild == --rebuild ]]; then
        disk "$((count + 1))"
        mdadm --manage "$array" --add "${disks[count]}"
        cat /proc/mdstat
        timeout 90 bash -c 'while [[ $(< "$1/sync_action") != idle || $(< "$1/degraded") != 0 ]]; do sleep 0.2; done' _ "/sys/block/$md/md"
        mdadm --detail "$array"
        umount "$work/fs"
        mount -o ro,noload "$array" "$work/fs"
        cmp "$work/original" "$work/fs/mesaj.txt"
        echo 'SONUÇ: Yeni üyeyle yeniden kurma tamamlandı, dosya bayt bayt aynı.'
    fi
fi

