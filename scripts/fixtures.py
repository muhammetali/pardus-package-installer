#!/usr/bin/env python3
"""Paket Kurucu sonuç deneyi için tek kullanımlık test paketleri üretir.

Paket adı hep aynıdır (pardus-pi-result-test); yalnız bir işaret dosyası kurar.
  refuse-remove_1.0.deb  prerm, yalnız "remove" çağrısında 42 ile çıkar
  postinst-fail_1.0.deb  postinst her yapılandırmada 1 ile çıkar
  clean_1.0.deb          betiksiz; yukarıdakilerin yerine kurulup sistemi temizler
  clean_2.0.deb          yükseltme/düşürme kontrolü için

Kullanım: pi-fixtures-071.py <çıktı-dizini>
"""
from pathlib import Path
import subprocess
import sys
import tempfile

NAME = "pardus-pi-result-test"
output = Path(sys.argv[1]).resolve()
output.mkdir(parents=True, exist_ok=True)

PRERM = ('#!/bin/sh\nif [ "$1" = remove ]; then\n'
         '  echo "Test paketi kaldirmayi bilerek reddediyor." >&2\n  exit 42\nfi\nexit 0\n')
POSTINST = ('#!/bin/sh\nif [ "$1" = configure ]; then\n'
            '  echo "Test paketi kurulum betiginde bilerek hata veriyor." >&2\n  exit 1\nfi\nexit 0\n')

for filename, version, scripts in (
    ("refuse-remove_1.0.deb", "1.0", {"prerm": PRERM}),
    ("postinst-fail_1.0.deb", "1.0", {"postinst": POSTINST}),
    ("clean_1.0.deb", "1.0", {}),
    ("clean_2.0.deb", "2.0", {}),
):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "DEBIAN").mkdir()
        (root / "DEBIAN/control").write_text(
            f"Package: {NAME}\nVersion: {version}\nArchitecture: all\nSection: misc\n"
            "Priority: optional\nMaintainer: Local test <test@example.invalid>\n"
            "Description: Disposable package for the installer result experiment\n"
        )
        marker = root / "usr/share" / NAME / "marker"
        marker.parent.mkdir(parents=True)
        marker.write_text(version + "\n")
        for script, body in scripts.items():
            path = root / "DEBIAN" / script
            path.write_text(body)
            path.chmod(0o755)
        subprocess.run(["dpkg-deb", "--root-owner-group", "--build", str(root),
                        str(output / filename)], check=True, stdout=subprocess.DEVNULL)
        print(output / filename)
