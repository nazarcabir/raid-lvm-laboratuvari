# Yedi dakikalık sunum

İlk **4 dakika** anlatım ve canlı demo, son **3 dakika** kırılma testi ve sorular içindir. ZIP’i çıkardıktan sonra `1-Kod/BASLAT.bat` dosyasını aç. Python veya internet yoksa `1-Kod/DEMO_YEDEK/SIMULASYON.html` dosyası doğrudan tarayıcıdan açılır.

| Süre | Ekran | Akış |
|---|---|---|
| 00:00–00:30 | Slayt 1 | Projeyi ve tek disk arızası sorusunu tanıt. |
| 00:30–01:15 | Slayt 2 | Tarayıcı modelini ve gerçek Hyper-V disk düzenini ayır. |
| 01:15–01:45 | Slayt 3 | RAID seviyelerinin tek üye kaybına verdiği sonuçları karşılaştır. Kapasitelerin farklı üye boyutlarıyla ölçüldüğünü belirt. |
| 01:45–02:05 | Slayt 4 | LV ve ext4 genişletme ile doğrulanmış snapshot geri yüklemesini anlat. |
| 02:05–02:45 | Slayt 5 | 20 deneyin ortalama ve örnek standart sapmasını göster. |
| 02:45–04:00 | Slayt 6 ve tarayıcı | RAID 5 eşliğini ve RAID 10 aynalarını göster. LVM’de LV’yi genişletip VG boş alanına bak. |
| 04:00–05:00 | Slayt 6 ve tarayıcı | Simülasyonda RAID 0 ile RAID 5’e birer üye arızası uygula. RAID 5’te yedek üye ekleyip yeniden kurmayı tamamla. |
| 05:00–06:00 | Slayt 6 ve Ubuntu kayıtları | `1-Kod/sonuclar/fio-mib_s.png` grafiğini göster. RAID 10 terminal kaydında gerçek üye kaybını, yeniden kurma sayaçlarını ve veri doğrulamasını göster. |
| 06:00–07:00 | Slayt 6 | Sonucu özetle ve soruları yanıtla. |

Özgün terminal kayıtları `1-Kod/Deney-Kanitlari/`, katalog fio JSON ve terminal izleri `1-Kod/kanit/`, CSV ve grafikler `1-Kod/sonuclar/` içindedir. Kayıtları açmak için deneyleri yeniden çalıştırmak gerekmez.
