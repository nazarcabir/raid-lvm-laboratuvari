# Ubuntu Server 24.04 LTS ve Hyper-V

Bu akış Windows 11 Pro üzerinde Generation 2 Ubuntu Server sanal makinesi içindir. Windows’ta mevcut web sunucusu çalışıyorsa yeniden başlatma öncesinde, sunucuyu daha sonra proje klasöründeki `BASLAT.bat` ile tekrar açabileceğini kontrol et.

Bu projede `DepoLab-Ubuntu` otomatik kurulumla hazırlandı. VM zaten varsa kurulu VHDX’ten başlat ve mevcut SSH hesabını kullan. Aşağıdaki adımlar yeni bir laboratuvar VM’si hazırlamak içindir.

## 1. Windows tarafı

1. Hyper-V Yöneticisi’ni VM’leri yönetme yetkisi olan bir oturumda aç. Hyper-V bileşenleri kurulu olmayan bir bilgisayarda önce Microsoft kılavuzundaki etkinleştirme adımlarını uygula.
2. VM ayarları **Generation 2**, **2 sanal işlemci**, **3072 MB RAM**, **24 GiB dinamik VHDX** ve **Default Switch**. Ubuntu ISO’su sanal DVD’den açılır. VHDX Windows’ta ayrı bir dosyadır. Fiziksel disk aktarımı kullanılmaz.
3. Hyper-V Yöneticisi’nde **DepoLab-Ubuntu** satırından **Bağlan** ve **Başlat** düğmelerine bas. DVD başlangıç uyarısı görünürse pencereye tıkla ve Enter’a bas.

## 2. Ubuntu kurulum ekranları

1. GRUB’da **Try or Install Ubuntu Server** seçeneğini aç. Dil için ekran adlarını takip etmek istersen **English** seç. Klavye ekranında kullandığın düzeni seç.
2. Kurulum türünde **Ubuntu Server** seç. Ağ ekranında otomatik IP görünüyorsa **Done**. Proxy alanını boş bırak. Arşiv aynası ekranında varsayılan adresi kullan.
3. **Guided storage configuration** ekranında VM’nin **24 GiB** sanal diskini gördüğünü doğrula. **Use an entire disk** seçeneği bu sanal disk için kullanılabilir. Kurulumun ek bir VG oluşturmasını istemiyorsan **Set up this disk as an LVM group** işaretini kaldır. Özet ekranında yalnızca VM’nin sanal diski görünüyorsa devam et.
4. Profil ekranında sunucu adı olarak `depolab-ubuntu`, kullanıcı adı olarak `depolab` kullanabilirsin. Bir parola belirle ve kendinde sakla.
5. Ubuntu Pro ekranı çıkarsa geç. SSH ekranında **Install OpenSSH server** seçeneğini işaretle. Ek snap paketleri seçmeden devam et.
6. Kurulum bitince **Reboot Now** seç. Kurulum medyasını çıkarmanı isterse Hyper-V bağlantı penceresinde **Media → DVD Drive → Eject** seç ve Enter’a bas.
7. Ubuntu oturumuna gir, `hostname -I` çalıştır ve IP adresini paylaş. Bu adres parola içermez. SSH ilk bağlantı onayı gerekirse Ubuntu’da görünen sunucu anahtarı parmak izi Windows’taki uyarıyla karşılaştırılır. Parolayı yalnızca kendi terminalinde gir.

Ubuntu hazır olduğunda proje dosyaları VM’ye aktarılır. Kurulumu ve laboratuvarı doğrulamadan rapora gerçek ölçüm eklenmez.

- [Microsoft Hyper-V kurulum kılavuzu](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/get-started/Install-Hyper-V)
- [Ubuntu Server kurulum kılavuzu](https://documentation.ubuntu.com/server/tutorial/basic-installation/)

## 3. Sunum öncesi checkpoint

1. Hyper-V Yöneticisi’nde katalog deneylerinin yapıldığı **DepoLab-Ubuntu-Yeni** VM’sini seç. Deney çalışıyorsa bitmesini ve geçici aygıtların temizlenmesini bekle. Ubuntu açıksa normal şekilde kapat.
2. Sistem diski ve dört laboratuvar VHDX’inin bağlı olduğunu doğrula. VM’ye sağ tıkla, **Checkpoint** seç ve oluşan kaydı **Katalog003-Sunum-Oncesi** olarak adlandır.
3. Checkpoint’in adı ve oluşturma zamanını Hyper-V Yöneticisi’nde doğrula. Yetkili PowerShell ile eşdeğer işlem:

   ```powershell
   Checkpoint-VM -Name 'DepoLab-Ubuntu-Yeni' -SnapshotName 'Katalog003-Sunum-Oncesi'
   Get-VMCheckpoint -VMName 'DepoLab-Ubuntu-Yeni' -Name 'Katalog003-Sunum-Oncesi'
   ```

Checkpoint dosyaları Hyper-V konumunda kalır. Teslim için doğrulanan deney kanıtlarını kullan. [Microsoft checkpoint kılavuzu](https://learn.microsoft.com/en-us/virtualization/hyper-v-on-windows/user-guide/checkpoints)
