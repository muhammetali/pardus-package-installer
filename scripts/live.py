#!/usr/bin/env python3
"""Paket Kurucu: kurulu arayüz -> pkexec -> yardımcı -> gerçek APT deneyi.

YALNIZ tek kullanımlık laboratuvar VM'inde çalıştırılır (hostname pardus25).
Hiçbir şey taklit edilmez: kurulu paketin MainWindow sınıfı gerçek masaüstü
oturumunda açılır, düğmelere "clicked" sinyali gönderilir, işlem pkexec ile
kurulu Actions.py üzerinden APT'ye gider. Parola penceresi yerine laboratuvara
özel geçici polkit kuralı kullanılır (deneyden sonra silinir).

Kullanım: pi-live-071.py <etiket> <paket-dizini> <çıktı-dizini> [plan.json]

plan.json verilirse adımlar oradan okunur: [["adım", "dosya.deb" | null, "button1|button2"], ...]
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

if os.uname().nodename != "pardus25":
    raise SystemExit("Yalnız pardus25 laboratuvar VM'inde çalışır")
mode, fixtures, output = sys.argv[1], Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
output.mkdir(parents=True, exist_ok=True)
NAMES = ("pardus-pi-result-test", "pardus-pi-overlap-test", "pardus-pi-netdep-test", "hello")
SRC = "/usr/share/pardus/pardus-package-installer/src"

STEPS = [
    ("01-kurulum", "refuse-remove_1.0.deb", "button1"),
    ("02-basarisiz-kaldirma", None, "button2"),
    ("03-yeniden-kurulum", "clean_1.0.deb", "button1"),
    ("04-yukseltme", "clean_2.0.deb", "button1"),
    ("05-dusurme", "clean_1.0.deb", "button1"),
    ("06-kaldirma", None, "button2"),
    ("07-basarisiz-kurulum", "postinst-fail_1.0.deb", "button1"),
    ("08-yarim-kurulu-yeniden-kurulum", "clean_1.0.deb", "button1"),
    ("09-son-kaldirma", None, "button2"),
]

if len(sys.argv) > 4:
    STEPS = [tuple(step) for step in json.loads(Path(sys.argv[4]).read_text())]

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import labwatch  # noqa: E402
labwatch.start(interval=5, fatal=True)
labwatch.phase("pencere-acilisi", 90)
first = fixtures / STEPS[0][1]
assert first.is_file(), "test paketi yok: %s" % first
sys.path.insert(0, SRC)
os.chdir(SRC)
sys.argv = [sys.argv[0], str(first)]
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib, Gdk, Gio
from MainWindow import MainWindow

app = Gtk.Application(application_id="tr.org.pardus.piresultlab", flags=Gio.ApplicationFlags.NON_UNIQUE)
app.register(None)
window = MainWindow(app, Gio.File.new_for_path(str(first)))
events, started = [], time.monotonic()
state = {"phase": "startup", "index": 0, "finished": None, "exit": None, "outcome": 0}


def dpkg_state():
    found = []
    for name in NAMES:
        r = subprocess.run(["dpkg-query", "-W", "-f=${db:Status-Abbrev}|${Version}", name],
                           capture_output=True, text=True)
        if r.returncode == 0 and not r.stdout.startswith("un"):
            found.append(r.stdout.strip() if name == NAMES[0] else name + "=" + r.stdout.strip())
    return ", ".join(found) or "kurulu-degil"


def record(event, **data):
    row = {"event": event, "time": round(time.time(), 2), **data}
    events.append(row)
    print("LAB " + json.dumps(row, ensure_ascii=False), flush=True)
    (output / "events.json").write_text(json.dumps(events, ensure_ascii=False, indent=1))


def screenshot(name):
    root = Gdk.get_default_root_window()
    Gdk.pixbuf_get_from_window(root, 0, 0, root.get_width(), root.get_height()).savev(
        str(output / (name + "-masaustu.png")), "png", [], [])
    surface = window.window.get_window()
    Gdk.pixbuf_get_from_window(surface, 0, 0, surface.get_width(), surface.get_height()).savev(
        str(output / (name + "-pencere.png")), "png", [], [])


original_exit = window.on_process_exit


def on_exit(pid, status):
    original_exit(pid, status)
    step = STEPS[state["index"]][0]
    record("bitti", adim=step, wait_status=status,
           yardimci_cikis_kodu=os.waitstatus_to_exitcode(status) if status >= 0 else status,
           sayfa=window.progstack.get_visible_child_name(),
           mesaj=window.doneinfolabel.get_text(),
           basari_bildirimi=window.notificationstate,
           dugme1=window.button1.get_label(), dugme2_etkin=window.button2.get_sensitive(),
           kurulu_surum_etiketi=window.installed_version.get_text(),
           dpkg=dpkg_state())
    if not window.detailsrevealer.get_reveal_child():
        window.detailsbutton.emit("clicked")
    # Ayrıntılar bölümünde APT çıktısı sekmesini öne al (yalnız görüntü için).
    window.outputSW.get_parent().set_visible_child(window.outputSW)
    state["finished"] = time.monotonic()


window.on_process_exit = on_exit


def tick():
    if time.monotonic() - started > 1500:
        record("zaman-asimi", **{k: v for k, v in state.items() if k != "finished"})
        state["outcome"] = 1
        Gtk.main_quit()
        return False
    phase = state["phase"]
    if phase == "startup":
        if window.mainstack.get_visible_child_name() == "package" and window.button1.get_sensitive():
            window.window.present()
            state["phase"] = "launch"
    elif phase == "launch":
        step, filename, button = STEPS[state["index"]]
        if filename and state["index"] > 0:
            window.from_file(str(fixtures / filename))
        labwatch.phase(step, 300)
        record("basliyor", adim=step, dosya=filename, dugme=button,
               dugme1=window.button1.get_label(), dpkg=dpkg_state())
        state["finished"] = None
        getattr(window, button).emit("clicked")
        state["phase"] = "running"
    elif phase == "running" and state["finished"] and time.monotonic() - state["finished"] > 2.5:
        step = STEPS[state["index"]][0]
        screenshot(step)
        buffer = window.textview.get_buffer()
        (output / (step + ".log")).write_text(
            buffer.get_text(buffer.get_start_iter(), buffer.get_end_iter(), True))
        state["index"] += 1
        if state["index"] == len(STEPS):
            record("tamam")
            Gtk.main_quit()
            return False
        state["phase"] = "launch"
    return True


record("ortam", kip=mode, paket=subprocess.run(
    ["dpkg-query", "-W", "-f=${Version}", "pardus-package-installer"],
    capture_output=True, text=True).stdout,
    actions_sha256=subprocess.run(["sha256sum", SRC + "/Actions.py"], capture_output=True, text=True).stdout.split()[0],
    mainwindow_sha256=subprocess.run(["sha256sum", SRC + "/MainWindow.py"], capture_output=True, text=True).stdout.split()[0],
    baslangic=dpkg_state())
GLib.timeout_add(200, tick)
Gtk.main()
raise SystemExit(state["outcome"])
