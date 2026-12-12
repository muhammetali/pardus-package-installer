"""Deney betikleri için ortak gözcü. VM'de betiğin yanına kopyalanır.

Amaç: takılma ve hata sessiz kalmasın.
  - Her `interval` saniyede bir KALP satırı: geçen süre, aşama, aşamadaki bekleme.
  - Aşama süre sınırını aşarsa betik hemen 70 koduyla çıkar; çıkmadan önce bütün
    iş parçacıklarının o anda nerede olduğunu basar.
  - Çıktıyı izleyen bağlantı koparsa betik en geç bir kalp aralığında 72 ile çıkar.
  - Yakalanmamış hata (GTK geri çağrıları dahil) anında ekrana yazılır.
    fatal=True ise betik 71 koduyla çıkar; False ise yalnız kaydedilir
    (denenen uygulamanın kendi hatasını gözlemlemek istediğimiz deneyler için).

Gözcü ayrı iş parçacığında çalışır; GTK ana döngüsü kilitlense de işler.
"""
import faulthandler
import os
import sys
import threading
import time
import traceback

START = time.monotonic()
errors = []
_state = {"phase": "başlangıç", "since": START, "limit": 60.0}


def phase(name, limit):
    """Yeni aşamaya geçildiğini ve en fazla kaç saniye sürebileceğini bildirir."""
    _state.update(phase=name, since=time.monotonic(), limit=float(limit))
    print("AŞAMA %s (sınır %ds) t=%.0f" % (name, limit, time.monotonic() - START), flush=True)


def die(reason, code=70):
    print("GÖZCÜ DURDURDU: " + reason, flush=True)
    for line in errors[-3:]:
        print("  kayıtlı hata: " + line, flush=True)
    faulthandler.dump_traceback(file=sys.stdout, all_threads=True)
    sys.stdout.flush()
    os._exit(code)


def _loop(interval):
    while True:
        time.sleep(interval)
        waited = time.monotonic() - _state["since"]
        try:
            print("KALP t=%.0f aşama=%s bekleme=%.0f/%.0f" % (
                time.monotonic() - START, _state["phase"], waited, _state["limit"]), flush=True)
        except OSError:
            os._exit(72)  # izleyen bağlantı koptu: sahipsiz çalışmaya devam etme
        if waited > _state["limit"]:
            die("aşama süresi doldu: " + _state["phase"])


def start(interval=5, fatal=True):
    def hook(etype, value, tb):
        text = "".join(traceback.format_exception(etype, value, tb)).rstrip()
        errors.append(text.splitlines()[-1])
        print("YAKALANMAMIŞ HATA:\n" + text, flush=True)
        if fatal:
            die("yakalanmamış hata", 71)

    sys.excepthook = hook
    threading.excepthook = lambda a: hook(a.exc_type, a.exc_value, a.exc_traceback)
    threading.Thread(target=_loop, args=(interval,), daemon=True).start()
    print("GÖZCÜ başladı (kalp %ds, hata=%s)" % (interval, "ölümcül" if fatal else "kayıt"), flush=True)
