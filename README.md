# Paket Kurucu: APT çıkış kodunun iletilmesi — kanıtlar

[pardus-package-installer#12](https://github.com/pardus/pardus-package-installer/pull/12)
için ölçümler. Bu dal yalnız kanıt taşır; PR'a dahil değildir.

## Ortam

- Pardus 25.2 XFCE, resmî ISO'dan temiz kurulum, 12 Aralık 2026 (UTC) itibarıyla güncel
  (`apt 3.0.4`, `python3-apt 3.0.0+par23`, çekirdek `6.12.121+deb13-amd64`).
- "Önce": depodan kurulu `pardus-package-installer 0.7.1`. Kurulu `Actions.py` ve
  `MainWindow.py` upstream `dfff015` ile aynı (SHA-256 `once/events.json` içinde).
- "Sonra": aynı kaynağa yalnız PR commit'i eklenip `dpkg-buildpackage -us -uc -b`
  ile derlenen paket (`sonra/paket-derleme.log`). Kurulu `MainWindow.py` özgünle
  aynı, yalnız `Actions.py` farklı.
- VM, Apple Silicon üzerinde QEMU ile x86_64 öykünmesinde çalışıyor. Süre ölçümü
  yapılmadı.

## Gerçek işlem deneyi

`scripts/live.py`, kurulu paketin `MainWindow` sınıfını gerçek masaüstü oturumunda
açar ve düğmelere `clicked` gönderir. İşlem `pkexec` ile kurulu `Actions.py`
üzerinden gerçek APT'ye gider; paket hesabı ve sonuçlar taklit edilmez.
Parola penceresi yerine yalnız bu deney için geçici bir polkit kuralı kullanıldı
ve deneyden sonra silindi.

Test paketleri (`scripts/fixtures.py`) tek bir işaret dosyası kurar:
`prerm` kaldırmayı reddeden, `postinst` hata veren ve betiksiz iki sürüm.

| Adım | APT | 0.7.1 | PR |
|---|---|---|---|
| 01 kurulum | başarılı | başarı | başarı |
| **02 kaldırma, `prerm` 42 döndürüyor** | hata | yardımcı 0, başarı sayfası ve bildirimi; paket `ii 1.0` | yardımcı 100, **Tamamlanamadı !**; paket `ii 1.0` |
| 03 yeniden kurulum | başarılı | başarı | başarı |
| 04 yükseltme 1.0 → 2.0 | başarılı | başarı | başarı |
| 05 düşürme 2.0 → 1.0 | başarılı | başarı | başarı |
| 06 kaldırma | başarılı | başarı | başarı |
| **07 kurulum, `postinst` 1 döndürüyor** | hata | yardımcı 0, başarı; paket `iF 1.0` | yardımcı 100, **Tamamlanamadı !**; paket `iF 1.0` |
| **08 yarım kalan paketi "Tekrar Yükle"** | hata (`Internal Error, No file name`) | yardımcı 0, başarı; paket `iF 1.0` | yardımcı 100, **Tamamlanamadı !** |
| 09 kaldırma | başarılı | başarı | başarı |

Ham kayıtlar: `once/events.json`, `sonra/events.json`; her adımın APT çıktısı
`*.log`, tam masaüstü ve pencere görüntüleri `*-masaustu.png`, `*-pencere.png`.

| 0.7.1 | PR |
|---|---|
| ![önce](once/02-basarisiz-kaldirma-masaustu.png) | ![sonra](sonra/02-basarisiz-kaldirma-masaustu.png) |
| ![önce](once/07-basarisiz-kurulum-masaustu.png) | ![sonra](sonra/07-basarisiz-kurulum-masaustu.png) |

08. adımda 07'den kalan paketin temiz sürümle onarılmasını bekliyordum. APT bu
durumda kendi hatasını verdi; sonuç olduğu gibi kaydedildi.

`sonra/events.json` içinde 09. adımın `mesaj` alanı "Tamamlanamadı !" görünür. Bu,
08. adımdan kalan ve o anda ekranda olmayan etiketin metnidir; gösterilen sayfa
`done`, yani başarı sayfasıdır (`sonra/09-son-kaldirma-masaustu.png`).

## Yardımcı testleri

`tests/actions_exit_code.py` yardımcının çıkış kodlarını sınar. APT çağrısı ve
kilit denetimi taklit edilir; argüman ve dosya boyutu denetimleri gerçek koddur.

```
python3 tests/actions_exit_code.py /usr/share/pardus/pardus-package-installer/src/Actions.py
```

- 0.7.1: 5 testten 1'i dört işlemde (kurulum, yeniden kurulum, düşürme, kaldırma)
  başarısız: `0 != 100` (`once/yardimci-testleri.log`).
- PR: 5 test geçiyor (`sonra/yardimci-testleri.log`). 1, 2 ve 3 kodları aynı.

## Deney sonrası

`son-durum.log`: resmî 0.7.1 yeniden kuruldu, `dpkg -V` ve `dpkg --audit` temiz,
test paketi ve geçici polkit kuralı yok.

## Ölçülmeyenler

- Pardus 23.
- Parola penceresiyle yetkilendirme.
- Ağ kesintisi ve bağımlılık indirme hataları.
- [#6](https://github.com/pardus/pardus-package-installer/issues/6)'daki ilk
  bildirimin boş depo listesi durumu.

Önceki sürümün (0.7.0 tabanlı, daha geniş kapsamlı) kanıtları bu dalın geçmişinde:
[`0bebb4e`](https://github.com/muhammetali/pardus-package-installer/tree/0bebb4e1b5e64f8f13c8f2dbc1effe95b6397100).
