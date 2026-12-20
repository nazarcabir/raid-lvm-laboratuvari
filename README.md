# RAID ve LVM Laboratuvarı

BMU1301 İşletim Sistemleri dönem projesi. Katalog 003, Dosya Sistemi / Depolama, 3 yıldız, H12–H13. Windows’ta tarayıcıdan blok dağılımını ve arıza sonuçlarını incele. Ubuntu sanal makinesinde aynı kavramları disk imajları üzerinde uygula.

Ubuntu’da RAID 0, RAID 1, RAID 5 ve LVM genişletme için beşer tekrar tamamlandı. [Özgün ölçüm özeti](sonuclar/olcum-ozeti.csv) ve [grafikler](sonuclar/olcumler.png) bu 20 deneye dayanır. Katalog 003 serisinde RAID 10, RAID 1/5/10 yeniden kurma ve LVM snapshot geri yükleme doğrulandı. [fio özeti](sonuclar/fio-ozet.md), [grafikler](sonuclar/fio-mib_s.png) ve [ham kanıtlar](kanit/depolab-kanit-20261220-090037) ayrı katalog serisine aittir.

## Hızlı başlangıç

Windows x64 teslim paketini çıkardıktan sonra `1-Kod/BASLAT.bat` dosyasını aç. Başlatıcı Python 3.13 ve paketle gelen çevrimdışı Flask bağımlılıklarını kullanır. GitHub kopyasında aşağıdaki Python kurulum adımlarını izle. Kod klasöründeki `DEMO_YEDEK/SIMULASYON.html` Python ve internet gerektirmeden açılır.

- [Projeyi öğren](PROJEYI_OGREN.md)
- [Teslim kontrolü](TESLIM_KONTROL.md)
- [Yedek demo ve doğrulama kaydı](DEMO_YEDEK/README.md)

## Windows’ta web simülasyonu

1. Python 3.10+ kur. Proje klasörünü PowerShell’de aç.
2. Sanal ortamı oluştur ve bağımlılığı kur.

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. Sunucuyu başlat.

   ```powershell
   .\.venv\Scripts\python.exe app.py
   ```

4. Tarayıcıda http://127.0.0.1:5000 adresini aç. RAID seviyelerini ve arıza düğmesini dene. LVM bölümünde LV’yi genişlet. Sunucuyu kapatmak için PowerShell’de Ctrl+C kullan.
5. İlk bağımlılık kurulumundan sonra sunucu ve arayüz çevrimdışı çalışır. İlk kurulum da çevrimdışı olacaksa [KURULUM.md](KURULUM.md) içindeki paket hazırlama adımlarını uygula.

## Ubuntu’da gerçek deney

1. [KURULUM.md](KURULUM.md) ile Ubuntu 24.04 VM’yi ve paketleri hazırla. Projeyi VM’nin kendi ev dizinine kopyala.
2. Ubuntu terminalinde proje klasörünü aç ve betikleri sırayla çalıştır.

   ```bash
   sudo bash lab/raid.sh 0
   sudo bash lab/raid.sh 1
   sudo bash lab/raid.sh 5
   sudo bash lab/lvm.sh
   ```

3. RAID için teorik ve ölçülen aygıt boyutunu, arıza sonrası erişim satırını ve RAID 1/5 için `mdadm --detail` çıktısını incele. LVM için `pvs`, `vgs`, `lvs` ve önce/sonra `df` değerlerini karşılaştır.
4. Her betik sonunda geçici kaynakları temizler. Temizleme kesilirse betiğin yazdığı tam dizinle `sudo bash lab/cleanup.sh /var/tmp/depolab.XXXXXXXX` kullan. Örnekteki X’leri gerçek dizin adıyla değiştir.

## Dosyalar ve test

- Ubuntu Hyper-V konuğunda `sudo bash olc.sh` ile dört koşulu beşer kez ölç. Betik ham CSV ve terminal kayıtlarının yerini `EVIDENCE` satırında verir. [Ölçümü yeniden üretme](DENEYI_YENIDEN_URET.md)
- Katalog deneyleri (fio, RAID 10, rebuild, snapshot) ve teslim ZIP’i için tek akış: [VM_ADIMLARI.md](VM_ADIMLARI.md). VM’de `sudo bash katalog-calistir.sh`, Windows’ta `python tools/teslim-hazirla.py <arşiv>`.
- [KURULUM.md](KURULUM.md) çevrimdışı hazırlık, Ubuntu kurulumu ve temizleme.
- [PROJE_RAPORU.md](PROJE_RAPORU.md) mimari, hesaplar ve doğrulama durumu.
- [SUNUM_METNI.md](SUNUM_METNI.md) 7 dakikalık prova kılavuzu (4 dakika anlatım ve demo, 3 dakika sonuçlar ve sorular).
- [HOCA_SORULARI.md](HOCA_SORULARI.md) teknik sözlü sınav hazırlığı.

Node.js varsa simülasyon modelini `node tests/model.test.js` ile kontrol et. Ubuntu’da sözdizimi kontrolü için `for f in lab/*.sh; do bash -n "$f" || break; done` çalıştır. Gerçek aygıt kontrolleri RAID ve LVM betiklerinin içinde yer alır.

