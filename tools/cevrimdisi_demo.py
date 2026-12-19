from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def main():
    # Aynı HTML, CSS ve JS kullanılarak tek dosyalık yedek oluşturulur.
    page = (ROOT / "templates/index.html").read_text(encoding="utf-8")
    css = (ROOT / "static/style.css").read_text(encoding="utf-8")
    js = (ROOT / "static/lab.js").read_text(encoding="utf-8")
    page, styles = re.subn(r'<link rel="stylesheet"[^>]+>', lambda _: f"<style>\n{css}</style>", page)
    page, scripts = re.subn(r'<script defer[^>]+></script>', "", page)
    if styles != 1 or scripts != 1 or "{{" in page:
        raise SystemExit("Şablon çevrimdışı sayfaya dönüştürülemedi.")
    page = page.replace("</body>", f"<script>\n{js}</script>\n</body>")
    page = page.replace("</main>", '<p class="note">Çevrimdışı yedek · Tarayıcıda yerel dosya</p>\n</main>')
    target = ROOT / "DEMO_YEDEK" / "SIMULASYON.html"
    target.parent.mkdir(exist_ok=True)
    target.write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()

