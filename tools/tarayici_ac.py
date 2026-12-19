import sys
import time
from urllib.error import URLError
from urllib.request import urlopen
import webbrowser

URL = "http://127.0.0.1:5000"


def main():
    # Sunucu açıksa mevcut oturumu kullan, başlangıçta ise hazır olmasını bekle.
    attempts = 1 if "--mevcut" in sys.argv else 30
    for _ in range(attempts):
        try:
            with urlopen(URL, timeout=1) as response:
                if response.status == 200 and b'id="levels"' in response.read():
                    webbrowser.open(URL)
                    return 0
        except (URLError, TimeoutError):
            time.sleep(0.2)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

