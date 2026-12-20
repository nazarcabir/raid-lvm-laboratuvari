# Katalog 003 deney düzeni

**RAID ve LVM Laboratuvarı** · Dosya Sistemi / Depolama · 3 yıldız · H12–H13

## Disk kimlikleri ve yetki

Disk düzeni önceki DepoLab-Ubuntu konuğunda ve yeni DepoLab-Ubuntu-Yeni konuğunda doğrulandı. Yeni konuk dört bağımsız Submission-Lab VHDX aygıtıyla çalıştı. Betik 24 GiB sistem diskini ve SCSI 10–13 yuvalarındaki aşağıdaki laboratuvar disklerini doğrular.

| VHDX | Ubuntu HCTL | Bayt | Deney dosya sistemi etiketi |
|---|---|---:|---|
| BMU1301-Lab-1 | 0:0:0:10 | 2214592512 | BMU003LAB1 |
| BMU1301-Lab-2 | 0:0:0:11 | 2281701376 | BMU003LAB2 |
| BMU1301-Lab-3 | 0:0:0:12 | 2348810240 | BMU003LAB3 |
| BMU1301-Lab-4 | 0:0:0:13 | 2415919104 | BMU003LAB4 |

Diskler ilk kurulum sonunda imzasızdı. Deney betiği Hyper-V’yi, konuk adını, kök diski, toplam disk sayısını, dört HCTL ve boyut çiftini, disk kullanımını ve imzalarını kontrol eder. `--initialize` yalnızca bu kontrollerden geçen boş laboratuvar disklerinde ext4 oluşturur. RAID ve LVM işlemleri, laboratuvar dosya sistemlerinde deney için oluşturulan loop imajları üzerinde yürür. RAID 10’da dört üye dört ayrı VHDX üzerinde, yeni yedek üyenin imajı çıkarılan üyenin VHDX’i üzerinde bulunur.

Yetkili Ubuntu terminalinde ilk kurulum ve ölçüm:

```bash
sudo apt update
sudo apt install fio mdadm lvm2 e2fsprogs util-linux python3
sudo python3 lab/katalog.py --initialize
```

İzleyen denemelerde `--initialize` vermeden `sudo python3 lab/katalog.py` çalıştır. `EVIDENCE` dizininin tamamını yetkili hesapla kopyala. Katalog betiği önceki `olc.sh` serisinden ayrı çalışır. `sudo bash lab/raid.sh 10 --rebuild` komutu dört imajla RAID 10’un temel davranışını incelemek için kullanılabilir.

## Ölçüm ve doğrulama

fio işi her koşulda 128 MiB adres alanı, 128 KiB blok, `libaio`, doğrudan G/Ç, kuyruk derinliği 8, tek iş ve sekiz saniye kullanır. Koşullar beş kez yeni imajlarla yürür. Başlangıç kapasitesi ve `mdadm --detail` kaydedilir. RAID 1/5/10’da üye canlı arızalı işaretlenir, kaldırılır, bilinen veri ayrı bir ofsetten okunur ve yeni üye eklenir. RAID 0’ın eksik üyeyle başlatılamaması önceki gerçek kayıtta gösterilmiştir.

Yeniden kurma hızı ölçüm pencerelerinde yalnızca ilgili md dizisinde 8192 KiB/s ile sınırlandırılır. fio öncesinde, sırasında ve sonrasında `recover` durumu doğrulanır. Test çalışan dizinin canlı ilerlemesini `/proc/mdstat` üzerinden 250 ms aralıklarla örnekler. Kurtarma ölçüm penceresini kapsamazsa veya örnekler ilerleme göstermezse seri hata verir. Sınır kaldırıldıktan sonra tam kurulum ve veri bütünlüğü yeniden doğrulanır.

LVM karşılaştırmasında aynı origin LV üzerinde aynı yazma işi kullanılır. 128 MiB fio alanı ve küçük doğrulama bloğu 256 MiB snapshot COW ayrımına sığar. Baseline ve snapshot sırası dönüşümlüdür. Kaynağa yeni veri yazılıp snapshot’tan eski veri okunur ve COW doluluğu kontrol edilir. Betik `lvconvert --merge` ile snapshot’ı birleştirir, birleşmenin tamamlandığını ve origin üzerinde eski bloğun geri geldiğini doğrular. Beş Ubuntu tekrarında eski blok doğrulandı.

Tam seri elde edildiğinde `python tools/katalog-analizi.py <kanıt-dizini> <grafik-dizini>` çalıştır. Analiz fio JSON’dan MiB/s, IOPS ve ortalama gecikmeyi çıkarır. Örnek standart sapma ile yüzde değişimi hesaplar. Negatif aktarım hızı değişimi performans düşüşünü, pozitif gecikme değişimi gecikme artışını gösterir. Analiz grafikleri için Matplotlib gerekir.

## Doğrulama durumu

Dört disk ve sudo yetkisi ön kontrolden geçti. Katalog serisi beş turda tamamlandı. RAID 1/5/10 için etkin yeniden kurma sırasında okuma ve yazma örnekleri, LVM için snapshot birleştirme kanıtı kaydedildi. [fio özeti](sonuclar/fio-ozet.md) ve [kanıt arşivi özeti](kanit/depolab-kanit-20261220-090037/ARSIV.sha256).

| Görev | Kanıt |
|---|---|
| RAID 0/1/5 kapasitesi ve üye arızası | [Özgün 20 deney](sonuclar/ham-olcumler.csv) ve teslim paketindeki `2-Rapor/Deney-Kanitlari` terminal kayıtları. RAID 0 eksik üyeyle başlamadı. RAID 1/5’te dosya karşılaştırması geçti. |
| RAID 10, canlı üye çıkarma ve veri bütünlüğü | [RAID 10 terminal izi](kanit/depolab-kanit-20261220-090037/bmu003-evidence.2s3cm_rk/raid10-1.txt). Dört üye, tek üye arızası, yeniden kurma ve son blok karşılaştırması kaydedildi. |
| Dört disk ve sistem diskinin ayrımı | [Başlangıç](kanit/depolab-kanit-20261220-090037/bmu003-evidence.2s3cm_rk/inventory.txt) ve [temizleme sonrası envanter](kanit/depolab-kanit-20261220-090037/bmu003-evidence.2s3cm_rk/inventory-after.txt). |
| RAID 0/1/5/10 fio ve etkin yeniden kurma | [80 fio ölçümü](sonuclar/fio-ham.csv) ve [ham terminal/JSON kayıtları](kanit/depolab-kanit-20261220-090037/bmu003-evidence.2s3cm_rk). Yeniden kurma sırasında RAID 1/5/10 için toplam 30 okuma/yazma penceresinde ilerleme kaydedildi. |
| LVM genişletme | [Özgün ham ölçümler](sonuclar/ham-olcumler.csv) ve [LV/ext4 grafiği](sonuclar/lvm-buyume.png). |
| Snapshot maliyeti ve geri yükleme | [Snapshot terminal izi](kanit/depolab-kanit-20261220-090037/bmu003-evidence.2s3cm_rk/snap-1.txt) ve [beşer baz/COW ölçümü](sonuclar/fio-ozet.md). |
| XOR ve eşlik demonstrasyonu | [JavaScript model testi](tests/model.test.js) ve [yerel demo](DEMO_YEDEK/SIMULASYON.html). Gerçek RAID 5 kanıtı tek üye kaybı sonrası erişimi ve veri bütünlüğünü gösterir. |

Özgün RAID testlerinin üyeleri 128 MiB, fio kataloğundaki RAID üyeleri 512 MiB’dir. Özgün kapasite değerleri ile katalog kapasite değerlerini aynı üye boyutuna ait bir karşılaştırma olarak okumayın.

- [mdadm](https://manpages.ubuntu.com/manpages/noble/man8/mdadm.8.html)
- [LVM snapshot](https://manpages.ubuntu.com/manpages/noble/man8/lvcreate.8.html)
- [fio](https://fio.readthedocs.io/en/master/fio_doc.html)
