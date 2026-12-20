#!/usr/bin/env bash
# Katalog 003 tek giriş noktası: ön kontroller -> olc.sh -> lab/katalog.py -> kanıt arşivi.
# Kullanım (DepoLab-Ubuntu konuğunda, proje klasöründe):
#   sudo bash katalog-calistir.sh               # tam akış
#   sudo bash katalog-calistir.sh --kontrol     # yalnızca ön kontroller, hiçbir şeye yazmaz
#   sudo bash katalog-calistir.sh --olc-atla    # olc.sh doğrulamasını atla, yalnızca katalog serisi
set -Eeuo pipefail
export LC_ALL=C PATH=/usr/sbin:/usr/bin:/sbin:/bin
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

HESAP=depolab
KONUK=depolab-ubuntu
PAKETLER=(fio mdadm lvm2 e2fsprogs util-linux python3 time)
KOMUTLAR=(fio mdadm lvm losetup mkfs.ext4 wipefs lsblk udevadm dmsetup python3 /usr/bin/time flock tar sha256sum)

kontrol_only=0 olc_atla=0
for arg in "$@"; do
    case $arg in
        --kontrol) kontrol_only=1 ;;
        --olc-atla) olc_atla=1 ;;
        *) echo "Bilinmeyen seçenek: $arg" >&2; exit 2 ;;
    esac
done

ok()   { printf '[ TAMAM ] %s\n' "$*"; }
fail() { printf '[ HATA  ] %s\n' "$1" >&2; [[ -n ${2:-} ]] && printf '          Çözüm: %s\n' "$2" >&2; exit 1; }

# 1) Hesap ve yetki
[[ $EUID == 0 ]] || fail "Betik yönetici yetkisi istiyor." "sudo bash katalog-calistir.sh"
kullanici=${SUDO_USER:-}
[[ -n $kullanici && $kullanici != root ]] || fail "Betik sudo ile, normal kullanıcıdan çalıştırılmalı." "$HESAP hesabıyla oturum açıp sudo bash katalog-calistir.sh"
id "$HESAP" >/dev/null 2>&1 || fail "'$HESAP' hesabı yok." "sudo adduser $HESAP && sudo usermod -aG sudo $HESAP"
id -nG "$HESAP" | tr ' ' '\n' | grep -qx sudo || fail "'$HESAP' sudo grubunda değil." "sudo usermod -aG sudo $HESAP, sonra oturumu kapatıp yeniden aç"
[[ $kullanici == "$HESAP" ]] || printf '[ UYARI ] Betiği %s yerine %s çalıştırıyor.\n' "$HESAP" "$kullanici"
ok "Hesap: $HESAP var, sudo grubunda; çalıştıran: $kullanici"

# 2) Konuk kimliği
. /etc/os-release
[[ ${ID:-} == ubuntu && ${VERSION_ID:-} == 24.04 ]] || fail "Ubuntu 24.04 bekleniyordu, bulunan: ${PRETTY_NAME:-bilinmiyor}"
virt=$(systemd-detect-virt 2>/dev/null || true)
[[ $virt == microsoft ]] || fail "Hyper-V konuğu bekleniyordu, bulunan: ${virt:-yok}"
[[ $(hostname -s) == "$KONUK" ]] || fail "Sunucu adı '$KONUK' olmalı, bulunan: $(hostname -s)" "sudo hostnamectl set-hostname $KONUK, sonra yeniden başlat"
ok "Konuk: $PRETTY_NAME, Hyper-V, sunucu adı $KONUK"

# 3) Paketler ve çekirdek modülleri
eksik=()
for c in "${KOMUTLAR[@]}"; do command -v "$c" >/dev/null || eksik+=("$c"); done
(( ${#eksik[@]} == 0 )) || fail "Eksik komutlar: ${eksik[*]}" "sudo apt update && sudo apt install -y ${PAKETLER[*]}"
fio --version | grep -q '^fio-' || fail "fio çalışmıyor." "sudo apt install --reinstall fio"
for m in loop raid0 raid1 raid456 raid10 dm_mod dm_snapshot; do
    modprobe "$m" 2>/dev/null || fail "Çekirdek modülü yüklenemedi: $m" "sudo apt install -y linux-modules-extra-\$(uname -r) && sudo reboot"
done
ok "Paketler: $(fio --version), $(mdadm --version 2>&1 | head -n1)"

# 4) Disk kimlikleri (salt okunur: lsblk + wipefs --json)
disk_durumu=$(python3 - <<'PY'
import sys
sys.path.insert(0, "lab")
import katalog
try:
    disks = katalog.inventory()
except Exception as error:
    print(f"HATA {error}")
    raise SystemExit(0)
for device, label, ready in disks:
    print(device, label, "hazir" if ready else "bos")
PY
)
if [[ $disk_durumu == HATA* ]]; then
    fail "Disk kimliği doğrulanamadı: ${disk_durumu#HATA }" "VM_ADIMLARI.md 1. adım: 24 GiB sistem diski SCSI 0 LUN 0, dört lab VHDX'i LUN 10-13'te ve doğru boyutta olmalı. lsblk -b -o NAME,SIZE,HCTL,MODEL çıktısını kontrol et."
fi
printf '%s\n' "$disk_durumu" | sed 's/^/          /'
ilk=()
if grep -q ' bos$' <<<"$disk_durumu"; then
    grep -q ' hazir$' <<<"$disk_durumu" && fail "Disklerin bir kısmı biçimli, bir kısmı boş." "Karışık durumda betik durur; lsblk -f çıktısını paylaş."
    ilk=(--initialize)
    ok "Dört lab diski doğru ve boş; ilk çalıştırmada yalnızca bunlara ext4 kurulacak."
else
    ok "Dört lab diski doğru ve daha önce hazırlanmış."
fi

if (( kontrol_only )); then
    ok "Ön kontroller tamam. Deney için: sudo bash katalog-calistir.sh"
    exit 0
fi

# 5) Deneyler
damga=$(date +%Y%m%d-%H%M%S)
konsol=$(mktemp -d /var/tmp/depolab-calistir.XXXXXXXX)
trap 'rm -rf -- "$konsol"' EXIT
dizinler=()
durum=0

if (( ! olc_atla )); then
    echo "== olc.sh (RAID 0/1/5 + LVM genişletme serisinin uçtan uca doğrulaması) =="
    set +e
    bash olc.sh 2>&1 | tee "$konsol/olc.txt"
    olc_durum=${PIPESTATUS[0]}
    set -e
    d=$(sed -nE 's/^EVIDENCE=(\/var\/tmp\/depolab-evidence\.[[:alnum:]]{8})$/\1/p' "$konsol/olc.txt" | tail -n1)
    [[ -n $d ]] && { cp -- "$konsol/olc.txt" "$d/calistir-konsol.txt"; dizinler+=("$d"); }
    if (( olc_durum != 0 )); then
        durum=1
        echo "[ HATA  ] olc.sh başarısız (çıkış $olc_durum). Katalog serisine geçilmiyor; kayıtlar arşive konuyor." >&2
    else
        ok "olc.sh tamamlandı: $d"
    fi
fi

if (( durum == 0 )); then
    echo "== lab/katalog.py (fio, RAID 10, arıza + rebuild, LVM snapshot; 5 tekrar) =="
    set +e
    python3 lab/katalog.py "${ilk[@]}" 2>&1 | tee "$konsol/katalog.txt"
    kat_durum=${PIPESTATUS[0]}
    set -e
    d=$(sed -nE 's/^EVIDENCE=(\/var\/tmp\/bmu003-evidence\.[[:alnum:]_]{8})$/\1/p' "$konsol/katalog.txt" | tail -n1)
    [[ -n $d ]] && { cp -- "$konsol/katalog.txt" "$d/calistir-konsol.txt"; dizinler+=("$d"); }
    if (( kat_durum != 0 )); then
        durum=1
        echo "[ HATA  ] lab/katalog.py başarısız (çıkış $kat_durum). Kısmi kayıtlar arşive konuyor." >&2
    else
        ok "Katalog serisi tamamlandı: $d"
    fi
fi

# 6) Kanıt arşivi
(( ${#dizinler[@]} )) || fail "Arşivlenecek EVIDENCE dizini oluşmadı."
ev=$(getent passwd "$kullanici" | cut -d: -f6)
ek=$([[ $durum == 0 ]] && echo "" || echo "-HATALI")
arsiv="$ev/depolab-kanit-$damga$ek.tar.gz"
tar -C /var/tmp -czf "$arsiv" "${dizinler[@]##*/}"
chown "$kullanici": "$arsiv"
( cd "$ev" && sha256sum "${arsiv##*/}" > "${arsiv##*/}.sha256" && chown "$kullanici": "${arsiv##*/}.sha256" )
echo
echo "ARSIV=$arsiv"
cat "$arsiv.sha256"
if (( durum == 0 )); then
    ok "Bitti. Bu arşivi Windows'a kopyala ve VM_ADIMLARI.md 9. adımı uygula."
else
    echo "[ HATA  ] Seri tamamlanmadı. Arşiv yalnızca hata incelemesi içindir, sonuç olarak kullanılmaz." >&2
fi
exit "$durum"
