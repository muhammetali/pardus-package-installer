"""Gerçek GTK arayüzünde hata etiketi testleri; APT ve yetkili yardımcı çalıştırılmaz.

Dosya çakışması ve indirme hatası satırları Pardus 25.2'de (apt 3.0.4, tr_TR)
gerçek işlemlerden alındı (yalnız dizin adı kısaltıldı). Kilit satırı temsilîdir;
o sınıflandırmanın değişmediğini denetleyen kontroldür.
Kullanım: python3 error_label.py <kaynak-kökü>   (src/ ve ui/ içeren dizin)
"""
import contextlib
import io
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

ROOT = Path(sys.argv.pop(1)).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import MainWindow as module
from gi.repository import Gtk, GLib, Gio

APT_FAILED = 100 << 8  # GLib çocuk izleyicisinin verdiği ham durum: çıkış kodu 100
UNPACK_ERROR = (
    "dpkg: /home/pardus/paketler/overlap_1.0.deb arşivi işlenirken sorun yaşandı (--unpack):\n",
    "pmerror:/home/pardus/paketler/overlap_1.0.deb:20.0000:trying to overwrite "
    "'/usr/share/pardus-pi-result-test/marker', which is also in package pardus-pi-result-test (1.0)\n",
    "Error: Sub-process /usr/bin/dpkg returned an error code (1)\n",
)
FETCH_ERROR = (
    "Error: http://depo.pardus.org.tr/pardus/pool/main/h/hello/hello_2.10-5_amd64.deb alınamadı "
    "Bağlanılamadı depo.pardus.org.tr:http:\n",
    "Error: Bazı arşivler alınamıyor, apt-get update'i çalıştırmayı ya da --fix-missing "
    "seçeneğini ekleyerek düzeltmeyi deneyin.\n",
)


def plain(markup):
    label = Gtk.Label()
    label.set_markup(markup)
    return label.get_text()


class ErrorLabelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = Gtk.Application(application_id="tr.org.pardus.installerlabeltest",
                                  flags=Gio.ApplicationFlags.NON_UNIQUE)
        cls.app.register(None)

    def setUp(self):
        redirect = contextlib.redirect_stdout(io.StringIO())
        redirect.__enter__()
        self.addCleanup(redirect.__exit__, None, None, None)
        self.errors = []
        hook = patch.object(sys, "excepthook", lambda *args: self.errors.append(args[1]))
        hook.start()
        self.addCleanup(hook.stop)
        with patch.object(module.threading, "Thread"):
            self.w = module.MainWindow(self.app, None)
        self.w.packagename = "fixture"
        self.w.packageaction = "Installing"
        self.w.cache = {}
        self.w.update_cache = Mock(return_value=True)
        self.w.compare_version = Mock(return_value=0)  # işlemden sonra paket kurulu değil
        self.w.failure_control = Mock(return_value="")
        self.w.package_main = Mock()
        self.w.notify = Mock()
        self.w.isinstalling = True

    def tearDown(self):
        context = GLib.MainContext.default()
        for _ in range(1000):
            if not context.pending():
                break
            context.iteration(False)
        for obj in self.w.builder.get_objects():
            if isinstance(obj, Gtk.Window):
                obj.destroy()
        self.assertEqual(self.errors, [])

    def finish(self, lines, status):
        for line in lines:
            self.w.on_process_stderr(io.StringIO(line), GLib.IO_IN)
        self.w.on_process_exit(123, status)
        self.assertEqual(self.w.progstack.get_visible_child_name(), "doneinfo")
        self.assertFalse(self.w.notificationstate)
        return self.w.doneinfolabel.get_text()

    def test_local_archive_error_is_not_a_connection_error(self):
        self.assertEqual(self.finish(UNPACK_ERROR, APT_FAILED), module._("Not Completed !"))

    def test_failed_download_is_a_connection_error(self):
        self.assertEqual(self.finish(FETCH_ERROR, APT_FAILED),
                         plain(module._("<b><span color='red'>Connection Error !</span></b>")))

    def test_dpkg_lock_message_is_unchanged(self):
        line = ("Error: Could not get lock /var/lib/dpkg/lock-frontend. "
                "It is held by process 4242 (apt)\n")
        self.assertEqual(self.finish((line,), APT_FAILED),
                         plain(module._("<b><span color='red'>Dpkg Lock Error !</span></b>")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
