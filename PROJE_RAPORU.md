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

Bu 20 oturum VM’ye önceden kurulan ayrıcalıklı çalıştırıcıyla yürütüldü. Güncel `olc.sh` Ubuntu’da sözdizimi kontrolünden geçti ve düzeltilen ayrıştırıcı 20 özgün kayıtla sınandı. SSH hesabının sudo yetkisi eski çalıştırıcıyla sınırlı olduğundan güncel `olc.sh` ile ayrıcalıklı uçtan uca doğrulama bekliyor.

| Koşul | n | Kapasite ort. ± SS (bayt) | Süre ort. ± SS (s) |
|---|---:|---:|---:|
| RAID 0 | 5 | 266338304 ± 0 | 0.316 ± 0.038 |
| RAID 1 | 5 | 133169152 ± 0 | 1.506 ± 0.046 |
| RAID 5 | 5 | 266338304 ± 0 | 1.674 ± 0.060 |
| LVM | 5 | 134217728 ± 0 | 0.602 ± 0.015 |

Katalog 003, Dosya Sistemi / Depolama, 3 yıldız, H12–H13. Grup ve kesin teslim/sunum tarihleri teyit bekliyor. [Katalog deney planı](KATALOG_003.md)

Tablodaki süreler deneyin duvar saati süreleridir. fio sıralı okuma ve yazma hızı, IOPS ve gecikme ölçümleri için ayrı sonuçlar gerekir. RAID 10, etkin yeniden kurma ve LVM snapshot geri yükleme de Ubuntu yönetici erişiminden sonra doğrulanacaktır. Özgün sonuçlar [ham CSV](sonuclar/ham-olcumler.csv) ve [ölçüm grafiğinde](sonuclar/olcumler.png) bulunur.

Bu oturumda Node.js model testi, Flask sayfa ve statik dosya istekleri, Bash ve Python sözdizimi kontrolleri geçti.
