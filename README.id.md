# Soulsteads Forge Plugins

🌐 [English](README.md) · [简体中文](README.zh-CN.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md) · [Deutsch](README.de.md) · [Bahasa Indonesia](README.id.md) · [Русский](README.ru.md) · [Français](README.fr.md)

<!-- English reference: README.md (blob 8a13c631da5aa9c0bb2674654b82520d0b44f4a4). -->

_README berbahasa Inggris adalah versi acuan._

**Perluas Agent Forge dengan job dan langkah alur kerja yang dapat digunakan kembali.**

**Pratinjau dari kode sumber:** Instalasi melalui GitHub dan ulasan tertarget memerlukan build Forge yang mencakup [perubahan #130](https://github.com/soulsteads/soulsteads-agent-forge/pull/130), yang belum tersedia di v0.4.0 maupun v0.5.0.

Pasang [GitHub PR Reviewer](github-pr-reviewer/README.md) untuk melihat pratinjau ulasan pull request di repositori publik pilihan melalui Agent Forge. Pengguna memeriksa bukti dan menerbitkan ulasan di GitHub.

<a id="start-here"></a>

## Mulai di sini

- [Jelajahi Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge) untuk memahami hubungan antara job, alur kerja, dan riwayat eksekusi.
- [Baca panduan plugin dari kode sumber saat ini](https://github.com/soulsteads/soulsteads-agent-forge/blob/main/docs/plugins.md) untuk mempelajari titik ekstensi, konfigurasi, validasi, dan siklus hidup. Untuk kontrak rilis v0.4.0, gunakan [panduan plugin pada tag rilis](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/docs/plugins.md).
- [Buat laporan bukti rilis](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/examples/release-readiness-report/README.md) dengan executable Python yang telah dikonfigurasi (protokol 1). Contoh sintetis luring ini melaporkan bukti pemeriksaan, tag, dan nama artefak untuk revisi yang ditetapkan; contoh ini tidak memverifikasi isi biner atau memublikasikan rilis.
- [Periksa contoh manifes instalasi](https://github.com/soulsteads/soulsteads-agent-forge/blob/main/tests/fixtures/demo-plugin/manifest.json) (protokol 2, kode sumber saat ini). Ini adalah fixture pengujian Forge, bukan plugin yang telah dirilis.

Contoh laporan dan manifes tersedia di kode sumber Agent Forge. Contoh laporan memerlukan konfigurasi dan izin eksplisit dari operator.

Pastikan versi Forge yang terpasang mendukung ekstensi yang diperlukan. Plugin berjalan dengan kewenangan pengguna layanan, sedangkan modul dasbor berjalan dengan kewenangan halaman operator. Pasang hanya kode yang Anda percayai; kode tersebut tidak diisolasi dalam sandbox. Pemeriksaan integritas tidak membuktikan siapa pembuat plugin.

*Bagian dari [infrastruktur Soulsteads untuk tim agen](https://github.com/soulsteads/soulsteads).*

<!-- Soulsteads project concept and direction: Scott Glover (scottgl@gmail.com). -->
