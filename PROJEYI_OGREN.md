# Projeyi Öğren

## Gerçek çıktıyı okuma

Her deney kendi geçici imajlarını kullanır. RAID deneyinde önce `mdadm --detail` ile üye durumunu oku. RAID 0 için eksik üyeyle başlatma hatasını, RAID 1 ve 5 için salt okunur bağlamadan sonraki dosya karşılaştırmasını ara. LVM deneyinde `LV bayt` ve `ext4 bayt` değerlerini ayrı ayrı karşılaştır.

Teslim paketindeki `2-Rapor/Deney-Kanitlari/ham-olcumler.csv` dosyasında her koşul için beş satır bulunur. `duration_seconds` geçen gerçek süreyi, `guest_cpu_seconds` iki sanal işlemcinin toplam etkin süresini gösterir. CPU süresi arka plan işlerini de içerir. Bayt değerleri kullanılabilir blok kapasitesini gösterir. `exit_code=0` ve `cleanup_ok=1` ilgili oturumun tamamlandığını ve temizlendiğini gösterir.

## Önce iki farklı soruyu düşün

RAID, “Bir blok hangi diskte saklanır ve o disk giderse ne olur?” sorusuna cevap verir. LVM, “Elimdeki depolamadan bir bölüme ne kadar alan ayırabilirim ve sonra nasıl büyütürüm?” sorusuna cevap verir.

## RAID, şeritleme ve aynalama

- **RAID 0 ve şeritleme (striping).** A, B, C, D bloklarını sırayla dağıt. Disk 1’de A ve C, Disk 2’de B ve D kalır. İki 128 MiB diskten teorik 256 MiB çıkar. Disk 1 kaybolursa A ve C’ye erişilemez.
- **RAID 1 ve aynalama (mirroring).** A, B ve C’nin birer kopyasını her diske yaz. Kullanılabilir kapasite 128 MiB olur. Bir disk giderse öteki disk veriyi sağlar.
- **RAID 5 ve eşlik (parite).** Bir şeritte A ve B veri blokları ile P eşlik bloğu saklanır. P, XOR işlemiyle hesaplanır. Üç diskle her şeridin iki bloğu veridir. Eşlik farklı şeritlerde farklı diske yazılır.

XOR, her bit çifti farklıysa 1, aynıysa 0 verir. Örnekte A=5 (101), B=3 (011), P=6 (110). A’nın diski arızalanırsa 110 XOR 011 = 101 olur, yani 5 geri bulunur. Arayüzde RAID 5’i seçip Disk 1’i arızalı yapınca bu örneği görürsün. Gerçekte işlem bütün blok üzerindeki bitlerle yapılır.

## LVM katmanları

1. **PV (Physical Volume, fiziksel birim).** LVM’nin kullanabileceği biçimde hazırlanmış blok aygıtı. Örnekte iki tane 128 MiB’lik imajın loop aygıtları PV olur.
2. **VG (Volume Group, birim grubu).** PV’lerden toplanan alan havuzu. Simülasyonda 256 MiB. Gerçekte LVM metadata ve hizalama için alan kullanır.
3. **LV (Logical Volume, mantıksal birim).** Havuzdan ayrılan ve Linux’ta bir disk gibi kullanılan bölüm. 64 MiB ayırınca modelde 192 MiB boş kalır. 64 MiB daha eklenince LV 128 MiB, boş havuz da 128 MiB olur.
4. **ext4.** LV üzerinde dosyaların tutulduğu dosya sistemi. `lvextend` blok aygıtını büyütür. `resize2fs` bu alanı ext4’e kullandırır.

## Kod haritası

| Dosya | Görevi |
|---|---|
| `app.py` | `index()` ile Flask şablonunu yerel adreste sunar. |
| `templates/index.html` | İki simülasyon bölümünü, düğmeleri ve Ubuntu terminal komutlarını düzenler. |
| `static/style.css` | Kart, blok, eşlik ve arıza renklerini ve küçük ekrana uyumu sağlar. |
| `static/lab.js` | `raid()` kapasite ve erişim durumunu, `recoverStripe()` örnek XOR hesabını, `lvm()` kapasite değişimini üretir. `renderRaid()` ve `renderLvm()` sonucu sayfaya çizer. |
| `lab/common.sh` | `start()` çalışma dizinini oluşturur. `disk()` yalnızca yeni imajı loop aygıtına bağlar ve eşleşmeyi kontrol eder. `finish()` temizliği çağırır. |
| `lab/raid.sh` | Gerçek md dizisini oluşturur, kapasiteyi ölçer ve arızadan sonra dosya erişimini sınar. |
| `lab/lvm.sh` | PV, VG ve LV’yi oluşturur. LV ve ext4’ü büyütüp örnek dosyayı kontrol eder. |
| `lab/cleanup.sh` | Geçici bağlamaları ve aygıtları kapatıp imajları kaldırır. |
| `tools/cevrimdisi_demo.py` | Aynı HTML, CSS ve JavaScript’i tek bir yerel HTML dosyasında toplar. |

İlk provada RAID 0, 1 ve 5’i sırayla seç, her seviyede arıza uygula ve son cümleyi kendi kelimelerinle açıkla. Sonra LVM düğmesine basıp hem LV hem VG değerinin nasıl değiştiğini anlat.

