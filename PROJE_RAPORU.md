# Proje Raporu — RAID ve LVM Laboratuvarı

## Amaç ve mimari

RAID, birden fazla blok aygıtına veriyi performans veya arıza toleransı amacıyla dağıtır. LVM, fiziksel depolamayı bir havuzda birleştirip mantıksal blok aygıtlarına alan tahsis eder. Yerel Flask uygulaması örnek blokları JavaScript ile gösterir. Ubuntu terminalindeki betikler çekirdeğin md ve device-mapper katmanlarını kullanır.

## RAID

| Seviye | Düzen | Modelde kapasite | Bir üye kaybı |
|---|---|---:|---|
| 0 | 2 disk, şeritleme | 2 × 128 = 256 MiB | Dizi açılamaz |
| 1 | 2 disk, aynalama | 1 × 128 = 128 MiB | Kalan kopya okunur |
| 5 | 3 disk, dağıtılmış eşlik | (3 − 1) × 128 = 256 MiB | Kayıp veri kalan bloklardan elde edilir |

MiB, 1.048.576 bayttır. Kapasiteler eşit boyutlu laboratuvar üyeleriyle hesaplanır. Gerçek md aygıtında metadata, veri başlangıç konumu ve hizalama alanı vardır. Dosya sisteminin kullanılabilir alanı ayrıca ext4 yapılarından etkilenir. RAID 5’te P = A XOR B ise A = P XOR B. Web şeması örnek yerleşimi gösterir.

Linux deneyinde her çalıştırma yeni imajlar açar, md aygıtını ölçer ve ext4’e örnek dosya yazar. RAID 0’da bir loop ayrılır ve kalan üyeyle dizi başlatılmaya çalışılır. RAID 1 ve RAID 5’te başlangıç eşitlemesi beklenir, bir üye mdadm ile arızalı işaretlenir ve çıkarılır. Yeniden bağlanan dosya sistemindeki dosya `cmp` ile karşılaştırılır.

## LVM

İki adet 128 MiB imaj → iki PV → bir VG → `veri` LV → ext4. LV ilk aşamada 64 MiB (67.108.864 bayt) olarak açılır. `lvextend` onu 128 MiB’ye (134.217.728 bayt) çıkarır. `resize2fs` bağlı ext4’ü büyütür. Betik LV boyutunu `blockdev` ile, ext4 toplam boyutunu `df` ile önce ve sonra alır. Son aşamada dosyayı yeniden bağlanan dosya sisteminden okuyup karşılaştırır. PV metadata ve extent hizalaması nedeniyle gerçek VG kapasitesi modeldeki 256 MiB’den düşük olabilir.

## Doğrulama

Ubuntu Server 24.04.5 LTS, Hyper-V üzerinde autoinstall ile kuruldu. Yirmi oturumun tamamı beklenen sonuç, çıkış kodu 0 ve temizleme doğrulamasıyla tamamlandı.

Özgün 20 oturumu eski VM’de kurulu ayrıcalıklı çalıştırıcı yürüttü. Güncel olc.sh betiği yeni VM’de ayrıca uçtan uca doğrulandı. İki serinin ham kayıtları korunuyor ve bu tablonun dayanağı özgün seridir.

| Koşul | n | Kapasite ort. ± SS (bayt) | Süre ort. ± SS (s) |
|---|---:|---:|---:|
| RAID 0 | 5 | 266338304 ± 0 | 0.316 ± 0.038 |
| RAID 1 | 5 | 133169152 ± 0 | 1.506 ± 0.046 |
| RAID 5 | 5 | 266338304 ± 0 | 1.674 ± 0.060 |
| LVM | 5 | 134217728 ± 0 | 0.602 ± 0.015 |

Katalog 003, Dosya Sistemi / Depolama, 3 yıldız, H12–H13. Grup ve kesin teslim/sunum tarihleri teyit bekliyor. [Katalog deney planı](KATALOG_003.md)

Tablodaki süreler özgün deneylerin duvar saati ölçümleridir. [Özgün ham CSV](sonuclar/ham-olcumler.csv) ve [ölçüm grafiği](sonuclar/olcumler.png) ayrı fio serisinden önce elde edildi.

Bu oturumda Node.js model testi, Flask sayfa ve statik dosya istekleri, Bash ve Python sözdizimi kontrolleri geçti.

## Katalog 003 sonuçları

Yeni Ubuntu 24.04.5 Hyper-V konuğunda koşul başına beş tekrar ile 80 fio ölçümü tamamlandı. Her iş 128 KiB blok, kuyruk derinliği 8, doğrudan G/Ç ve sekiz saniye kullandı. Canlı yeniden kurma sırasında çekirdek ilerleme sayaçları kaydedildi. RAID 1, 5 ve 10’da ölçüm boyunca ilerleme, yeniden kurma sonrasında ise veri bütünlüğü doğrulandı. Beş snapshot birleştirmesinde eski blok kaynağa döndü.

| Koşul | Yön | Referans (MiB/s) | Etkin koşul (MiB/s) | Değişim |
|---|---|---:|---:|---:|
| RAID 1 | Okuma | 3086,5 | 3330,1 | +7,9% |
| RAID 1 | Yazma | 262,9 | 266,4 | +1,3% |
| RAID 5 | Okuma | 4353,8 | 1093,2 | -74,9% |
| RAID 5 | Yazma | 272,4 | 308,9 | +13,4% |
| RAID 10 | Okuma | 4887,9 | 4599,3 | -5,9% |
| RAID 10 | Yazma | 224,9 | 312,0 | +38,7% |
| LVM snapshot | Yazma | 505,9 | 278,3 | -45,0% |

RAID satırlarında sağlıklı dizi ile etkin yeniden kurma, LVM satırında snapshot kapalı ve açık yazma karşılaştırılır. Sonuçlar bu sanal makine, VHDX ve kısa sıralı iş yükü için geçerlidir.

[Ham fio CSV](sonuclar/fio-ham.csv), [özet tablo](sonuclar/fio-ozet.md), [MiB/s](sonuclar/fio-mib_s.png), [IOPS](sonuclar/fio-iops.png) ve [gecikme](sonuclar/fio-mean_latency_us.png). [SHA-256 ve kaynak kanıtı](kanit/depolab-kanit-20261220-090037/ARSIV.sha256).
