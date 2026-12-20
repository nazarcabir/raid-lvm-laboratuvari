# VM adımları: kalan gerçek deneyler

Bu rehber teslim listesindeki 1–12. maddeleri sırayla kapatır. 1–8. maddeler `DepoLab-Ubuntu-Yeni` Hyper-V konuğunda yönetici yetkisiyle yapılır. 9 ve 12. maddeler tek komutla Windows’ta çalışır. RAID 0, RAID 1, RAID 5 ve LVM genişletme için mevcut 20 kayıt yeniden yapılmaz. `sonuclar/ham-olcumler.csv` olduğu gibi kalır.

Toplam süre: VM hazırsa ön kontrol 1 dakika, `olc.sh` birkaç dakika, katalog serisi yaklaşık 25–35 dakika.

| Madde | Nerede | Komut |
|---|---|---|
| 1 VM kurulumu | Windows PowerShell (yönetici) | Adım 1 |
| 2 depolab hesabı ve sudo | Ubuntu | Adım 2 |
| 3–8 olc.sh, fio, RAID 10, arıza + rebuild, snapshot, kayıtlar | Ubuntu | `sudo bash katalog-calistir.sh` |
| 9 CSV ve grafikler | Windows | `python tools/teslim-hazirla.py <arşiv>` |
| 10 Word, PDF, PowerPoint | Windows, elle | Adım 6 |
| 11 GitHub | Windows | Adım 7 |
| 12 Nihai ZIP | Windows | `python tools/teslim-hazirla.py --sadece-zip` |

## Adım 1 · VM ve diskler (madde 1)

VM yoksa PowerShell’i **yönetici olarak** aç. `$iso` yolunu kendi Ubuntu 24.04 Server ISO dosyanla değiştir.

```powershell
$vm  = "DepoLab-Ubuntu-Yeni"
$dir = "C:\Hyper-V\$vm"
$iso = "C:\ISO\ubuntu-24.04.5-live-server-amd64.iso"
New-Item -ItemType Directory -Force $dir | Out-Null
New-VM -Name $vm -Generation 2 -MemoryStartupBytes 3GB -SwitchName "Default Switch" `
       -NewVHDPath "$dir\sistem.vhdx" -NewVHDSizeBytes 24GB
Set-VMProcessor -VMName $vm -Count 2
Set-VMMemory -VMName $vm -DynamicMemoryEnabled $false
Set-VMFirmware -VMName $vm -SecureBootTemplate MicrosoftUEFICertificateAuthority
Add-VMDvdDrive -VMName $vm -Path $iso
Set-VMFirmware -VMName $vm -FirstBootDevice (Get-VMDvdDrive -VMName $vm)
Start-VM $vm; vmconnect localhost $vm
```

Kurulum ekranlarını [HYPERV_KURULUM.md](HYPERV_KURULUM.md) 2. bölümdeki gibi geç. İki ayar önemli:

- Sunucu adı (server name): `depolab-ubuntu`. Deney betiği başka adda durur.
- Kullanıcı adı: `depolab`. OpenSSH server kutusunu işaretle.
- Kurucuda yalnızca bu VM için ayrılan sistem diskini seç. Betik doğrudan ext4 kök bölümü beklediğinden sistem diski için LVM seçeneğini kapat.

Kurulum bitip VM yeniden açıldıktan sonra **VM’yi kapat** ve dört laboratuvar diskini ekle. Diskler kurulumdan sonra eklenir, böylece kurulum yanlış diski seçemez.

```powershell
$vm  = "DepoLab-Ubuntu-Yeni"
$dir = "C:\Hyper-V\$vm"
Stop-VM $vm
Get-VMDvdDrive -VMName $vm | Set-VMDvdDrive -Path $null
$diskler = @{1 = 2214592512; 2 = 2281701376; 3 = 2348810240; 4 = 2415919104}
foreach ($i in 1..4) {
    $yol = "$dir\BMU1301-Lab-$i.vhdx"
    New-VHD -Path $yol -SizeBytes $diskler[$i] -Dynamic | Out-Null
    Add-VMHardDiskDrive -VMName $vm -ControllerType SCSI -ControllerNumber 0 -ControllerLocation (9 + $i) -Path $yol
}
Get-VMHardDiskDrive -VMName $vm | Format-Table ControllerLocation, Path
Start-VM $vm
```

**Beklenen:** tabloda konum 0 `sistem.vhdx`, konum 10–13 `BMU1301-Lab-1…4.vhdx`.

VM zaten kuruluysa ve diskler takılıysa yalnızca son tabloyu kontrol et.

## Adım 2 · depolab hesabı ve sudo (madde 2)

Ubuntu’da `depolab` ile oturum aç.

```bash
hostname -s
id depolab
sudo -v && echo "sudo tamam"
```

**Beklenen:** `depolab-ubuntu`, `id` çıktısında `27(sudo)`, ardından `sudo tamam`.

| Sorun | Çözüm |
|---|---|
| `id: 'depolab': no such user` | Kurulumdaki hesapla gir: `sudo adduser depolab && sudo usermod -aG sudo depolab`, sonra `depolab` ile yeniden gir |
| `sudo` grubunda değil | `sudo usermod -aG sudo depolab`, oturumu kapatıp aç |
| Sunucu adı farklı | `sudo hostnamectl set-hostname depolab-ubuntu && sudo reboot` |

## Adım 3 · Proje ve paketler

Projeyi VM’de `depolab` hesabının ev dizinine al. İki yoldan biri yeterli.

```bash
# A) Bu rehberdeki dosyalar (katalog-calistir.sh, VM_ADIMLARI.md, tools/teslim-hazirla.py) depoya eklendiyse
sudo apt update && sudo apt install -y git
git clone https://github.com/nazarcabir/raid-lvm-laboratuvari.git ~/raid-lvm-laboratuvari
```

```powershell
# B) Windows'tan kopyala (PowerShell, proje klasörünün bir üstünde). IP'yi Ubuntu'da `hostname -I` verir.
scp -r .\raid-lvm-laboratuvari depolab@<VM-IP>:~/
```

Paketler:

```bash
cd ~/raid-lvm-laboratuvari
sudo apt update
sudo apt install -y fio mdadm lvm2 e2fsprogs util-linux python3 time
```

`.sh` dosyaları LF satır sonuyla gelmeli. `bash: $'\r': command not found` görürsen: `sudo apt install -y dos2unix && dos2unix *.sh lab/*.sh tools/*.sh`.

## Adım 4 · Ön kontrol (diske yazmaz)

```bash
sudo bash katalog-calistir.sh --kontrol
```

**Beklenen** (sürüm numaraları farklı olabilir):

```
[ TAMAM ] Hesap: depolab var, sudo grubunda; çalıştıran: depolab
[ TAMAM ] Konuk: Ubuntu 24.04.x LTS, Hyper-V, sunucu adı depolab-ubuntu
[ TAMAM ] Paketler: fio-3.36, mdadm - v4.3 ...
          /dev/sdb BMU003LAB1 bos
          ...
[ TAMAM ] Dört lab diski doğru ve boş; ilk çalıştırmada yalnızca bunlara ext4 kurulacak.
[ TAMAM ] Ön kontroller tamam. Deney için: sudo bash katalog-calistir.sh
```

Her `[ HATA ]` satırının altında bir `Çözüm:` satırı vardır. Sık görülenler:

| Hata | Anlamı ve çözüm |
|---|---|
| `Eksik komutlar: fio ...` | Adım 3’teki `apt install` satırını çalıştır |
| `Çekirdek modülü yüklenemedi: raid10` | `sudo apt install -y linux-modules-extra-$(uname -r) && sudo reboot` |
| `Disk kimliği doğrulanamadı: Expected the system disk and exactly four dedicated lab disks` | Disk sayısı 5 değil. Adım 1’deki tabloyu kontrol et, ISO’yu çıkar |
| `Lab disk N identity mismatch` | Diskin boyutu veya konumu yanlış. `lsblk -b -o NAME,SIZE,HCTL,MODEL` çıktısı 0:0:0:10–13 ve tablodaki bayt değerlerini göstermeli |
| `Lab disk N is already in use` / `Unexpected signature` | Konukta bağlama noktalarını ve disk imzalarını, Windows’ta VHDX yolunu ve kimliğini doğrula. Mevcut imzaları incelemek için `sudo wipefs --no-act /dev/sdX` kullan. |
| Disklerin bir kısmı hazır, bir kısmı boş | Katalog betiği beklenen ext4 imzasına ve etikete sahip diskleri korur. Tekrar çalıştırıldığında yalnızca imzasız diskleri hazırlar. |

## Adım 5 · Deneyler (madde 3–8)

```bash
sudo bash katalog-calistir.sh
```

Betik sırayla şunları yapar:

1. Ön kontrolleri tekrarlar.
2. `olc.sh` ile mevcut RAID 0/1/5 + LVM genişletme hattını yönetici yetkisiyle uçtan uca çalıştırır (madde 3). Bu çalıştırma yalnızca doğrulamadır, eski 20 kaydın yerine geçmez.
3. `lab/katalog.py` ile beş tekrar boyunca fio okuma/yazma (madde 4), RAID 10 (madde 5), RAID 1/5/10’da canlı arıza + yeni üyeyle rebuild ve rebuild sırasında fio (madde 6), LVM snapshot, yazma, `lvconvert --merge` ile geri yükleme ve bloğun doğrulanması (madde 7) yapılır. İlk çalıştırmada yalnızca kimliği doğrulanmış boş lab disklerine ext4 kurulur.
4. İki `EVIDENCE` dizinini ev dizinine arşivler (madde 8).

**Beklenen son satırlar:**

```
[ TAMAM ] Katalog serisi tamamlandı: /var/tmp/bmu003-evidence.xxxxxxxx
ARSIV=/home/depolab/depolab-kanit-AAAAAAAA-SSDDSS.tar.gz
<sha256>  depolab-kanit-AAAAAAAA-SSDDSS.tar.gz
[ TAMAM ] Bitti. Bu arşivi Windows'a kopyala ve VM_ADIMLARI.md 9. adımı uygula.
```

`olc.sh` doğrulaması zaten yapıldıysa yalnızca katalog serisi için: `sudo bash katalog-calistir.sh --olc-atla`.

**Hata olursa:** arşiv adı `-HATALI` ile biter ve sonuç olarak kullanılmaz. Terminaldeki son 30 satırı ve arşivi sakla. Sık görülenler:

| Mesaj | Anlamı ve çözüm |
|---|---|
| `Recovery finished during fio` / `Recovery did not overlap fio start` | Rebuild fio penceresinden önce bitti. Konuk çok meşgul değilken tekrar çalıştır |
| `Timed out waiting for expected RAID state` | İlk eşitleme 180 saniyede bitmedi. Windows’ta disk yoğunluğunu azaltıp tekrar dene |
| `Snapshot merge did not complete` | Merge yarıda kaldı. `sudo lvs -a` çıktısını sakla, VM’yi yeniden başlatıp tekrar dene |
| `Image still attached; retained for cleanup` | Temizlik tamamlanmadı. `sudo losetup -l` ve `cat /proc/mdstat` çıktısını sakla, VM’yi yeniden başlat |
| `BlockingIOError` | Başka bir deney çalışıyor. Bitmesini bekle |
| Yeniden başlattıktan sonra `No space left on device` | Katalog diskinin kimliğini, bağlı loop aygıtlarını ve önceki çalıştırmanın kanıt dizinini incele. Önceki çalıştırmadan kalan imajları silmeden önce yedekle. |
| `olc.sh` için `Temizleme eksik` | Satırdaki tam dizinle `sudo bash lab/cleanup.sh /var/tmp/depolab.XXXXXXXX` |

Arşivi Windows’a al (PowerShell, proje klasöründe):

```powershell
scp depolab@<VM-IP>:~/depolab-kanit-*.tar.gz* .
Get-FileHash .\depolab-kanit-*.tar.gz -Algorithm SHA256
```

Görünen özet, VM’de yazan `<sha256>` ile aynı olmalı.

## Adım 6 · Sonuçlar, rapor ve ZIP (madde 9, 10, 12)

Windows’ta proje klasöründe, sanal ortamda:

```powershell
.\.venv\Scripts\python.exe -m pip install matplotlib
.\.venv\Scripts\python.exe tools\teslim-hazirla.py .\depolab-kanit-AAAAAAAA-SSDDSS.tar.gz
```

Bu komut:

- Her denemenin doğrulama satırlarını (veri bütünlüğü, rebuild örtüşmesi, snapshot merge) kontrol eder. Eksik deneme varsa durur.
- `sonuclar/fio-ham.csv`, `fio-ozet.csv`, Word/PowerPoint’e yapıştırılacak `fio-ozet.md` tablosu ve üç fio grafiği yazar (madde 9).
- Ham kayıtları `kanit/<arşiv-adı>/` altına koyar.
- README, PROJE_RAPORU, TESLIM_KONTROL ve KATALOG_003’te güncellenecek “bekliyor” satırlarını dosya:satır olarak listeler.
- Arşivin SHA-256 değerini VM’den kopyalanan yan dosyaya göre doğrular.

Ardından (madde 10):

1. Listelenen satırları gerçek sonuçlara göre düzelt.
2. Word raporuna ve PowerPoint’e `sonuclar/fio-ozet.md` tablosunu ve `sonuclar/fio-*.png` grafiklerini ekle, PDF’i Word’den yeniden dışa aktar.
3. `.docx`, `.pdf` ve `.pptx` dosyalarını `TESLIM/` klasörüne koy.
4. ZIP’i oluşturmak ve CRC ile SHA-256 doğrulamasını çalıştırmak için `.\.venv\Scripts\python.exe tools\teslim-hazirla.py --sadece-zip` komutunu kullan. Aynı adlı bir ZIP varsa önce yedek konuma taşı.

Nihai ZIP için gerçek deney kanıtları, üç fio grafiği ve üç Office teslim biçimi zorunludur.

## Adım 7 · GitHub (madde 11)

```powershell
git add sonuclar kanit README.md PROJE_RAPORU.md TESLIM_KONTROL.md KATALOG_003.md
git commit -m "Katalog 003 gerçek fio, RAID 10, rebuild ve snapshot sonuçlarını ekle"
git push
```

`TESLIM/` ve ZIP `.gitignore` gereği GitHub’a gitmez; ZIP teslim sistemine elle yüklenir.
