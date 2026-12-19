# Hocanın Sorabileceği Sorular

1. **RAID ne işe yarar?** Birden çok blok aygıtını veri dağıtımı veya arıza toleransı için birlikte kullanır.
2. **Şeritleme nedir?** Ardışık veri parçalarının üye diskler arasında bölüştürülmesidir.
3. **RAID 0 için burada kaç disk var?** İki adet 128 MiB disk. Teorik toplam 256 MiB.
4. **RAID 0 tek diski kaybederse ne olur?** Eksik şerit parçaları için kopya veya eşlik bulunmadığından dizi tam olarak kullanılamaz.
5. **RAID 1 nasıl çalışır?** Aynı blok her iki üyeye de yazılır. Bir üye kalırsa veri ondan okunabilir.
6. **RAID 1 kapasitesi neden 128 MiB?** İkinci disk aynı verinin kopyasını tutar.
7. **RAID 5 için en az kaç disk gerekir?** Üç. Bir şeritteki eşlik, kalan veri bloklarıyla birlikte kayıp bir bloğun hesaplanmasını sağlar.
8. **XOR ile bir blok nasıl bulunur?** P = A XOR B ise P XOR B = A. Örneğin A=1, B=1 ise P=0 ve 0 XOR 1=1.
9. **RAID 5’te eşlik diski hangisi?** Eşlik konumu şeritler arasında üyeler üzerinde dağılır.
10. **İki disk arızası RAID 5’i nasıl etkiler?** Tek eşlik ilişkisi iki eksik blok için yeterli bilgi vermez.
11. **Degraded ne demek?** Dizi bir üyesi eksik veya arızalıyken kalan üyelerle çalışıyor demektir.
12. **RAID neden yedekleme yerine geçmez?** Yanlış silme, dosya bozulması ve tüm dizinin kaybı gibi durumlarda bağımsız bir geçmiş kopya sağlamaz.
13. **mdadm ile çekirdek arasındaki ilişki nedir?** mdadm diziyi yapılandırır ve yönetir. Blok erişimini Linux md katmanı gerçekleştirir.
14. **Loop aygıtı nedir?** Normal bir dosyayı blok aygıtı olarak kullanmayı sağlayan Linux arayüzüdür.
15. **Teorik ve ölçülen kapasite neden farklı?** RAID metadata, veri ofseti ve hizalama için alan ayırır. Dosya sistemi de kendi yapıları için alan kullanır.
16. **PV nedir?** LVM’nin kullanması için başlatılmış fiziksel veya sanal blok aygıtıdır.
17. **VG nedir?** Bir veya daha çok PV’nin kapasitesini toplayan birim grubudur.
18. **LV nedir?** VG kapasitesinden oluşturulan ve blok aygıtı olarak görünen mantıksal birimdir.
19. **Extent nedir?** LVM’nin kapasiteyi ayırdığı sabit boyutlu birimdir. PV’deki fiziksel extent’ler LV’nin mantıksal extent’lerine eşlenir.
20. **LV büyürse ext4 kendiliğinden büyür mü?** Ayrı bir dosya sistemi büyütme işlemi gerekir. Bu betik önce lvextend, sonra resize2fs çağırır.
21. **LVM tek başına yedeklilik sağlar mı?** Bu deneydeki doğrusal LV yalnızca alan tahsis eder. Yedeklilik için ayrı bir RAID düzeni veya uygun LVM RAID yapılandırması gerekir.
22. **blockdev ve df neden farklı ölçer?** İlki blok aygıtı boyutunu, ikincisi bağlı dosya sisteminin alanını gösterir.
23. **Arızadan sonra bütünlüğü nasıl kontrol ettin?** Dosya sistemini yeniden bağlayıp dosyayı orijinaliyle `cmp` kullanarak bayt bayt karşılaştıran bir adım var.
24. **Web arızası Linux aygıtını etkiler mi?** Düğme yalnızca JavaScript’teki örnek durumu değiştirir. Linux komutları Ubuntu terminalinde çalışır.
25. **RAID 0 deneyinde neden mdadm --fail yerine dizi durduruluyor?** RAID 0 arızalı üyeyle çalışmayı desteklemez. Deney bir üyeyi ayırıp dizinin eksik üyeyle açılmasını sınar.


26. **Ekrandaki 6 XOR 3 nasıl 5 verir?** 110 XOR 011 = 101. İlk şeritte kayıp A bu yolla geri hesaplanır.
27. **Sıfırlama gerçek RAID dizisini onarır mı?** Düğme tarayıcıdaki örneği başlangıca döndürür. Gerçek dizide yedek üye ekleme ve yeniden eşitleme ayrı işlemlerdir.
28. **Gerçek deneyin kanıtı ne olur?** mdadm durumu, blockdev ve df ölçümleri, dosya karşılaştırması ve temizleme mesajı.
29. **Flask açılmazsa demo nasıl devam eder?** Tek HTML dosyası yerel tarayıcıda aynı CSS ve JavaScript ile çalışır.

## Ölçüm yöntemi

30. **İki performans ölçümü nedir?** GNU time %e duvar saati süresini, /proc/stat sayaç farkı konuğun etkin CPU süresini verir. CPU süresi arka plan işlerini de içerir. Blok kapasitesi ayrıca bayt olarak kaydedilir.
31. **Her tekrar nasıl bağımsız tutuldu?** Her deney rastgele çalışma dizini, yeni imajlar ve yeni dizi veya VG adı oluşturur. Beş turda her koşul sırayla yürütülür.
32. **Standart sapma nasıl hesaplanır?** Örnek standart sapmada karesel sapmaların toplamı n − 1’e bölünür ve karekökü alınır. Bayt kapasitesi her tur aynıysa sapma sıfırdır.
33. **Deney süresi neyi içerir?** İmaj oluşturma, md eşitlemesi, ext4 işlemleri, arıza testi ve temizleme. Bu nedenle saniye ölçümü disk IOPS sonucu olarak kullanılamaz.
34. **Fiziksel disklerden nasıl ayrıldı?** Hyper-V konuğuna tek bir VHDX verildi. Deney betikleri yalnızca oluşturdukları imajlara bağlı loop aygıtlarına işlem yaptı.
35. **Konuğa nasıl bağlanıldı?** SSH’de ana makine anahtarı sabitlendi ve kimlik doğrulama ayrı bir Ed25519 istemci anahtarıyla yapıldı. Yetki laboratuvar çalıştırıcısıyla sınırlandı.
