# Kurulum

## Windows ve çevrimdışı hazırlık

Python 3.10 veya üstü ile [README.md](README.md) adımlarını uygula. İlk kurulum için internet bağlantısı veya önceden indirilmiş Python paketleri gerekir. Demo bilgisayarıyla aynı Python sürümü ve mimarisine sahip bir Windows sisteminde aşağıdaki indirme komutunu çalıştır.

```powershell
python -m pip download --only-binary=:all: -r requirements.txt -d wheels
```

`wheels` klasörünü projeyle birlikte hedef bilgisayara kopyala. Orada sanal ortamı oluşturup paketleri yerelden kur.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-index --find-links wheels -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

## Ubuntu sanal makinesi

Windows 11 Pro’da Hyper-V kullanıyorsan VM’yi [Hyper-V kurulum kılavuzu](HYPERV_KURULUM.md) ile hazırla, ardından aşağıdaki 3. adımdan devam et.

1. Windows’a VirtualBox ve Ubuntu 24.04 LTS ISO kurulumu için gereken dosyaları getir. Yeni bir VM’ye 2 işlemci, 4 GiB RAM ve yaklaşık 25 GiB sanal disk ayır.
2. ISO’dan aç ve Ubuntu’yu VM’nin kendi sanal diskine kur. VM’ye fiziksel disk eşleme veya USB depolama aktarımı tanımlama.
3. Ubuntu içinde terminalde paketleri kur. Bu adımı demo öncesinde yap.

   ```bash
   sudo apt update
   sudo apt install mdadm lvm2 e2fsprogs util-linux
   sudo modprobe loop
   sudo modprobe raid0
   sudo modprobe raid1
   sudo modprobe raid456
   sudo modprobe dm_mod
   ```

4. Proje dosyalarını (Windows `.venv` hariç) bir paylaşım klasörü veya arşivle VM’ye taşı. Dosyaları Ubuntu’nun kendi ev dizinindeki normal bir klasöre kopyala. Orada `cd ~/raid-lvm-laboratuvari` ile aç.
5. [README.md](README.md) içindeki dört komutu çalıştır ve sonucu kontrol et. Bash dosyaları LF biçimindedir. Bir editör değiştirdiyse çalıştırmadan önce LF olarak kaydet.

## Linux desteği ve deney kaydı

Ubuntu terminalinde `command -v mdadm lvm losetup mkfs.ext4 resize2fs`, `ls -l /dev/loop-control /dev/mapper/control` ve `grep -w ext4 /proc/filesystems` ile ön kontrol yap. Kurulum ve sudo gerektiren deneyler için önceden kullanıcı onayı al.

```bash
set -o pipefail
mkdir -p gercek-ciktilar
sudo bash lab/raid.sh 0 2>&1 | tee gercek-ciktilar/raid0.txt
sudo bash lab/raid.sh 1 2>&1 | tee gercek-ciktilar/raid1.txt
sudo bash lab/raid.sh 5 2>&1 | tee gercek-ciktilar/raid5.txt
sudo bash lab/lvm.sh 2>&1 | tee gercek-ciktilar/lvm.txt
```

Bu proje Ubuntu Server 24.04.5 LTS kurulu `DepoLab-Ubuntu` Hyper-V konuğunda doğrulandı. Dört koşulu beşer kez çalıştıran ölçüm komutu `sudo bash olc.sh` olarak kullanılabilir. [Ölçümü yeniden üretme](DENEYI_YENIDEN_URET.md)

## Yetki ve temizleme

Flask için yönetici yetkisi gerekmez. Loop oluşturma, RAID, device-mapper ve dosya sistemi bağlama işlemleri Ubuntu’da `sudo` gerektirir. Linux betikleri aygıt yolu almaz. Her oturumda `/var/tmp/depolab.*` altında yeni imaj, rastgele dizi/VG adı ve özel bağlama noktası oluşturulur. LVM komutları `--devices` ile bu loop aygıtlarıyla sınırlandırılır.

Çıkışta bağlama kaldırılır, dizi durdurulur veya LV pasifleştirilir, loop bağlantılarına son verilir ve imajlar silinir. Kesinti sonrası ilgili oturumun yazdığı dizinle `cleanup.sh` çalıştır. “Target is busy” alırsan o dosya sistemini kullanan terminal veya uygulamayı kapatıp tekrar dene. Başka aygıtları durdurmak için genel tarama komutları kullanma.

- [Ubuntu 24.04 mdadm kılavuzu](https://manpages.ubuntu.com/manpages/noble/man8/mdadm.8.html)
- [Ubuntu 24.04 lvextend kılavuzu](https://manpages.ubuntu.com/manpages/noble/man8/lvextend.8.html)

