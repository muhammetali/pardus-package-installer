# Paket Kurucu: yerel paket hatasının "Bağlantı Hatası" görünmesi — kanıtlar

[pardus-package-installer#17](https://github.com/pardus/pardus-package-installer/pull/17) için ölçümler. Bu dal yalnız kanıt taşır.

## Ortam

- Pardus 25.2 XFCE, resmî ISO'dan temiz kurulum, güncel (`apt 3.0.4`, oturum dili
  `tr_TR.UTF-8`).
- Üç paket aynı senaryoyla karşılaştırıldı:
  - `0-resmi-0.7.1/`: depodan kurulu `pardus-package-installer 0.7.1`.
  - `1-yalniz-pr12/`: 0.7.1 + APT çıkış kodunu ileten değişiklik (`1fa88a8`,
    [#12](https://github.com/pardus/pardus-package-installer/pull/12)).
  - `2-pr12-ve-etiket/`: bunun üzerine bu düzeltme (`ba268fb`).
  İkisi de `dpkg-buildpackage -us -uc -b` ile derlenip kuruldu
  (`paket-derleme.log`). Kurulu dosyaların SHA-256 değerleri her `events.json`
  başındaki `ortam` kaydında.
- VM, Apple Silicon üzerinde QEMU ile x86_64 öykünmesinde çalışıyor; süre ölçümü
  yapılmadı.

## Gerçek işlem deneyi

`scripts/live.py`, kurulu paketin `MainWindow` sınıfını gerçek masaüstü
oturumunda açar ve düğmelere `clicked` gönderir. İşlem `pkexec` ile kurulu
`Actions.py` üzerinden gerçek APT'ye gider; hiçbir sonuç taklit edilmez. Parola
penceresi yerine yalnız bu deney için geçici bir polkit kuralı kullanıldı.
Koşu boyunca 80 ve 443 numaralı kapılara çıkış `nft` ile reddedildi; böylece
indirme hatası gerçek. İkisi de koşu sonunda kaldırıldı (`scripts/run.sh`).

Test paketleri (`scripts/fixtures.py`, `scripts/fixtures_label.py`):

- `clean_1.0.deb`: tek bir işaret dosyası kurar.
- `overlap_1.0.deb`: başka adla aynı dosyayı içerir; dpkg arşivi açarken
  "trying to overwrite" hatası verir. Ağla ilgisi yoktur.
- `needs-net_1.0.deb`: depodaki `hello` paketine bağımlıdır; depo erişimi kesikken
  APT bağımlılığı indiremez.

| Adım | 0.7.1 | yalnız #12 | #12 + bu düzeltme |
|---|---|---|---|
| 01 kurulum (kontrol) | başarı | başarı | başarı |
| **02 dosya çakışması** | yardımcı 0, **Bağlantı Hatası !** | yardımcı 100, **Bağlantı Hatası !** | yardımcı 100, **Tamamlanamadı !** |
| 03 bağımlılık indirilemiyor | yardımcı 0, Bağlantı Hatası ! | yardımcı 100, Bağlantı Hatası ! | yardımcı 100, Bağlantı Hatası ! |
| 04 kaldırma (kontrol) | başarı | başarı | başarı |

| 0.7.1, dosya çakışması | Düzeltme, dosya çakışması | Düzeltme, indirme hatası |
|---|---|---|
| ![](0-resmi-0.7.1/02-dosya-cakismasi-masaustu.png) | ![](2-pr12-ve-etiket/02-dosya-cakismasi-masaustu.png) | ![](2-pr12-ve-etiket/03-indirme-hatasi-masaustu.png) |

Arayüzün stderr akışında eşleştirdiği satırlar (`*/surucu.log`). İlki APT'nin
`APT::Status-Fd=2` ile yazdığı dpkg hata durumu, ikincisi indirme hatası:

```
pmerror:/home/pardus/pi-lab/paketler/overlap_1.0.deb:20.0000:trying to overwrite '/usr/share/pardus-pi-result-test/marker', which is also in package pardus-pi-result-test (1.0)

Error: http://depo.pardus.org.tr/pardus/pool/main/h/hello/hello_2.10-5_amd64.deb alınamadı Bağlanılamadı depo.pardus.org.tr:http:
```

dpkg'nin kendi `dpkg: ... arşivi işlenirken sorun yaşandı (--unpack):` satırı stdout
akışından geliyor ve bu denetimden geçmiyor.

Resmî 0.7.1'de 02. ve 03. adımlarda iki sezgi de çalışıyor: sürücü günlüğünde hem
`connection error` hem `connection lost` satırı var (`0-resmi-0.7.1/surucu.log`).
Diğer iki pakette yardımcı 100 döndürdüğü için `connection lost` dalına girilmiyor.

## GTK testleri

`tests/error_label.py` gerçek arayüz sınıfına yukarıdaki satırları verir; APT ve
yetkili yardımcı çalıştırılmaz. Kilit satırı temsilîdir.

```
python3 tests/error_label.py <kaynak-kökü>
```

- `1fa88a8`: dosya çakışması testi başarısız
  (`'Bağlantı Hatası !' != 'Tamamlanamadı !'`), diğer ikisi geçiyor
  (`testler-once-1fa88a8.log`).
- `ba268fb`: 3 test geçiyor (`testler-sonra-ba268fb.log`).

## Deney sonrası

`son-durum.log`: resmî 0.7.1 yeniden kuruldu, `dpkg -V` ve `dpkg --audit` temiz,
test paketleri, geçici polkit kuralı ve `nft` tablosu yok, depo erişilebilir.

## Ölçülmeyenler

- Pardus 23 ve APT 2.x.
- Parola penceresiyle yetkilendirme.
- Dosya çakışması dışındaki arşiv açma hataları (ör. `preinst` hatası, bozuk
  arşiv). Aynı satır biçimini üretmeleri beklenir, ölçülmedi.
- Erişim reddi dışındaki ağ hataları (zaman aşımı, DNS, 404).
- Başarılı kurulumda `.deb` yolu içeren bilgi satırı. Ekim'de APT 3 ile böyle bir
  satır üretemedim; bu koşularda da çıkmadı.
