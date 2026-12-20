# Beş Dakikalık Canlı Demo

Flask’ı `BASLAT.bat` ile aç. Yanında çevrimdışı HTML ve PDF raporunu hazır tut.

| Süre | Ekran | Konuşma |
|---|---|---|
| 00:00–00:25 | Ana sayfa ve mimari şeması | Tarayıcı blok düzenini açıklıyor. Gerçek depolama deneyinde Ubuntu, Linux md ve device mapper kullanıyor. |
| 00:25–01:00 | RAID 0, arıza ve sıfırlama | Bloklar iki diske şeritleniyor. Üye kaybında şeritlerin bir bölümü eksik kalıyor. |
| 01:00–01:40 | RAID 1 ve arıza | Aynı blok iki üyede. Tek üye kaldığında kopyadan okuyoruz. |
| 01:40–02:25 | RAID 5, yer değiştiren P blokları ve arıza | Üç üyede eşlik dönüşümlü. Örnekte 6 XOR 3 işlemi kayıp bloğun 5 olduğunu gösteriyor. |
| 02:25–03:05 | LVM genişletme ve sıfırlama | İki PV’den VG oluşuyor. LV büyüyünce VG’nin boş alanı azalıyor. |
| 03:05–04:20 | Tablo 1 ve gerçek terminal kayıtları | RAID 0’ın eksik üyeyle başlatma denemesini, RAID 1/5’te dosya karşılaştırmasını ve LVM’nin önce/sonra değerlerini göster. |
| 04:20–05:00 | Ölçüm grafiği ve kapanış | Geçen süre ve konuğun etkin CPU süresi için beş tekrarı, ortalamayı ve örnek standart sapmayı açıkla. Sanal ortam ve küçük imajlar sürenin yorumunu sınırlar. |

Canlı deney uzarsa `TESLIM/2-Rapor/Deney-Kanitlari` klasöründe `RAID0_1.txt`, `RAID5_1.txt`, `LVM_1.txt` ve `olcumler.png` dosyalarını aç. Bunların önceden kaydedilmiş gerçek Ubuntu çıktıları olduğunu belirt.

Katalog sorularında [fio grafiğini](sonuclar/fio-mib_s.png) aç. RAID 10’da bir üyenin çıkarıldığını, fio sırasında yeni üyenin yeniden kurulduğunu ve deneme sonunda verinin okunduğunu göster. LVM snapshot birleştirmesinde eski bloğun kaynağa döndüğü kaydı aç. [Katalog kanıtları](kanit/depolab-kanit-20261220-090037).
