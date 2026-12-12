#!/bin/bash
# Paket Kurucu hata etiketi deneyinin tek koşusu (yalnız laboratuvar VM'i).
# Kullanım: pi-etiket-kosu.sh <etiket>   -> sonuc/etiket/<etiket>/
# Geçici polkit kuralı ve depo erişimi engeli koşu bitince her durumda kaldırılır.
set -u
cd "$(dirname "$0")"
OUT=sonuc/etiket/$1
RULE=/etc/polkit-1/rules.d/49-lab-package-installer.rules
cleanup() {
    sudo rm -f "$RULE"
    sudo nft delete table inet lab 2>/dev/null
    echo "TEMIZLIK: nft=$(sudo nft list tables | grep -c 'inet lab') polkit=$(sudo ls /etc/polkit-1/rules.d | wc -l)"
}
trap cleanup EXIT
rm -rf "$OUT"; mkdir -p "$OUT"
# Bilinen başlangıç: önceki koşudan kalan test paketleri olmasın.
sudo DEBIAN_FRONTEND=noninteractive apt-get purge -y -qq pardus-pi-result-test pardus-pi-overlap-test pardus-pi-netdep-test hello > /dev/null 2>&1
printf 'polkit.addRule(function(action, subject) {\n    if (action.id == "tr.org.pardus.pkexec.pardus-package-installer" && subject.user == "pardus") {\n        return polkit.Result.YES;\n    }\n});\n' | sudo tee "$RULE" > /dev/null
sudo nft add table inet lab
sudo nft 'add chain inet lab out { type filter hook output priority 0 ; }'
sudo nft 'add rule inet lab out oifname != "lo" tcp dport { 80, 443 } reject with tcp reset'
echo "KOSU $1: paket $(dpkg-query -W -f='${Version}' pardus-package-installer)"
python3 pi-live-071.py "$1" paketler "$OUT" pi-etiket-plan.json > "$OUT/surucu.log" 2>&1 &
PID=$!
# Sürücünün KALP/AŞAMA/LAB satırlarını canlı aktar.
tail -n +1 -F --pid=$PID "$OUT/surucu.log" 2>/dev/null | grep --line-buffered -e '^KALP' -e '^AŞAMA' -e '^GÖZCÜ' -e '^YAKALANMAMIŞ' -e '^LAB {"event": "bitti"'
wait $PID; RC=$?
echo "SURUCU CIKIS: $RC"
exit $RC
