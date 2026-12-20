# Yedi Dakikalık Sunum

Teslim ZIP’ini çıkardıktan sonra `1-Kod/BASLAT.bat` ile Flask’ı aç. GitHub kopyasında `BASLAT.bat` depo kökündedir. Çevrimdışı HTML ve PDF raporu sırasıyla `1-Kod/DEMO_YEDEK/` ve `2-Rapor/` içindedir.

| Süre | Ekran | Konuşma |
|---|---|---|
| 00:00–00:30 | Slayt 1 | Projenin amacını ve tek üye kaybı deneyini tanıt. |
| 00:30–01:15 | Slayt 2 | Tarayıcı modelini ve Hyper-V konuğundaki disk düzenini göster. |
| 01:15–01:45 | Slayt 3 | Dört RAID seviyesinde bir üye kaybının sonucunu karşılaştır. |
| 01:45–02:05 | Slayt 4 | LV ve ext4 genişletme ölçümlerini açıkla. |
| 02:05–02:45 | Slayt 5 | Özgün 20 deneyin duvar saati ve CPU ölçümlerini özetle. |
| 02:45–04:00 | Slayt 6 ve tarayıcı | RAID 5 eşliğini, RAID 10 aynalarını ve LVM genişletmeyi göster. |
| 04:00–04:40 | Slayt 7 | Sağlıklı RAID 10 okumasını yeniden kurma sırasındaki okumayla karşılaştır. |
| 04:40–05:20 | Slayt 8 | IOPS grafiğini ve fio sırasında ilerleyen yeniden kurma sayaçlarını göster. |
| 05:20–06:00 | Slayt 9 | Gecikmeyi ve snapshot açık ve kapalıyken yazma ölçümlerini karşılaştır. |
| 06:00–07:00 | Kapanış ve sorular | Beş tekrarı ve sanal makine koşullarının ölçümlere etkisini özetle. |

Canlı demo uzarsa paket içindeki `2-Rapor/Deney-Kanitlari` klasöründen `RAID0_1.txt`, `RAID5_1.txt`, `LVM_1.txt` ve `olcumler.png` dosyalarını aç. Bunlar önceden kaydedilmiş gerçek Ubuntu çıktılarıdır.

Katalog sorularında [fio grafiğini](sonuclar/fio-mib_s.png) aç. RAID 10’da bir üyenin çıkarıldığını, fio sırasında yeni üyenin yeniden kurulduğunu ve deneme sonunda verinin okunduğunu göster. LVM snapshot birleştirmesinde eski bloğun kaynağa döndüğü kaydı aç. [Katalog kanıtları](kanit/depolab-kanit-20261220-090037).
