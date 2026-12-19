# Ölçümü yeniden üretme

Ubuntu 24.04 Hyper-V konuğunda, yalnızca laboratuvara ayrılan VHDX ile çalış. Depo klasörünü konuğa kopyala ve klasörün içinde aşağıdaki komutları çalıştır.

```bash
sudo apt-get update
sudo apt-get install mdadm lvm2 e2fsprogs util-linux time python3
sudo bash olc.sh
```

Her tur RAID 0, RAID 1, RAID 5 ve LVM sırasıyla yürür. Beş turun her oturumu kendi imajlarını, loop aygıtlarını ve dizi veya birim grubu adını kullanır. `EVIDENCE` satırı terminal kayıtlarının ve `ham-olcumler.csv` dosyasının dizinini verir. `ham-olcumler-konuk.csv` ilk yazılan satırları saklar.

Duvar saati süresi GNU `time` ile ölçülür. Konuk CPU süresi `/proc/stat` sayaçlarından ardışık sonuç satırları arasında hesaplanır ve arka plan etkinliğini kapsar. İlk RAID 0 CPU aralığı ortam envanterini de içerir. Kapasite, blok aygıtı ve ext4 için ayrı kaydedilir. Grafikler için Matplotlib bulunan bir Python ortamında şu komutu çalıştır.

```bash
python3 tools/olcum-analizi.py <kanit-dizini> <grafik-dizini>
```
