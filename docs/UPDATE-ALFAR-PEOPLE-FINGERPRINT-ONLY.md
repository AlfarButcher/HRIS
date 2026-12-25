# Alfar People — Rencana Update Fingerprint Only

**Tanggal:** 25 Desember 2026
**Status:** Patch aplikasi dan transport bridge tersedia; adapter USB menunggu SDK dan PoC hardware
**Baseline:** `ANALISIS-APLIKASI-RDW.md`, commit lokal `d86392c`
**Target:** RDW / Alfar People (Laravel 13, Vue 3, Inertia 3)

## 1. Tujuan dan batas perubahan

- [ ] Jadikan fingerprint Solution P208 satu-satunya metode pencatatan kehadiran reguler baru.
- [ ] Kunci tipe `fingerprint`, vendor `Solution`, model `P208` pada UI, backend dan constraint database yang kompatibel.
- [ ] Izinkan beberapa unit P208 dengan identitas dan token masing-masing; tidak ada pilihan vendor/model/metode lain, termasuk bagi superadmin.
- [ ] Bangun Windows Attendance Bridge untuk mengirim transaksi mesin ke API existing.
- [ ] Pertahankan histori absensi, jadwal, shift, KPI, payroll, lembur, audit, notifikasi, role dan scope.

**Asumsi kebijakan yang perlu disetujui:** fingerprint-only berlaku pada semua punch reguler baru, bukan hanya menu perangkat. QR, WFH clock mandiri dan impor absensi umum dinonaktifkan. Cuti, sakit, izin dan koreksi yang disetujui tetap tersedia sebagai pengecualian administratif, bukan metode punch. Pengajuan WFH baru dinonaktifkan sampai perusahaan menetapkan kebijakan khusus. Jangan menghapus data historis WFH/QR/impor. Jika manajemen hanya bermaksud mengunci menu perangkat, perubahan metode absensi lain harus dipisahkan sebelum implementasi.

## 2. Analisis baseline

Dokumen sumber §7.3, §11–13 menyatakan API fingerprint, token hash, mapping dan idempotensi sudah ada. Adapter fisik belum tersedia. §7.1–7.5 menjelaskan QR, WFH, impor dan koreksi yang masih aktif. §1 menyatakan produksi belum diverifikasi karena akses SSH gagal. Dokumen ini bukan hasil audit source code langsung maupun pengujian hardware; nama kolom, signature fungsi dan bentuk respons aktual harus diperiksa sebelum coding.

| Komponen existing | Tindakan |
|---|---|
| `POST /api/fingerprint/events` | Pertahankan kontrak; tambah validasi kebijakan dan pengujian |
| `devices`, `device_employees`, `device_events` | Gunakan kembali; migrasi aditif bila diperlukan |
| `attendances`, `schedules`, `shifts` | Pertahankan engine domain dan aturan jadwal |
| `attendance.scan`, QR tokens/uses | Hentikan penggunaan baru; pertahankan histori |
| `devices.manage` | Pertahankan izin dan scope; tambah policy tetap |
| KPI, payroll, lembur | Tidak dirombak; regression test |

## 3. Arsitektur target

```mermaid
flowchart LR
    P[Solution P208] -->|USB / metode vendor teruji| B[Windows Attendance Bridge]
    B --> Q[(SQLite durable outbox)]
    Q -->|HTTPS Bearer token| A[POST /api/fingerprint/events]
    A --> D[(device_events)]
    D --> S[Attendance service]
    S --> T[(attendances)]
    T --> H[HRIS / KPI / Payroll]
```

Tidak membuka port fingerprint ke internet. Tidak mengirim template biometrik, gambar jari, atau password karyawan. Mesin tetap menyimpan log ketika PC mati, sepanjang kapasitas penyimpanan belum habis.

## 4. Perubahan backend per lokasi

| Lokasi dari dokumentasi | Pekerjaan |
|---|---|
| `routes/web.php` | Blokir POST `/attendance/qr`, `/attendance/scan`, `/attendance/clock`, `/attendance/import` untuk kebijakan ketat; gunakan respons konsisten 403 atau 410. Pertahankan `/api/fingerprint/events`, rekap dan pengajuan yang diizinkan. |
| `app/Http/Controllers/Alfar/ManageController.php` | Pada entity `devices` dan `device-mappings`, validasi tipe/vendor/model, otorisasi, status dan identitas perangkat. Tolak perubahan identitas kebijakan. |
| `app/Http/Controllers/Alfar/AttendanceController.php` | Validasi perangkat aktif dan compliant pada ingestion; blokir metode lama juga pada lapisan domain yang relevan; pertahankan koreksi berizin. |
| `app/Services/Attendance.php` | Gunakan timestamp transaksi, bukan waktu upload. Pertahankan penentuan tanggal kerja, shift malam, jendela punch, toleransi, row lock dan transaksi. |
| `app/Services/Access.php` | Pertahankan `devices.manage`, `attendance.read/manage/approve`; hentikan pemberian `attendance.scan` baru, audit perubahan grant. |
| `bootstrap/app.php` | Pertahankan pengecualian CSRF hanya untuk endpoint perangkat yang memang membutuhkannya; bearer auth dan rate limit tetap berlaku. |
| `database/migrations/` | Migrasi aditif dan constraint; jangan migrate:fresh atau menghapus histori. |
| `tests/Feature/AlfarWorkflowTest.php` | Ubah ekspektasi metode lama dan tambah skenario fingerprint-only. |

Buat satu policy domain (nama usulan `AttendanceDevicePolicy`) sebagai sumber aturan server. Jangan menyediakan toggle admin untuk mengubah vendor/model. Semua jalur create/update termasuk request langsung harus melewati policy. Gunakan validasi allowlist, bukan blacklist. Constraint DB untuk perangkat aktif/nonarsip perlu disesuaikan dengan engine produksi dan skema existing.

## 5. Database dan migrasi

Periksa migrasi existing sebelum menambah kolom. Nama berikut adalah usulan, bukan klaim skema aktual.

- `devices`: pertahankan `type`, hash token dan status; tambahkan `vendor`, `model`, `serial_number` atau identitas unit terverifikasi, `last_seen_at`, `last_sync_at` bila belum ada. Serial unik jika tersedia dan dapat dipercaya. Jangan percaya vendor/model dari payload event.
- `device_employees`: pertahankan mapping per perangkat; ID eksternal bertipe string agar `0042` tidak berubah menjadi `42`. Cegah mapping ganda per unit; audit perubahan mapping dan jangan memetakan ulang histori diam-diam.
- `device_events`: pertahankan unique `(device_id, external_event_id)`; evaluasi penyimpanan waktu kejadian, waktu penerimaan, status pemrosesan, alasan gagal, dan referensi hasil absensi bila belum tersedia. Simpan payload minimal, tanpa biometrik.
- `attendances`: tidak perlu tabel hasil baru; pertahankan sumber historis, constraint karyawan/tanggal dan engine perhitungan.

Urutan migrasi: backup → inventaris perangkat dan metode historis → tambah kolom nullable → verifikasi unit P208 secara fisik → isi metadata hanya untuk unit terverifikasi → nonaktifkan perangkat tidak sesuai dan cabut tokennya → aktifkan constraint untuk perangkat operasional → uji integritas. Jangan melabeli seluruh perangkat lama sebagai P208 tanpa verifikasi. Jangan menghapus mapping atau event lama. Jika constraint semua baris bertentangan dengan histori, gunakan constraint bersyarat pada perangkat aktif atau strategi arsip yang mempertahankan FK.

## 6. Kontrak API existing

```http
POST /api/fingerprint/events
Authorization: Bearer <device-token>
Content-Type: application/json
```

```json
{
  "external_event_id": "p208-001-log-000042",
  "external_id": "0042",
  "occurred_at": "2026-12-25 08:00:00"
}
```

Format di atas mengikuti §7.3 dokumentasi. ID contoh bukan format native P208. Gunakan Asia/Jakarta sesuai baseline; konfirmasi parser existing sebelum menambah format ISO 8601. Token minimal 40 karakter sesuai baseline, unik per perangkat, disimpan hash di server, dapat dirotasi/dicabut. Identitas perangkat ditentukan oleh token, bukan klaim body.

Perilaku target (kode HTTP usulan; cocokkan kontrak aktual):

| Kondisi | Hasil |
|---|---|
| Event valid | 2xx; simpan dan proses atomik |
| Replay ID dan isi sama | 2xx idempotent; tidak membuat punch baru |
| ID sama tetapi isi berbeda | 409; audit konflik |
| Token salah/dicabut | 401/403; jangan retry terus menerus |
| Perangkat nonaktif/tidak compliant | 403 |
| Payload invalid | 422; karantina lokal |
| Mapping/jadwal belum tersedia | Simpan event terautentikasi sebagai pending review jika skema mendukung; sediakan reprocess berizin |
| Rate limit/server/network error | Retry dengan backoff; hormati Retry-After |

Jangan menganggap 2xx berarti absensi final jika server hanya menerima raw event. Definisikan respons status accepted/processed/pending/duplicate secara eksplisit sebelum membuat bridge. Event terlambat dan out-of-order perlu diproses menurut waktu kejadian; jangan membalik clock-in/out secara diam-diam. Untuk periode payroll atau laporan terbit, arahkan koreksi ke alur resmi dan pertahankan snapshot.

## 7. Desktop Bridge — project baru

**Gate wajib:** verifikasi koneksi USB P208, driver, firmware, SDK resmi dan kemampuan membaca log otomatis pada Windows. Dokumentasi aplikasi tidak membuktikan dukungan hardware tersebut. Jangan mengasumsikan TCP/IP, port tertentu, fungsi SDK tertentu, atau real-time callback. Uji dengan satu unit sebelum membangun installer.

Stack usulan: C#/.NET kompatibel SDK, WinForms tray app untuk setup/monitoring, SQLite outbox, Windows Service atau Scheduled Task sesuai dukungan SDK/USB dan sesi pengguna. Uji kebutuhan x86/x64, COM registration, hak akses dan operasi tanpa login. Jangan memaksakan Windows Service jika driver memerlukan sesi interaktif.

```text
attendance-bridge/                 # struktur usulan
  src/Bridge.Core/                 # model event, interfaces
  src/Bridge.SolutionP208/         # adapter vendor
  src/Bridge.Storage/              # SQLite outbox
  src/Bridge.Sync/                 # HTTPS, retry, status
  src/Bridge.Windows/              # tray/setup/background host
  tests/
  README.md
```

### Siklus sinkronisasi

1. Hubungkan mesin, baca identitas dan log dengan SDK yang teruji.
2. Normalisasi ID eksternal dan timestamp; jangan mengambil template sidik jari.
3. Simpan event secara durable ke SQLite sebelum memajukan cursor.
4. Buat ID stabil dari ID transaksi native bila tersedia; jika tidak, rancang fingerprint deduplikasi deterministik berdasarkan identitas unit dan atribut log stabil. Uji collision, reset mesin dan transaksi identik; jangan menggunakan UUID baru setiap retry.
5. Kirim event satu per satu sesuai API existing, urut waktu kejadian; interval awal usulan 30 detik, sesuaikan performa SDK.
6. Tandai terkirim hanya setelah acknowledgment yang sesuai. Simpan error dan status pending; retry eksponensial dengan jitter untuk gangguan sementara.
7. Setelah restart, lanjutkan outbox dan rekonsiliasi log mesin. Jangan menghapus log mesin otomatis.

SQLite minimal: `outbox` (event_id unik, external_id, occurred_at, state, attempts, next_retry_at, last_error), `sync_state` (cursor/identitas mesin). Simpan token di Windows Credential Manager/DPAPI sesuai identitas proses; jangan plaintext pada config/log. Batasi akses file lokal, redaksi log, tetapkan retensi dan monitoring kapasitas.

Fallback jika SDK gagal: uji software vendor dan kemampuan ekspor/database yang didukung vendor secara read-only. Jika hanya flashdisk manual, nyatakan otomatisasi end-to-end belum tercapai; jangan menyamarkan impor manual sebagai real-time fingerprint. Minta keputusan sebelum mengubah scope.

## 8. Perubahan frontend

Lokasi: `resources/js/pages/alfar/Workspace.vue` dan `resources/js/components/alfar/` (nama komponen spesifik harus ditemukan dari repo).

- Menu Perangkat: tipe Fingerprint, vendor Solution, model P208 tampil read-only; hilangkan selector jenis/vendor/model dan opsi perangkat lain. Form hanya nama unit, lokasi, identitas, status, token dan mapping sesuai kebutuhan.
- Tampilkan status aktif/nonaktif, terakhir sinkronisasi, pending/error, mapping belum dikenal. Jangan menyebut USB connected dari website tanpa telemetry bridge; last sync bukan bukti koneksi saat ini.
- Absensi Saya: tampilkan jam masuk/pulang, jadwal, keterlambatan, sumber fingerprint dan riwayat; hilangkan tombol QR, scanner, clock WFH dan impor umum dari jalur aktif.
- Pertahankan pengajuan koreksi/cuti/sakit/izin, rekap dan histori dengan label sumber asli. Koreksi harus melalui persetujuan dan audit; tidak menjadi bypass punch mandiri.
- Form profil: jangan tampilkan pilihan metode baru yang bertentangan dengan kebijakan; pertahankan data WFO/WFH lama untuk histori. Jangan menghapus flag existing sebelum analisis dependensi.
- Token perangkat ditampilkan hanya saat dibuat/dirotasi; UI tidak dapat membaca token lama.

## 9. Keamanan dan operasional

Token membuktikan otorisasi adapter, bukan bukti kriptografis bahwa transaksi berasal dari mesin P208. Lock vendor/model di backend adalah kebijakan registrasi, bukan hardware attestation. Verifikasi fisik unit, batasi akses PC bridge dan distribusi token; audit perubahan perangkat, mapping, reprocess dan koreksi. Bila perangkat mendukung metode verifikasi selain jari, konfigurasi perangkat agar hanya fingerprint dan uji apakah log menyediakan kode verifikasi yang dapat dipercaya. Jika kode tidak tersedia, dokumentasikan keterbatasan; jangan mengklaim setiap event terbukti fingerprint.

Tambahkan monitoring backlog, last successful sync, jam mesin meleset, disk penuh, log mesin mendekati kapasitas, token dicabut dan mapping gagal. Heartbeat endpoint opsional merupakan perubahan baru, bukan endpoint existing; gunakan autentikasi yang sama dan jangan samakan heartbeat dengan keberhasilan sinkronisasi.

## 10. Acceptance criteria dan pengujian

- [ ] P208 asli dapat dibaca otomatis melalui jalur vendor yang diuji.
- [ ] Tambah dua unit P208 berbeda berhasil dengan token dan mapping terpisah.
- [ ] Request create/update QR, RFID, face, vendor lain atau model lain ditolak, termasuk superadmin dan request langsung.
- [ ] Perangkat lama noncompliant tidak dapat mengirim event; histori tetap utuh.
- [ ] Endpoint QR/scan/WFH clock/impor umum tidak dapat membuat punch baru setelah cutover; UI konsisten.
- [ ] Token salah, revoked, perangkat inactive, payload rusak dan rate limit diuji.
- [ ] ID `0042` dipetakan benar; ID sama pada dua unit tidak tertukar.
- [ ] Replay, concurrency, crash sebelum/sesudah acknowledgment, restart dan reset cursor tidak menggandakan punch.
- [ ] Internet putus, server 5xx, USB lepas, PC restart dan antrean offline pulih tanpa kehilangan event yang masih tersedia.
- [ ] Shift malam, terlambat, checkout, punch berulang, log terlambat/out-of-order, jadwal ambigu dan mapping hilang diuji.
- [ ] Koreksi berizin diaudit; pengguna biasa tidak dapat membuat punch alternatif.
- [ ] Rekap, KPI, payroll draft, snapshot terbit, role/scope, notifikasi dan histori QR/WFH tetap benar.
- [ ] Tidak ada template biometrik/token plaintext dalam payload, database server atau log.

Jalankan perintah baseline:

```bash
npm run build
npm run types:check
vendor/bin/pint --test
vendor/bin/phpstan analyse --no-progress
php artisan test
```

## 11. Tahapan implementasi dan deployment

1. **P0 — Discovery:** baca source aktual dan migrasi; verifikasi commit produksi, DB engine, kontrak respons API, perangkat, SDK, metode penarikan saat ini dan keputusan WFH/impor/koreksi.
2. **P0 — PoC hardware:** baca log satu unit P208 ke terminal Windows; buktikan pengambilan otomatis dan ID/timestamp stabil. Stop bila tidak berhasil.
3. **P1 — Backend:** policy allowlist, migrasi aditif, validasi ingestion, deduplikasi, audit dan test.
4. **P1 — Bridge:** outbox durable, retry, credential storage, auto-start, monitoring; uji terhadap staging.
5. **P1 — UI:** penguncian perangkat, status sync, penghapusan akses metode lama dari UI dan route sesuai keputusan.
6. **P2 — Pilot:** bandingkan log mesin, raw event dan rekap selama beberapa shift; cek shift malam, payroll dan koreksi.
7. **P2 — Cutover:** backup database/storage, jalankan CI, migrasi terkontrol, daftarkan unit terverifikasi, aktifkan bridge, baru blokir metode lama setelah pilot lulus. Tidak menghapus histori.
8. **P2 — Operasional:** installer, panduan HR/IT, pemantauan, rotasi token dan prosedur rekonsiliasi.

Rollback: hentikan bridge tanpa menghapus outbox; pertahankan event yang sudah diterima, pulihkan versi aplikasi yang kompatibel dengan migrasi aditif. Jangan rollback database secara destruktif. Jika fingerprint gagal saat cutover, gunakan prosedur koreksi administratif berizin dan diaudit; pembukaan kembali metode lama hanya dengan persetujuan manajemen dan deployment terkontrol, bukan toggle superadmin.

## 12. Instruksi untuk developer / coding agent

Implementasikan berdasarkan repo aktual, bukan membuat HRIS baru. Mulai dengan inspeksi read-only atas route, controller, service, migrations, Vue dan feature test. Laporkan gap antara dokumen dan kode. Gunakan nama tabel/endpoint existing. Jangan mengarang SDK atau mengklaim hardware berhasil tanpa tes. Jangan mengubah modul di luar scope kecuali dependensi yang diperlukan dan dijelaskan. Jangan deploy produksi, menjalankan `migrate:fresh`, menghapus data, atau menonaktifkan metode lama sebelum persetujuan kebijakan dan pilot. Sertakan daftar file berubah, migrasi, hasil test, risiko tersisa dan langkah instalasi bridge pada akhir implementasi.

**Deliverable:** patch HRIS fingerprint-only, project bridge terpisah, dokumentasi setup, hasil PoC hardware, test report dan checklist cutover. Dokumen ini hanya spesifikasi update; belum ada perubahan source, server atau perangkat.

## 13. Status implementasi lokal — 25 Desember 2026

Manajemen menyetujui kebijakan fingerprint-only setelah pilot. Mesin dan PC Windows dilaporkan tersedia. Lingkungan pengerjaan saat ini macOS ARM64, belum terhubung langsung dengan PC/mesin produksi. SSH produk sebelumnya ditolak pembatasan jaringan.

### Implementasi yang tersedia

- [x] Policy Laravel untuk mode fingerprint-only (`ATTENDANCE_FINGERPRINT_ONLY`), default false untuk pilot dan diaktifkan melalui konfigurasi deployment setelah pilot; tidak ada toggle admin.
- [x] Validasi registrasi unit P208, serial unik, model/vendor tetap, token hash, mapping dan pemeriksaan ingestion; blokir endpoint QR, scan, WFH clock, impor dan pengajuan WFH baru pada mode strict.
- [x] Migrasi aditif metadata unit dan identitas eksternal event (histori tidak dilabeli otomatis).
- [x] API mengembalikan recorded/duplicate, konflik 409 bila ID yang sama berbeda waktu atau identitas; event historis tanpa external_id hanya dapat dibandingkan berdasarkan waktu. Token/status unit diperiksa ulang dalam transaksi.
- [x] UI registrasi P208 dan status sinkronisasi; mode strict menyembunyikan metode absensi lama dan pilihan akses WFH dari formulir profil.
- [x] Perintah inventaris/cutover yang menonaktifkan perangkat lama yang masih aktif dan merotasi hash tokennya setelah mode strict dan pilot tercatat.
- [x] Core transport Windows dengan SQLite outbox, ID stabil per unit, HTTPS, retry, DPAPI, isolasi antrean per unit dan installer Scheduled Task. Core memakai Python 3.10+ standar library agar dapat diuji di lingkungan lokal, pembaca SDK tetap dapat memakai C#.
- [ ] Adapter native USB `P208Reader.exe` dari SDK resmi belum dibuat karena DLL, manual signature USB dan mesin belum dapat diakses. Installer membutuhkan executable yang sudah teruji dan menolak path yang tidak ada.
- [ ] PoC hardware, integrasi Windows/DPAPI, monitoring perangkat fisik, pengujian staging, instalasi dan cutover produksi.
- [ ] Constraint database bersyarat vendor/model untuk engine produksi belum diterapkan; serial unik sudah menjadi constraint DB dan metadata diperiksa policy server. Engine produksi perlu diketahui.
- [ ] Pending raw event server/reprocess dan dashboard backlog server belum diimplementasikan. HTTP 422/409 dikarantina pada outbox lokal, kemudian dapat di-requeue setelah masalah diperbaiki.
- [ ] Bukti stable native ID setelah reset dan verifikasi kode metode fingerprint dari firmware belum tersedia.

### Temuan vendor

Halaman resmi [Solution P208](https://www.solution.co.id/en/p208.php) mengonfirmasi USB cable/USB disk dan kapasitas 50.000 transaksi. [Dokumentasi SDK Solution](https://www.solution.co.id/sdk.php) mencantumkan P208 dalam ZKEM SDK (ActiveX, termasuk contoh C#). Penjelasan SDK berfokus pada komunikasi jaringan; dokumentasi publik belum menentukan signature pembacaan USB untuk unit ini. SDK dan manual dapat diminta melalui info@solution.co.id. Perlu paket SDK, driver, firmware/bitness Windows dan hasil PoC aktual untuk membuat executable pembaca.

### Instalasi dan cutover yang direncanakan

1. Deploy kode dan migrasi aditif melalui CI saat akses server tersedia; biarkan `ATTENDANCE_FINGERPRINT_ONLY=false` untuk pilot.
2. Verifikasi fisik serial unit, registrasi P208 melalui dashboard dan mapping ID mesin; simpan token hanya di bridge.
3. Buat/uji executable pembaca vendor, lalu ikuti [panduan Windows Attendance Bridge](../attendance-bridge/README.md). Pastikan satu transaksi masuk/pulang dari USB menjadi absensi nyata dan ulangi dengan koneksi terputus/restart.
4. Setelah pilot lulus, set `ATTENDANCE_FINGERPRINT_ONLY=true` pada konfigurasi environment production, refresh cache Laravel dalam deployment yang terkendali.
5. Jalankan `php artisan alfar:fingerprint-cutover` sebagai inventaris read-only. Jalankan `php artisan alfar:fingerprint-cutover --apply` setelah backup, verifikasi unit dan hasil pilot. Perintah mempertahankan histori.
6. Verifikasi HTTP 403 untuk metode lama, 2xx recorded/duplicate untuk unit terverifikasi dan laporan/rekap/payroll. Periksa antrean bridge.

Tidak ada perubahan pada server produksi saat dokumen ini diperbarui. Patch lokal tersedia tetapi belum memenuhi acceptance criteria hardware-native.

### Hasil pemeriksaan lokal

| Pemeriksaan | Hasil |
|---|---|
| Feature test fingerprint + cutover | 5 lulus, 63 assertion |
| Core bridge Python | 4 tes lulus; identitas, retry/restart, konflik, urutan event yang ditahan untuk review |
| TypeScript | Lulus |
| Build frontend | Lulus, warning ukuran chunk |
| Pint file PHP berubah | Lulus |
| Full PHPUnit (sebelum tambahan assertion cutover) | 91 lulus, 3 error karena OpenSpout tidak terinstal di vendor lokal, 3 skipped |
| PHPStan | OpenSpout Reader tidak tersedia di vendor lokal; perlu instalasi dependency Composer sebelum CI penuh |
| Hardware dan production | Belum diuji |

### Permintaan SDK resmi

SDK belum dimiliki. Unduhan publik [Solution](https://www.solution.co.id/download.php) terutama menyediakan brosur; halaman [SDK](https://www.solution.co.id/sdk.php) mengarahkan pelanggan menghubungi info@solution.co.id. Paket yang diperlukan adalah SDK ZKEM khusus P208 dengan driver USB, manual pembacaan transaksi, contoh C#/VB dan informasi firmware serta x86/x64. Software pengelolaan absensi bawaan perlu dibedakan dari SDK untuk integrasi otomatis.

Contoh permintaan ke vendor:

> Kami menggunakan fingerprint Solution P208 dan ingin mengintegrasikan transaksi ke sistem absensi internal melalui PC Windows dan koneksi USB. Mohon paket driver USB dan SDK resmi yang kompatibel dengan P208, manual fungsi read-only download log transaksi, contoh kode C#, format ID transaksi dan waktu serta kebutuhan x86/x64 dan versi firmware. Kami membutuhkan akses pengambilan log otomatis tanpa menghapus data mesin ataupun mengambil template biometrik.

### Validasi ulang setelah akses jaringan tersedia

Dependency OpenSpout berhasil dipasang melalui Composer. Seluruh PHPUnit lulus (94 passed, 3 skipped), PHPStan dalam mode debug, Pint, TypeScript dan build frontend lulus. Build menghasilkan peringatan ukuran chunk Vue. Source produksi sebelum deployment telah diverifikasi melalui SSH pada commit `d86392c`, Laravel 13.42, PHP 8.4.28, database MySQL, zona Asia/Jakarta dan Node 20.20.2. Repositori GitHub tujuan berpindah ke `https://github.com/AlfarButcher/HRIS.git`.

### Deployment production — 25 Desember 2026

Kode aplikasi `a193f14` telah dipush ke [AlfarButcher/HRIS](https://github.com/AlfarButcher/HRIS), branch main, dan CI GitHub lulus. Source yang sama telah di-deploy pada RDW melalui SSH setelah backup MySQL dibuat di direktori privat server. Migrasi `2026_12_25_000006` dan `2026_12_25_000007` telah sukses. Login, health check dan aset frontend baru merespons HTTP 200; request fingerprint tanpa token ditolak 401. Mode produksi adalah pilot (`ATTENDANCE_FINGERPRINT_ONLY=false`).

Remote `origin` pada komputer lokal dan server telah diganti ke `https://github.com/AlfarButcher/HRIS.git`. Server belum dapat menarik commit langsung dari repo privat baru karena GitHub menolak penambahan deploy key dengan pesan `Deploy keys are disabled for this repository`. Deployment ini memakai transfer Git bundle terverifikasi dan aset build lokal. Untuk deployment selanjutnya, kebijakan akses baca organisasi perlu diselesaikan atau transfer bundle dapat digunakan lagi.

Lanjutan dari PC Windows: clone repositori HRIS menggunakan akun GitHub yang memiliki akses, buka folder `attendance-bridge`, ikuti README, pasang SDK/driver P208 dan selesaikan pembaca USB serta pilot. Setelah pilot lulus, lakukan cutover sesuai §13.
