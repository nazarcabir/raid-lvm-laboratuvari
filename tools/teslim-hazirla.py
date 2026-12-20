#!/usr/bin/env python3
"""VM kanıt arşivinden sonuçları üret ve nihai teslim ZIP'ini oluşturup doğrula.

Kullanım:
  python tools/teslim-hazirla.py depolab-kanit-AAAAAAAA-SSDDSS.tar.gz   # 9. madde
  python tools/teslim-hazirla.py --sadece-zip                           # Word/PDF/PPT güncellendikten sonra
"""

import argparse
import csv
import hashlib
import io
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

KOK = Path(__file__).resolve().parent.parent
SONUC = KOK / "sonuclar"
KANIT = KOK / "kanit"
TESLIM = KOK / "TESLIM"
ZIP_ADI = "BMU1301_Katalog003_RAID_LVM_teslim.zip"
SENTETIK = "SENTETIK-TEST"
GEREKLI = ["README.md", "PROJE_RAPORU.md", "KATALOG_003.md", "TESLIM_KONTROL.md", "VM_ADIMLARI.md",
           "olc.sh", "katalog-calistir.sh", "lab/katalog.py", "lab/raid.sh", "lab/lvm.sh",
           "tools/katalog-analizi.py", "sonuclar/ham-olcumler.csv", "sonuclar/olcum-ozeti.csv",
           "sonuclar/olcumler.png", "sonuclar/fio-ham.csv", "sonuclar/fio-ozet.csv", "sonuclar/fio-ozet.md"]
GRAFIKLER = ["sonuclar/fio-mib_s.png", "sonuclar/fio-iops.png", "sonuclar/fio-mean_latency_us.png"]
YASAK = re.compile(
    r"(?:\.vhdx?|\.avhdx?|\.vmdk|\.vdi|\.qcow2|\.ova|\.ovf|\.iso|\.whl|\.pyc|\.docx"
    r"|\.pem|\.key|\.zip|\.vmcx|\.vmrs|\.vmgs|\.vsv|\.bin|\.partial)$"
    r"|(?:^|/)(?:\.env[^/]*|id_ed25519[^/]*|[^/]*known-hosts|\.git|\.venv|venv|wheels|"
    r"site-packages|node_modules|__pycache__|\.pytest_cache)(?:/|$)|(?:^|/)~\$",
    re.I,
)
KANIT_ARSIV_ADI = re.compile(r"depolab-kanit-\d{8}-\d{6}\.tar\.gz")
OFIS = (".pdf", ".pptx")
METIN = ["README.md", "PROJE_RAPORU.md", "TESLIM_KONTROL.md", "KATALOG_003.md", "DENEYI_YENIDEN_URET.md"]


def cik(mesaj):
    sys.exit(f"[ HATA  ] {mesaj}")


def guvenli_ac(arsiv, hedef):
    with tarfile.open(arsiv, "r:gz") as tar:
        for uye in tar.getmembers():
            yol = Path(uye.name)
            if yol.is_absolute() or ".." in yol.parts or not (uye.isfile() or uye.isdir()):
                cik(f"Arşivde beklenmeyen öğe: {uye.name}")
        tar.extractall(hedef, filter="data") if hasattr(tarfile, "data_filter") else tar.extractall(hedef)


def sentetik_mi(klasor):
    return any(SENTETIK in p.read_text(encoding="utf-8", errors="ignore")
               for p in klasor.rglob("*") if p.is_file())


def ozet_md(ozet_csv):
    etiket = {"mib_s": "MiB/s", "iops": "IOPS", "mean_latency_us": "Ort. gecikme (µs)"}
    satirlar = ["| Grup | Yön | Koşul | Ölçüt | n | Ortalama ± SS | Değişim % |", "|---|---|---|---|---:|---:|---:|"]
    with ozet_csv.open(encoding="utf-8") as akis:
        for r in csv.DictReader(akis):
            satirlar.append(f"| {r['group']} | {r['direction']} | {r['condition']} | {etiket[r['metric']]} | {r['n']} | "
                            f"{float(r['mean']):.1f} ± {float(r['sample_sd']):.1f} | {float(r['change_pct']):+.1f} |")
    return "\n".join(satirlar) + "\n"


def isle(arsiv, sentetik_izin):
    if not sentetik_izin:
        if not re.fullmatch(r"depolab-kanit-\d{8}-\d{6}\.tar\.gz", arsiv.name):
            cik("Başarılı VM çalıştırmasının kanıt arşivi gerekli.")
        yan_dosya = arsiv.with_name(arsiv.name + ".sha256")
        if not yan_dosya.is_file():
            cik("VM'nin ürettiği .sha256 dosyası eksik.")
        kayit = yan_dosya.read_text(encoding="utf-8").strip().split(maxsplit=1)
        ozet = hashlib.sha256(arsiv.read_bytes()).hexdigest()
        if kayit != [ozet, arsiv.name]:
            cik("Kanıt arşivi VM'nin SHA-256 kaydıyla eşleşmiyor.")
    with tempfile.TemporaryDirectory() as gecici:
        gecici = Path(gecici)
        guvenli_ac(arsiv, gecici)
        katalog = sorted(gecici.glob("bmu003-evidence.*"))
        olc = sorted(gecici.glob("depolab-evidence.*"))
        if len(katalog) != 1:
            cik(f"Arşivde tam bir katalog kanıt dizini bekleniyordu, bulunan: {len(katalog)}")
        sentetik = sentetik_mi(gecici)
        if sentetik and not sentetik_izin:
            cik("Arşiv SENTETIK-TEST verisi içeriyor; gerçek sonuç olarak kullanılamaz.")
        if not sentetik and sentetik_izin:
            cik("--sentetik-test yalnızca sentetik arşivle kullanılır.")
        # 9. madde: CSV ve grafikler (analiz eksik veya doğrulanmamış denemede hata verir)
        cikti = subprocess.run([sys.executable, str(KOK / "tools/katalog-analizi.py"), str(katalog[0]), str(SONUC)],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                               encoding="utf-8", errors="replace")
        grafik_var = cikti.returncode == 0
        if not grafik_var:
            if "No module named 'matplotlib'" in cikti.stdout and (SONUC / "fio-ozet.csv").exists():
                print("[ UYARI ] Matplotlib yok; CSV'ler yazıldı, grafikler yazılmadı. "
                      "Kur: python -m pip install matplotlib (VM'de: sudo apt install python3-matplotlib)")
            else:
                cik("Analiz başarısız:\n" + cikti.stdout)
        (SONUC / "fio-ozet.md").write_text(ozet_md(SONUC / "fio-ozet.csv"), encoding="utf-8")
        # 8. madde: ham kayıtlar depoya
        hedef = KANIT / Path(arsiv).name.removesuffix(".tar.gz")
        ozet = hashlib.sha256(Path(arsiv).read_bytes()).hexdigest()
        kayit = f"{ozet}  {arsiv.name}\n"
        if hedef.exists():
            onceki = hedef / "ARSIV.sha256"
            if not onceki.is_file() or onceki.read_text(encoding="utf-8") != kayit:
                cik(f"Mevcut kanıt dizini korunuyor: {hedef}")
        else:
            hedef.mkdir(parents=True)
            for d in katalog + olc:
                shutil.copytree(d, hedef / d.name)
            (hedef / "ARSIV.sha256").write_text(kayit, encoding="utf-8")
        print(f"[ TAMAM ] Sonuçlar: sonuclar/fio-ham.csv, fio-ozet.csv, fio-ozet.md"
              f"{', fio-*.png' if grafik_var else ''}; ham kayıtlar: {hedef.relative_to(KOK)}")
        if olc:
            print("[ BİLGİ ] olc.sh doğrulama kaydı kanit/ altına kondu; orijinal 20 deneyin "
                  "sonuclar/ham-olcumler.csv dosyası değiştirilmedi.")
    print("\nGüncellenecek 'bekliyor' satırları (yeni tablo: sonuclar/fio-ozet.md):")
    for ad in METIN:
        for no, satir in enumerate((KOK / ad).read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"bekli|teyit|doğrulanacak", satir, re.I):
                print(f"  {ad}:{no}: {satir.strip()[:140]}")
    return grafik_var


def dosya_listesi():
    try:
        izli = subprocess.run(["git", "-C", str(KOK), "ls-files", "-z"], check=True,
                              stdout=subprocess.PIPE).stdout.decode().split("\0")
    except (OSError, subprocess.CalledProcessError):
        izli = GEREKLI + METIN + [
            "BASLAT.bat", "app.py", "requirements.txt", "KURULUM.md", "HYPERV_KURULUM.md",
            "SUNUM_METNI.md", "HOCA_SORULARI.md", "PROJEYI_OGREN.md",
        ]
        izli += [p.relative_to(KOK).as_posix()
                 for ad in ("DEMO_YEDEK", "lab", "static", "templates", "tests", "tools")
                 for p in (KOK / ad).rglob("*") if p.is_file()]
    yollar = {y for y in izli if y and (KOK / y).is_file()
              and not y.endswith((".tar.gz", ".tar.gz.sha256"))}
    # Use the current root source and reports, with both generations of terminal evidence.
    rapor = TESLIM / "2-Rapor"
    for klasor in (SONUC, KANIT, rapor / "Deney-Kanitlari", rapor / "olc-uc-tan-uca"):
        if klasor.is_dir():
            yollar |= {str(p.relative_to(KOK)).replace("\\", "/") for p in klasor.rglob("*") if p.is_file()}
    for klasor, uzantilar in ((rapor, {".pdf"}), (TESLIM / "3-Sunum", {".pptx"})):
        yollar |= {p.relative_to(KOK).as_posix() for p in klasor.glob("*")
                   if p.is_file() and p.suffix.lower() in uzantilar}
    for arsiv in (TESLIM / "4-Kanit").glob("*.tar.gz"):
        if not KANIT_ARSIV_ADI.fullmatch(arsiv.name):
            continue
        yan_dosya = arsiv.with_name(arsiv.name + ".sha256")
        ozet = hashlib.sha256(arsiv.read_bytes()).hexdigest()
        if not yan_dosya.is_file() or yan_dosya.read_text(encoding="utf-8").split() != [ozet, arsiv.name]:
            cik(f"Ham kanıt arşivinin SHA-256 doğrulaması başarısız: {arsiv.name}")
        yollar.update((arsiv.relative_to(KOK).as_posix(), yan_dosya.relative_to(KOK).as_posix()))
    return sorted(y for y in yollar if not YASAK.search(y))


def arsiv_yolu(yol):
    if yol.startswith(("TESLIM/2-Rapor/Deney-Kanitlari/", "TESLIM/2-Rapor/olc-uc-tan-uca/")):
        return "1-Kod/" + yol.removeprefix("TESLIM/2-Rapor/")
    if yol.startswith("TESLIM/4-Kanit/"):
        return "1-Kod/kanit/arsivler/" + yol.removeprefix("TESLIM/4-Kanit/")
    if yol.startswith("TESLIM/"):
        return yol.removeprefix("TESLIM/")
    return f"1-Kod/{yol}"


def zip_olustur(grafik_sart, hedef):
    TESLIM.mkdir(exist_ok=True)
    yollar = dosya_listesi()
    eksik = [y for y in GEREKLI + GRAFIKLER if y not in yollar]
    if eksik:
        cik("ZIP için eksik dosyalar: " + ", ".join(eksik))
    if not grafik_sart:
        cik("Yeni fio grafikleri doğrulanamadı.")
    if not any(y.startswith("kanit/") and y.endswith("/ARSIV.sha256") for y in yollar):
        cik("Doğrulanmış deney kanıtı eksik.")
    for uzanti in OFIS:
        if not any(y.startswith("TESLIM/") and y.lower().endswith(uzanti) for y in yollar):
            cik(f"TESLIM/ içinde {uzanti} dosyası eksik.")
    if any(SENTETIK.encode() in (KOK / y).read_bytes()
           for y in yollar if y.startswith(("sonuclar/", "kanit/"))):
        cik("Sentetik veriler nihai teslim ZIP'ine alınamaz.")
    if hedef.exists():
        cik(f"Mevcut ZIP korunuyor. Önce ayrı bir konuma yedekleyin: {hedef}")
    manifest = io.StringIO()
    manifest_ad = "1-Kod/MANIFEST.sha256"
    hedefler = {y: arsiv_yolu(y) for y in yollar}
    if len(set(hedefler.values())) != len(hedefler) or manifest_ad in hedefler.values():
        cik("ZIP dosya yolları çakışıyor.")
    with zipfile.ZipFile(hedef, "x", zipfile.ZIP_DEFLATED) as z:
        for y in yollar:
            veri = (KOK / y).read_bytes()
            ad = hedefler[y]
            z.writestr(ad, veri)
            manifest.write(f"{hashlib.sha256(veri).hexdigest()}  {ad}\n")
        z.writestr(manifest_ad, manifest.getvalue())
    # Doğrulama: yeniden aç, CRC, içerik ve özet karşılaştır
    with zipfile.ZipFile(hedef) as z:
        if z.testzip() is not None:
            cik("ZIP CRC doğrulaması başarısız")
        adlar = set(z.namelist())
        if {a.split("/", 1)[0] for a in adlar} != {"1-Kod", "2-Rapor", "3-Sunum"}:
            cik("ZIP üç teslim klasöründen oluşmalıdır.")
        manifest_adlari = set()
        for satir in z.read(manifest_ad).decode().splitlines():
            ozet, ad = satir.split("  ", 1)
            manifest_adlari.add(ad)
            if hashlib.sha256(z.read(ad)).hexdigest() != ozet:
                cik(f"ZIP içeriği uyuşmuyor: {ad}")
        if manifest_adlari != adlar - {manifest_ad}:
            cik("MANIFEST tüm ZIP üyelerini kapsamıyor.")
        if any(YASAK.search(a) for a in adlar):
            cik("ZIP yasaklı dosya içeriyor")
    print(f"[ TAMAM ] {hedef}: {len(adlar)} dosya, CRC ve SHA-256 doğrulandı")
    print(f"          SHA-256: {hashlib.sha256(hedef.read_bytes()).hexdigest()}")
    return hedef


def main():
    ayr = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ayr.add_argument("arsiv", nargs="?", type=Path, help="katalog-calistir.sh çıktısı .tar.gz")
    ayr.add_argument("--sadece-zip", action="store_true", help="analizi atla, yalnızca ZIP'i yenile")
    ayr.add_argument("--cikti", type=Path, default=TESLIM / ZIP_ADI, help="nihai ZIP dosyasının yolu")
    ayr.add_argument("--sentetik-test", action="store_true", help=argparse.SUPPRESS)
    a = ayr.parse_args()
    if a.sadece_zip == bool(a.arsiv):
        ayr.error("ya bir arşiv ya da --sadece-zip ver")
    grafik = isle(a.arsiv, a.sentetik_test) if a.arsiv else all((KOK / g).exists() for g in GRAFIKLER)
    if a.sadece_zip:
        zip_olustur(grafik, a.cikti)


if __name__ == "__main__":
    main()
