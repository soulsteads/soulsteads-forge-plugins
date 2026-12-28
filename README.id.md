# Soulsteads Forge Plugins

🌐 [English](README.md) · [简体中文](README.zh-CN.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md) · [Deutsch](README.de.md) · [Bahasa Indonesia](README.id.md) · [Русский](README.ru.md) · [Français](README.fr.md)

<!-- English source: README.md at 3562e84668aca4525a16d6e2ee20e2be429dacda (blob 8f65cad7926858be9e5c512b4d309e599ed7c7b2). -->

_README berbahasa Inggris adalah versi acuan._

**Perluas Agent Forge dengan job dan langkah alur kerja yang dapat digunakan kembali.**

Ini adalah repositori pendamping resmi untuk plugin [Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge). Forge menjalankan job dan mencatat hasilnya; plugin memperluas pekerjaan yang dapat dilakukannya. Repositori ini bukan layanan alur kerja mandiri. Belum ada katalog plugin yang dapat dipasang atau rilis plugin yang dipublikasikan di sini.

<a id="start-here"></a>

## Mulai di sini

- [Jelajahi Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge) untuk memahami hubungan antara job, alur kerja, dan riwayat eksekusi.
- [Baca panduan plugin dari kode sumber saat ini](https://github.com/soulsteads/soulsteads-agent-forge/blob/4cf519c2f5d73ed8164069d82534811218fe6402/docs/plugins.md) untuk mempelajari titik ekstensi, konfigurasi, validasi, dan siklus hidup. Untuk kontrak rilis v0.4.0, gunakan [panduan plugin pada tag rilis](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/docs/plugins.md).
- [Buat laporan bukti rilis](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/examples/release-readiness-report/README.md) dengan executable Python yang telah dikonfigurasi (protokol 1). Contoh sintetis luring ini melaporkan bukti pemeriksaan, tag, dan nama artefak untuk revisi yang ditetapkan; contoh ini tidak memverifikasi isi biner atau memublikasikan rilis.
- [Periksa contoh manifes instalasi](https://github.com/soulsteads/soulsteads-agent-forge/blob/4cf519c2f5d73ed8164069d82534811218fe6402/tests/fixtures/demo-plugin/manifest.json) (protokol 2, kode sumber saat ini). Ini adalah fixture pengujian Forge, bukan plugin yang telah dirilis.

Contoh-contoh ini berada dalam kode sumber Agent Forge, bukan dalam katalog plugin yang dapat dipasang dari repositori ini. Contoh laporan memerlukan konfigurasi dan izin eksplisit dari operator.

Pastikan versi Forge yang terpasang mendukung ekstensi yang diperlukan. Plugin berjalan dengan kewenangan pengguna layanan, sedangkan modul dasbor berjalan dengan kewenangan halaman operator. Pasang hanya kode yang Anda percayai; kode tersebut tidak diisolasi dalam sandbox. Pemeriksaan integritas tidak membuktikan siapa pembuat plugin.

*Bagian dari [infrastruktur Soulsteads untuk tim agen](https://github.com/soulsteads/soulsteads).*

<!-- Soulsteads project concept and direction: Scott Glover (scottgl@gmail.com). -->
