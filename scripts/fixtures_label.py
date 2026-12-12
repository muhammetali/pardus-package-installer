#!/usr/bin/env python3
"""Paket Kurucu hata etiketi deneyi için iki ek test paketi üretir.

  overlap_1.0.deb    pardus-pi-overlap-test; pardus-pi-result-test paketinin
                     işaret dosyasını da içerir -> dpkg açma (unpack) aşamasında
                     "üzerine yazmaya çalışıyor" hatası verir. Ağla ilgisi yoktur.
  needs-net_1.0.deb  pardus-pi-netdep-test; depodaki küçük `hello` paketine bağımlı
                     -> depo erişimi kesikken APT indirme hatası verir.

Kullanım: pi-fixtures-etiket.py <çıktı-dizini>   (clean_1.0.deb için pi-fixtures-071.py)
"""
from pathlib import Path
import subprocess
import sys
import tempfile

output = Path(sys.argv[1]).resolve()
output.mkdir(parents=True, exist_ok=True)

for filename, name, extra, files in (
    ("overlap_1.0.deb", "pardus-pi-overlap-test", "",
     ["usr/share/pardus-pi-result-test/marker"]),
    ("needs-net_1.0.deb", "pardus-pi-netdep-test", "Depends: hello\n",
     ["usr/share/pardus-pi-netdep-test/marker"]),
):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "DEBIAN").mkdir()
        (root / "DEBIAN/control").write_text(
            f"Package: {name}\nVersion: 1.0\nArchitecture: all\nSection: misc\n"
            f"Priority: optional\n{extra}Maintainer: Local test <test@example.invalid>\n"
            "Description: Disposable package for the installer error label experiment\n"
        )
        for relative in files:
            path = root / relative
            path.parent.mkdir(parents=True)
            path.write_text(name + "\n")
        subprocess.run(["dpkg-deb", "--root-owner-group", "--build", str(root),
                        str(output / filename)], check=True, stdout=subprocess.DEVNULL)
        print(output / filename)
