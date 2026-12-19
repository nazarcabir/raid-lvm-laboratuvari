#!/usr/bin/env bash
source "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
[[ $# == 0 ]] || die 'Kullanım: sudo bash lab/lvm.sh'
start pvcreate vgcreate lvcreate vgchange lvextend pvs vgs lvs resize2fs
disk 1
disk 2
devices=$(IFS=,; echo "${disks[*]}")
# LVM'in bakacağı aygıtları laboratuvar döngüleriyle sınırla.
pvcreate --config "backup { backup=0 archive=0 }" --devices "$devices" "${disks[@]}"
vgcreate --config "backup { backup=0 archive=0 }" --devices "$devices" "$tag" "${disks[@]}"
touch "$work/lvm"
lvcreate --config "backup { backup=0 archive=0 }" --devices "$devices" -L 64M -n veri "$tag"
lv="/dev/$tag/veri"
udevadm settle
[[ -b $lv ]] || die "LV oluşmadı."
mkfs.ext4 -q "$lv"
mount "$lv" "$work/fs"
write_sample
pvs --devices "$devices"
vgs --devices "$devices" "$tag"
lvs --devices "$devices" "$tag"
before=$(blockdev --getsize64 "$lv")
fs_before=$(df -B1 --output=size "$work/fs" | tail -n1)
df -h "$work/fs"
# Önce blok aygıtı, ardından üzerinde bağlı duran ext4 büyür.
lvextend --config "backup { backup=0 archive=0 }" --devices "$devices" -L +64M "$tag/veri"
resize2fs "$lv"
after=$(blockdev --getsize64 "$lv")
fs_after=$(df -B1 --output=size "$work/fs" | tail -n1)
lvs --devices "$devices" "$tag"
df -h "$work/fs"
printf 'LV bayt: %s → %s | ext4 bayt: %s → %s\n' "$before" "$after" "$fs_before" "$fs_after"
((before == 64*1024*1024 && after == 128*1024*1024 && fs_after > fs_before)) ||
    die "Beklenen kapasite artışı görülmedi."
umount "$work/fs"
mount -o ro,noload "$lv" "$work/fs"
cmp "$work/original" "$work/fs/mesaj.txt"
echo 'SONUÇ: LV ve ext4 büyüdü, dosya korundu.'

