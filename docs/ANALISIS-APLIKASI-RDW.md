# Dokumentasi aplikasi RDW — Alfar People

Tanggal pemeriksaan: 25 Desember 2026 (Asia/Jakarta).

## 1. Identitas dan cakupan pemeriksaan

| Informasi | Hasil |
|---|---|
| Nama aplikasi | Alfar People — Manajemen Kinerja |
| Jenis | Aplikasi internal HR, absensi, penilaian kinerja dan penggajian |
| Domain tujuan | https://rdw.biz.id |
| Target SSH | `icad@69.161.221.204:22` |
| Direktori aplikasi tujuan | `/home/icad/web/rdw.biz.id/public_html` |
| Document root yang disyaratkan | `/home/icad/web/rdw.biz.id/public_html/public` |
| Repositori lokal | `/Users/icad/SistemManajemenKinerja` |
| Remote Git | `https://github.com/karinaacu/Alfar-Absensi.git` |
| Commit lokal yang diperiksa | `d86392c` — Use custom date and time pickers across Alfar forms |
| Bahasa dan zona waktu | Indonesia, Asia/Jakarta |

**Status verifikasi:** koneksi SSH telah dicoba, tetapi lingkungan eksekusi menolak akses jaringan ke port 22 dengan pesan `Operation not permitted`. Autentikasi dan pembacaan server belum terjadi. Repositori lokal mencantumkan domain dan direktori deployment yang persis sama pada `docs/DEPLOYMENT.md` dan `.github/workflows/tests.yml`. Dokumentasi ini merupakan analisis source code lokal yang berkaitan dengan target tersebut. Versi yang sedang berjalan, database produksi, konfigurasi server aktual, kondisi layanan dan data operasional masih belum terverifikasi.

Tidak ada perubahan pada server atau database. Analisis menggunakan kode aplikasi, route, migrasi, konfigurasi non-rahasia, dokumentasi dan daftar pengujian lokal. Nilai kredensial produksi tidak dicantumkan.

## 2. Ringkasan sistem

Alfar People mengelola satu siklus administrasi karyawan, dari pembuatan akun internal dan penempatan organisasi, penjadwalan kerja, pencatatan kehadiran, persetujuan pengajuan, penilaian KPI sampai penerbitan slip gaji. Data organisasi menjadi dasar cakupan akses, jadwal menjadi dasar absensi, absensi dan lembur menjadi input penggajian, sedangkan KPI menghasilkan laporan kinerja tersendiri.

```mermaid
flowchart TD
    A[Divisi dan jabatan] --> B[Akun, profil karyawan, supervisor dan role]
    B --> C[Shift dan jadwal]
    C --> D[Absensi WFO atau WFH]
    D --> E[Rekap dan pengajuan koreksi]
    B --> F[Template KPI dan periode]
    F --> G[Target individu atau tim]
    G --> H[Realisasi dan bukti]
    H --> I[Validasi supervisor]
    I --> J[Review dan publikasi laporan]
    E --> J
    B --> K[Profil gaji]
    B --> L[Pengajuan dan persetujuan lembur]
    E --> M[Draf penggajian]
    K --> M
    L --> M
    M --> N[Hitung ulang dan periksa]
    N --> O[Publikasi slip gaji]
```

## 3. Teknologi dan arsitektur

| Lapisan | Teknologi dari kode |
|---|---|
| Backend | PHP ^8.4.1, Laravel ^13.17 |
| Autentikasi | Laravel Fortify, session, reset password |
| Penghubung backend dan frontend | Inertia.js 3 |
| Antarmuka | Vue 3.5, TypeScript, Tailwind CSS 4, Reka UI, Lucide |
| Build | Vite Plus, npm, Node.js 22.12+ |
| QR | qrcode (pembuatan), ZXing browser (pemindaian kamera) |
| Excel | OpenSpout 4 |
| Waktu | Carbon, Asia/Jakarta |
| Database | Laravel DB Query Builder dan migrasi; SQLite untuk development/test, MySQL atau PostgreSQL dapat digunakan di produksi |
| Pengujian dan kualitas | PHPUnit, PHPStan/Larastan, Pint, vue-tsc |
| Deployment | GitHub Actions, SSH, Bash, Git, Composer, npm |

Aplikasi menggunakan arsitektur monolit Laravel. Browser memperoleh halaman Inertia dan aset Vue dari Laravel. Interaksi form dikirim melalui endpoint HTTP; sebagian fitur memakai respons JSON untuk memuat data dinamis. Controller menangani validasi, otorisasi, transaksi dan memanggil service domain. Data persisten disimpan pada database relasional. Sebagian besar akses tabel bisnis menggunakan `DB::table()`, sedangkan model `User` menangani akun.

```mermaid
flowchart LR
    U[Browser karyawan atau admin] -->|HTTPS / session| W[Web server dan public/index.php]
    F[Adapter fingerprint] -->|HTTPS / Bearer token| W
    W --> R[Laravel routes dan middleware]
    R --> C[Controller]
    C --> S[Service domain dan Access]
    C --> DB[(Database)]
    S --> DB
    C --> P[Bukti KPI privat]
    C --> V[Inertia / Vue / JSON]
    V --> U
```

## 4. Struktur source code

| Lokasi | Tanggung jawab |
|---|---|
| `routes/web.php` | Route dashboard, master data, absensi, KPI, notifikasi, payroll dan fingerprint |
| `routes/settings.php` | Pengaturan profil, password, tampilan |
| `bootstrap/app.php` | Middleware web, pengecualian CSRF fingerprint, health route /up |
| `app/Http/Controllers/Alfar/` | Controller fitur bisnis |
| `app/Http/Middleware/AccountReady.php` | Pemeriksaan akun aktif dan kewajiban ganti password sementara |
| `app/Services/Access.php` | Katalog izin, scope, otorisasi, audit dan pemicu notifikasi |
| `app/Services/Attendance.php` | Penentuan jadwal, masuk/pulang, validasi WFO/WFH, keterlambatan |
| `app/Services/Performance.php` | Perhitungan KPI dan ringkasan kehadiran periode |
| `app/Services/Payroll.php` | Kalkulasi gaji, snapshot, hash kalkulasi dan publikasi |
| `app/Services/ActivityNotifications.php` | Notifikasi aktivitas dari audit dan retensi |
| `resources/js/pages/alfar/Workspace.vue` | Workspace utama/dashboard dan navigasi modul berdasarkan izin |
| `resources/js/components/alfar/` | Komponen QR, scanner, jadwal, rekap, pengajuan, payroll, lembur, notifikasi dan input |
| `resources/js/pages/auth/` | Login dan reset password |
| `database/migrations/` | Evolusi skema database |
| `public/template-absensi.xlsx` | Contoh format impor absensi |
| `tests/Feature/AlfarWorkflowTest.php` | Skenario pengujian alur bisnis |
| `scripts/deploy.sh` | Deployment pada server |
| `.github/workflows/tests.yml` | CI dan deployment bersyarat |

## 5. Pengguna, login dan hak akses

Pendaftaran mandiri publik dinonaktifkan. Akun internal menggunakan domain email `@alfar.id`. Superadmin awal dibuat melalui `php artisan alfar:admin --generate` dan harus mengganti password sementara. Setelah login, middleware memblokir akun nonaktif dan mengarahkan akun dengan password sementara ke halaman penggantian password. Fortify juga menyediakan reset password.

Role dibuat melalui panel dan dihubungkan dengan akun. Permission dan scope diperiksa kembali oleh backend setiap kali tindakan dilakukan. Superadmin aktif memperoleh akses seluruh perusahaan. Nama role seperti HR dan supervisor merupakan contoh konfigurasi, sehingga hak aktual ditentukan oleh grant pengguna.

| Scope | Makna |
|---|---|
| self | Data karyawan yang terkait dengan akun sendiri |
| reports | Bawahan langsung berdasarkan supervisor_id |
| department | Karyawan dalam divisi yang sama |
| all | Seluruh perusahaan |

| Permission | Kegunaan |
|---|---|
| organization.manage | Divisi, jabatan, profil karyawan, shift dan jadwal |
| accounts.manage | Pengelolaan akun |
| roles.manage | Role, grant dan penugasan role |
| attendance.read | Melihat data kehadiran |
| attendance.manage | Pengelolaan/impor absensi |
| attendance.approve | Keputusan pengajuan kehadiran |
| attendance.scan | Pemindaian QR kantor |
| devices.manage | Perangkat dan pemetaan fingerprint |
| kpi.manage | Periode, template dan target KPI |
| kpi.submit | Input realisasi KPI |
| kpi.validate | Validasi realisasi KPI |
| reviews.publish | Review, publikasi dan revisi laporan |
| reports.read | Melihat laporan kinerja |
| payroll.manage | Profil gaji dan pengelolaan draf payroll |
| payroll.publish | Publikasi slip gaji |
| payroll.read | Melihat slip gaji sesuai scope |
| overtime.approve | Keputusan pengajuan lembur |

Contoh pembagian kerja: HR mengelola organisasi, akun, absensi dan template KPI; supervisor memvalidasi bawahan langsung serta meninjau pengajuan; petugas pintu masuk memiliki izin scan; karyawan mengakses absensi, realisasi, pengajuan dan slip sendiri. Pembacaan laporan atau payroll memerlukan grant yang sesuai. Akses administrasi global dan keputusan payroll diperiksa secara terpisah. Persetujuan sendiri dibatasi, dengan pengecualian superadmin pada alur yang mengizinkannya.

## 6. Master data organisasi dan jadwal

Urutan konfigurasi awal:

1. Buat divisi dan jabatan. Jabatan dapat berdiri sendiri; divisi dipilih pada profil karyawan.
2. Buat role serta grant, kemudian akun internal dan password sementara.
3. Hubungkan akun dengan profil karyawan, jabatan, divisi, supervisor, akses WFO/WFH.
4. Buat shift dengan jam mulai, selesai, toleransi keterlambatan dan jendela masuk/pulang.
5. Tetapkan jadwal per karyawan, atau secara massal untuk rentang tanggal dan hari kerja.

Karyawan memiliki ID internal dan identitas unik untuk kompatibilitas data lama. Perubahan penempatan disimpan pada riwayat `placements`. Penghapusan akun, karyawan dan jabatan mengarsipkan data aktif dengan mempertahankan relasi historis. Akun superadmin dan akun sendiri dilindungi. Pemulihan akun terarsip menggunakan password sementara baru dan role dikosongkan.

Jadwal menyimpan salinan waktu dan toleransi shift sehingga perubahan template tidak mengubah jadwal historis. Shift malam mengakhiri jadwal pada tanggal berikutnya. Jadwal massal mendukung maksimum 2.000 karyawan, 366 hari dan 50.000 kombinasi. Penyimpanan atomik dengan batch 500 baris. Jadwal yang punya absensi dilindungi dari penggantian dan penghapusan. Pengguna dapat memilih mempertahankan atau memperbarui jadwal yang belum diabsen.

## 7. Absensi

### 7.1 WFO dengan QR dinamis

```mermaid
sequenceDiagram
    participant E as Karyawan
    participant S as Laravel
    participant P as Petugas pemindai
    participant D as Database
    E->>S: POST /attendance/qr
    S->>D: Simpan hash token terikat karyawan
    S-->>E: QR aktif 15 detik
    E-->>P: Tampilkan QR
    P->>S: POST /attendance/scan
    S->>D: Periksa token, scope, jadwal dan punch
    S->>D: Catat absensi, audit dan notifikasi
    S-->>P: Hasil masuk atau pulang
```

QR pribadi berubah setiap 15 detik, hanya token terbaru yang berlaku, disimpan dalam bentuk hash dan hanya digunakan sekali. Karyawan harus punya profil aktif dan akses WFO. Petugas membuka pemindai kantor dengan izin `attendance.scan`. Kamera laptop, kamera HP dan scanner USB yang berperilaku seperti keyboard dapat digunakan melalui browser. Setiap perangkat/browser memiliki sesi independen.

Backend menentukan masuk atau pulang berdasarkan jadwal dan catatan yang ada. Bawaan jendela masuk terbuka 120 menit sebelum shift dan pulang 240 menit setelah mulai shift (dibatasi durasi shift). Scan berulang setelah masuk perlu menunggu batas pulang dan minimum satu menit. Absensi sangat terlambat atau checkout lewat akhir shift tetap dapat diterima sesuai penentuan jadwal. Jadwal ambigu, punch ganda, token usang dan akses yang tidak sesuai ditolak.

Contoh shift 08.00–17.00: jendela masuk mulai 06.00, pulang mulai 12.00 dengan pengaturan default. Jika toleransi 10 menit dan masuk 08.17, keterlambatan tercatat 7 menit. Durasi parsial dibulatkan ke atas per menit. Untuk shift malam, tanggal kerja mengikuti awal shift.

Koneksi pemindai diperiksa melalui `/up`; hasil pencatatan mengikuti respons server. Tidak ada antrean absensi offline. Kamera browser memerlukan HTTPS atau localhost dan izin kamera. QR yang dibagikan selama masa aktif dapat berpotensi dipakai pihak lain, karena mekanisme tersebut belum membuktikan lokasi fisik.

### 7.2 WFH

Karyawan memilih aksi WFH pada Absensi saya. Akses langsung berlaku jika profil memiliki `allow_wfh`. Karyawan lain harus memperoleh persetujuan pengajuan WFH pada tanggal kerja terkait. Server memeriksa profil, status akun, jadwal, mode absensi dan keabsahan urutan masuk/pulang.

### 7.3 Fingerprint

Integrasi berupa endpoint untuk adapter mesin sidik jari. Daftarkan tipe perangkat fingerprint dan kunci minimal 40 karakter, lalu petakan ID eksternal alat ke profil karyawan. Aplikasi menyimpan hash kunci dan event ID unik untuk mencegah pemrosesan ulang.

```http
POST /api/fingerprint/events
Authorization: Bearer <token-perangkat>
Content-Type: application/json

{
  "external_event_id": "gate-a-000001",
  "external_id": "0042",
  "occurred_at": "2026-11-17 08:00:00"
}
```

Server memvalidasi perangkat aktif, token, identitas, waktu dan jadwal; jenis punch dan tanggal kerja ditentukan otomatis. Event yang sama bersifat idempotent. Driver/protokol alat fisik memerlukan adapter vendor dan belum tersedia pada source yang diperiksa.

### 7.4 Impor Excel

Format .xlsx, sheet pertama, maksimum 2.000 baris dan ukuran 5 MB.

| email | work_date | clock_in | clock_out | mode |
|---|---|---|---|---|
| contoh@alfar.id | 2026-11-17 | 2026-11-17 08:00:00 | 2026-11-17 17:00:00 | wfo |

Format identitas NIK lama masih didukung. Mode wfo atau wfh, kolom jam keluar boleh kosong. Sel menggunakan format teks dengan tanggal YYYY-MM-DD dan waktu YYYY-MM-DD HH:mm:ss. Kesalahan satu baris membatalkan transaksi impor. Server memeriksa pengguna, jadwal, akses, persetujuan dan duplikasi. Data absensi yang sudah ada tidak ditimpa.

### 7.5 Pengajuan, rekap dan koreksi

Jenis pengajuan meliputi WFH, koreksi absensi, cuti, sakit dan izin. Pengajuan masuk sebagai pending. Supervisor dengan permission dan scope yang tepat meninjau alasan, waktu koreksi dan memberikan keputusan/catatan. Jadwal serta catatan yang relevan diperbarui sesuai jenis pengajuan yang disetujui. Koreksi merekam data sebelum dan sesudah, aktor dan alasan.

Rekap menggunakan filter tanggal (maksimal 366 hari), pencarian nama/divisi/jabatan, scope dan pagination. Kalender menampilkan status hadir, alfa, sakit, izin/cuti. Jadwal masa depan atau shift yang belum selesai tidak semestinya dinilai alfa pada rekap. Laporan KPI memiliki ringkasan absensi periode tersendiri di service Performance.

## 8. KPI dan penilaian kinerja

```mermaid
stateDiagram-v2
    [*] --> planning
    planning --> active: Aktivasi setelah target siap
    active --> review: Mulai evaluasi
    review --> closed: Semua review individu telah terbit
```

1. Administrator membuat template KPI per jabatan dengan nama, satuan, sumber data, arah penilaian, level individu/tim dan batas skor.
2. Buat periode planning, target individu beserta bobot atau target tim per divisi/shift.
3. Aktivasi periode mengunci definisi, target dan bobot. Bobot individu harus total 100%.
4. Karyawan/evaluator yang memiliki izin input mengirim realisasi, catatan dan bukti. Bukti wajib PDF/JPG/JPEG/PNG/XLSX, maksimal 10 MB, disimpan privat.
5. Supervisor memeriksa bukti dan menetapkan validated atau mengembalikan realisasi untuk perbaikan.
6. Pada tahap review, evaluator menulis analisis, rencana tindak lanjut dan tanggal peninjauan. Publikasi memerlukan KPI individu dan tim terkait lengkap.
7. Laporan terbit menyimpan snapshot. Karyawan dapat merespons. Revisi publikasi memerlukan alasan dan terekam dalam audit.
8. Tutup periode sesudah seluruh review individu yang diperlukan terbit.

Rumus:
- Arah higher: min(score_cap, actual / target × 100).
- Arah lower: min(score_cap, target / actual × 100). Jika actual = 0, gunakan score_cap.
- Batas bawaan 120%; target positif dan realisasi minimal nol.
- Skor individu = Σ(skor KPI × bobot) / 100, hanya bila semua tervalidasi dan bobot total 100%.
- KPI tim ditampilkan terpisah; rekap kehadiran juga terpisah.

Contoh: KPI A skor 110, bobot 60%; KPI B skor 90, bobot 40%; nilai individu = 102. Jika KPI B belum tervalidasi, hasilnya Belum Lengkap. Koreksi sumber setelah publikasi tidak mengubah snapshot sampai dilakukan publikasi revisi.

## 9. Lembur dan penggajian

### 9.1 Lembur

Karyawan mengajukan tanggal kerja, jam awal/akhir, menit istirahat dan alasan. Durasi bersih harus positif dan maksimal 24 jam. Lembur tidak boleh bertumpuk dengan pengajuan aktif lain. Jam kerja reguler dikecualikan. Pengajuan pada hari tanpa jadwal perlu ditinjau atasan. Peninjau dengan `overtime.approve` menggunakan scope yang sesuai, mengambil keputusan setelah periode lembur berakhir dan menyertakan catatan. Hanya lembur approved menjadi input payroll.

### 9.2 Penggajian

1. Tetapkan profil gaji pokok dan komponen pendapatan/potongan per karyawan.
2. Buat periode payroll, tanggal pembayaran dan daftar karyawan. Rentang periode untuk karyawan yang sama tidak boleh tumpang tindih.
3. Tetapkan batas Safe/Warning, menit bebas potongan, tarif keterlambatan, plafon potongan opsional dan tarif lembur.
4. Hitung draf dari gaji, keterlambatan, lembur approved dan penyesuaian khusus periode.
5. Periksa draf dan lakukan hitung ulang jika sumber berubah. Setiap penyesuaian memerlukan alasan.
6. Pengguna dengan hak publikasi mengonfirmasi penerbitan. Sistem memeriksa tanggal periode, shift yang belum selesai, kelengkapan tarif/profil, lembur tertunda, gaji bersih dan hash sumber.
7. Slip terbit tersedia untuk karyawan, dapat dicetak atau disimpan sebagai PDF melalui browser. Snapshot slip terkunci setelah terbit; koreksi pembayaran berikutnya melalui penyesuaian periode berikutnya.

| Perhitungan | Rumus |
|---|---|
| Menit terlambat | Σ late_minutes absensi selama periode |
| Zona | Safe ≤ batas safe; Warning di atas safe sampai batas warning; Red di atas batas warning |
| Potongan terlambat | max(0, total menit - menit bebas) × tarif per menit; dibatasi plafon bila disediakan |
| Gaji lembur | menit approved × tarif per jam / 60, dibulatkan ke rupiah terdekat |
| Bruto | Gaji pokok + komponen pendapatan + lembur |
| Total potongan | Komponen potongan + potongan keterlambatan |
| Neto | Bruto - total potongan |

Contoh ilustratif: gaji pokok Rp4.000.000, tunjangan Rp300.000, lembur 120 menit × Rp30.000 per jam, terlambat 35 menit dengan bebas 10 menit dan tarif Rp1.000/menit, serta potongan lain Rp100.000. Bruto Rp4.360.000, potongan Rp125.000, neto Rp4.235.000. Angka merupakan contoh hitung, bukan aturan perusahaan.

Zona merupakan indikator. Tarif, pajak, komponen dan kebijakan perusahaan diinput secara eksplisit. Slip tidak membuktikan transfer bank. Karyawan dapat membaca slip terbitnya sendiri; administrator akun tidak otomatis dapat melihat gaji.

## 10. Dashboard, pengawasan dan notifikasi

- Dasbor menampilkan ringkasan sesuai hak pengguna, periode KPI, nilai, kepatuhan jadwal dan tindak lanjut.
- Perlu ditindaklanjuti menampilkan keterlambatan, jam pulang lewat akhir shift, catatan absensi bermasalah, pengajuan pending serta KPI belum lengkap. Rentang kehadiran default 30 hari dan maksimum 62 hari.
- Pusat persetujuan menyatukan pengajuan WFH, koreksi, cuti, sakit, izin, lembur dan KPI. Data dipaginasi dan dapat dicari; keputusan menggunakan endpoint domain terkait.
- Notifikasi pribadi dicatat dari aktivitas audit yang relevan, antara lain absensi, jadwal, pengajuan, keputusan, KPI, dan penerbitan laporan/slip. Retensi menyimpan 200 notifikasi terbaru per akun. Pengguna dapat membaca dan menghapus notifikasi miliknya. Penghapusan notifikasi tidak menghapus absensi atau audit.
- Audit menyimpan aktor, aksi, subjek, before/after, alasan dan timestamp. Workspace superadmin menampilkan hingga 100 audit terbaru.
- Antarmuka memakai toast untuk hasil proses, dialog konfirmasi untuk penghapusan/publikasi, pemilih tanggal dan dropdown yang konsisten.

## 11. Model database

Tabel berikut diidentifikasi dalam migrasi lokal. Skema produksi belum diperiksa.

| Kelompok | Tabel | Data dan relasi |
|---|---|---|
| Autentikasi | users | Nama, email, password hash, aktif, superadmin, must_change_password, deleted_at |
| Autentikasi | password_reset_tokens, sessions | Token reset dan sesi |
| Organisasi | departments, positions | Master divisi/jabatan; jabatan dapat berdiri sendiri setelah migrasi |
| Organisasi | employees | user_id unik, nik/internal ID unik, position_id, department_id, supervisor_id, izin WFO/WFH, arsip |
| Organisasi | placements | Riwayat jabatan, divisi, supervisor, tanggal berlaku |
| Akses | roles, role_grants, role_user | Role, permission-scope unik per role, relasi many-to-many akun |
| Jadwal | shifts | Jam awal/akhir, toleransi, jendela absensi |
| Jadwal | schedules | employee_id, shift_id, work_date, snapshot jam dan toleransi; unik per karyawan/tanggal kerja |
| Absensi | attendances | Masuk, pulang, mode, sumber, status, late_minutes, early_minutes; unik per karyawan/tanggal |
| Absensi | requests | Jenis pengajuan, alasan, tanggal, payload, status, peninjau dan catatan |
| QR | qr_tokens, qr_uses | Hash token, pemilik, waktu kedaluwarsa dan riwayat pemakaian |
| Perangkat | devices, device_employees, device_events | Tipe/kunci hash, mapping ID eksternal, event ID unik per perangkat |
| KPI | periods | Rentang tanggal dan status planning/active/review/closed |
| KPI | metrics | Definisi, jabatan, satuan, arah, level, sumber, score_cap |
| KPI | targets | Periode, metric, karyawan atau divisi/shift, target, bobot, snapshot definisi JSON |
| KPI | submissions | Satu realisasi per target, actual, bukti, catatan, status, pengirim dan validator |
| KPI | reviews | Satu review per karyawan/periode, analisis, tindak lanjut, status, snapshot JSON, revisi, tanggapan |
| Payroll | salary_profiles | Satu profil per karyawan, gaji pokok dan komponen JSON |
| Payroll | overtime_requests | Tanggal, jam, istirahat, durasi bersih, status dan peninjau |
| Payroll | payroll_runs | Periode, kebijakan zona dan tarif, status, penerbit |
| Payroll | payroll_items | Satu item per karyawan/run, adjustments, snapshot dan source_hash |
| Pengawasan | audit_logs, employee_notifications | Riwayat perubahan dan aktivitas per akun |
| Infrastruktur | cache, cache_locks, jobs, job_batches, failed_jobs | Fasilitas cache dan queue Laravel |

```mermaid
erDiagram
    USERS ||--o| EMPLOYEES : owns
    DEPARTMENTS ||--o{ EMPLOYEES : groups
    POSITIONS ||--o{ EMPLOYEES : assigned
    EMPLOYEES ||--o{ EMPLOYEES : supervises
    EMPLOYEES ||--o{ PLACEMENTS : history
    EMPLOYEES ||--o{ SCHEDULES : scheduled
    SHIFTS ||--o{ SCHEDULES : defines
    EMPLOYEES ||--o{ ATTENDANCES : records
    EMPLOYEES ||--o{ REQUESTS : submits
    USERS ||--o{ ROLE_USER : receives
    ROLES ||--o{ ROLE_USER : assigns
    ROLES ||--o{ ROLE_GRANTS : grants
    POSITIONS ||--o{ METRICS : defines
    PERIODS ||--o{ TARGETS : contains
    METRICS ||--o{ TARGETS : specifies
    EMPLOYEES o|--o{ TARGETS : individual
    TARGETS ||--o| SUBMISSIONS : realized
    EMPLOYEES ||--o{ REVIEWS : evaluated
    PERIODS ||--o{ REVIEWS : groups
    EMPLOYEES ||--o| SALARY_PROFILES : paid
    EMPLOYEES ||--o{ OVERTIME_REQUESTS : requests
    EMPLOYEES ||--o{ PAYROLL_ITEMS : receives
    PAYROLL_RUNS ||--o{ PAYROLL_ITEMS : contains
```

Constraint unik, foreign key, transaksi database dan row lock dipakai pada alur penting untuk mengurangi duplikasi dan inkonsistensi. Snapshot JSON digunakan untuk mempertahankan definisi target, laporan terbit dan slip gaji.

## 12. Peta endpoint utama

Semua endpoint bisnis berikut menggunakan middleware auth kecuali fingerprint. Login, reset password dan pengaturan akun berasal dari Fortify/route settings. POST/PATCH/DELETE web mengikuti CSRF Laravel; fingerprint menggunakan bearer token.

| Method / path | Controller & fungsi |
|---|---|
| GET /, /dashboard | Redirect root dan Workspace oleh WorkController |
| GET, POST /password/change | PasswordController, perubahan password sementara |
| POST /manage/{entity} | ManageController, operasi master data |
| DELETE /manage/{entity}/{id} | DeleteController, arsip/penghapusan yang diizinkan |
| POST /schedules/bulk | ScheduleController, jadwal massal |
| GET /employees/{id}/calendar | ScheduleController, kalender |
| DELETE /employees/{id}/schedules | ScheduleController, hapus jadwal |
| POST /attendance/qr | AttendanceController, token QR pribadi |
| POST /attendance/scan | AttendanceController, scan kantor |
| POST /attendance/clock | AttendanceController, WFH |
| POST /attendance/requests | AttendanceController, pengajuan |
| POST /attendance/requests/{id}/decide | AttendanceController, keputusan |
| POST /attendance/import | AttendanceController, impor XLSX |
| GET /attendance/report | AttendanceReportController, rekap |
| POST /api/fingerprint/events | AttendanceController, event perangkat |
| POST /targets/{id}/submit | WorkController, realisasi KPI |
| POST /targets/{id}/validate | WorkController, validasi |
| POST /targets/{id}/correct | WorkController, koreksi realisasi |
| POST /reviews | WorkController, simpan/publikasi review |
| POST /reviews/{id}/respond | WorkController, respons karyawan |
| GET /evidence/{id} | WorkController, download bukti privat |
| GET /action-center | ActionCenterController, tindak lanjut dan persetujuan |
| GET /overtime | OvertimeController, daftar |
| POST /overtime | OvertimeController, pengajuan |
| POST /overtime/{id}/decide | OvertimeController, keputusan |
| GET /attendance/lateness | PayrollController, akumulasi terlambat |
| GET /payroll | PayrollController, workspace payroll |
| POST /payroll/profiles/{id} | PayrollController, profil gaji |
| POST /payroll/runs | PayrollController, buat periode |
| GET /payroll/runs/{id} | PayrollController, detail |
| DELETE /payroll/runs/{id} | PayrollController, hapus draf |
| POST /payroll/runs/{id}/policy | PayrollController, atur kebijakan |
| POST /payroll/runs/{id}/recalculate | PayrollController, kalkulasi ulang |
| POST /payroll/items/{id} | PayrollController, penyesuaian |
| POST /payroll/runs/{id}/publish | PayrollController, publikasi |
| GET /payroll/slips | PayrollController, slip terbit |
| GET /payroll/slips/{id}/print | PayrollController, cetak slip |
| GET /notifications, /notifications/feed | NotificationController, daftar dan polling |
| PATCH /notifications/{id}/read | NotificationController, tandai dibaca |
| POST /notifications/read-all | NotificationController, baca semua |
| DELETE /notifications, /notifications/{id} | NotificationController, hapus semua/satuan |
| GET /up | Health check bootstrap Laravel |

Entity master yang ditangani ManageController mencakup departments, positions, shifts, accounts, employees, schedules, roles, role-users, periods, period-status, metrics, targets, devices dan device-mappings.

## 13. Keamanan dan integritas operasional

- Autentikasi sesi, middleware akun aktif, perubahan wajib password sementara.
- Pemeriksaan izin dan scope server untuk tindakan dan pengambilan data. Catatan laporan draft dan informasi penggajian dilindungi sesuai peran.
- Password, token QR serta token fingerprint disimpan dalam bentuk hash sesuai mekanisme yang digunakan.
- CSRF diterapkan pada route web; endpoint fingerprint dikecualikan dan menggunakan token perangkat.
- Rate limit terpisah untuk penerbitan QR, pemindaian, fingerprint, WFH dan perubahan password.
- Bukti KPI disimpan privat; download melalui route yang memeriksa akses. Slip dilindungi scope dan header tanpa cache.
- Transaksi, constraint unik, row lock dan idempotensi melindungi pencatatan absensi, impor, jadwal dan kalkulasi terkait.
- Audit merekam perubahan sensitif. Notifikasi tidak memuat password atau nominal gaji untuk akun lain.
- Target deployment menggunakan HTTPS dan document root hanya direktori public. File .env, vendor dan storage privat perlu berada di luar cakupan yang dilayani web.

Keberlakuan pengaturan HTTPS, permission filesystem, session cookie, debug, backup dan isolasi file sensitif pada server produksi memerlukan pemeriksaan langsung.

## 14. Deployment dan operasional

Panduan lengkap pengaturan variabel dan secret ada dalam [DEPLOYMENT.md](DEPLOYMENT.md).

Workflow GitHub Actions melakukan build, TypeScript check, Pint, PHPStan serta feature test sebelum deployment. Deployment hanya berjalan untuk main jika konfigurasi `DEPLOY_ENABLED=true` dan CI berhasil, atau melalui konfigurasi manual workflow yang berlaku. SSH memakai host key yang sudah diverifikasi dan private deploy key.

Script deployment menggunakan lock, memeriksa branch main dan tracked changes, fetch commit yang diuji CI, maintenance mode, fast-forward, instalasi dependency, build aset, migrasi database, storage link, optimasi, restart queue dan mengaktifkan aplikasi kembali.

Deployment dilakukan di checkout yang sama. Jika gagal setelah maintenance mode, aplikasi dapat tetap maintenance sampai perbaikan dilakukan. Tidak ada rollback database otomatis. Backup database dan storage bukti KPI perlu dikelola di server. Worker queue, mail, PHP-FPM dan database production juga merupakan bagian operasional server.

### Pemeriksaan produksi yang masih tertunda

Setelah akses SSH tersedia, informasi berikut diperlukan untuk melengkapi dokumentasi dengan keadaan aktual:

- Commit server, branch, status checkout dan kecocokan file dengan repositori lokal.
- PHP CLI/FPM, Node, Composer, ekstensi PHP dan versi dependency aktual.
- Document root, HTTPS, konfigurasi web server, permission storage.
- Jenis database, status migration, cache/session/queue/mail driver tanpa menampilkan rahasia.
- Health route, status worker, log error terkini tanpa mencatat data pribadi atau kredensial.
- Konfigurasi role dan jumlah entitas secara agregat bila diperlukan, tanpa menyalin data gaji atau data pribadi.
- Kondisi backup dan kemampuan pemulihan.

Contoh perintah diagnosis read-only setelah SSH dapat diakses:

```bash
cd /home/icad/web/rdw.biz.id/public_html
pwd
git rev-parse --short HEAD
git branch --show-current
git status --short
php -v
composer --version
node --version
php artisan --version
php artisan migrate:status
php artisan route:list --except-vendor
php artisan about --only=environment
curl -I https://rdw.biz.id/up
```

Perintah ini belum dijalankan pada server karena hambatan koneksi.

## 15. Pengujian dan batas fitur

Source memuat pengujian otomatis yang mencakup domain akun, password sementara, akses bawahan langsung, siklus QR dan perangkat, WFH, shift malam, impor atomik, bobot KPI, publikasi/revisi, notifikasi, penjadwalan massal, arsip, pusat persetujuan, payroll, lembur dan rekap.

Perintah lokal yang didokumentasikan proyek:

```bash
npm run build
npm run types:check
vendor/bin/pint --test
vendor/bin/phpstan analyse --no-progress
php artisan test
```

Daftar skenario di atas ditinjau dari source test. Hasil pengujian server aktif belum diketahui.

Batas fitur yang dinyatakan dalam kode/dokumentasi saat ini:

- Adapter fisik fingerprint perlu dikembangkan untuk protokol vendor.
- QR dinamis belum membuktikan lokasi fisik; pemindai membutuhkan koneksi jaringan.
- Belum ada kalender libur massal, coaching terstruktur dan reminder otomatis yang dinyatakan sebagai fitur lanjutan.
- Skor KPI dan kehadiran terpisah; belum ada skor kinerja-kehadiran gabungan.
- Ekspor laporan KPI PDF khusus belum tersedia; slip payroll dapat dicetak melalui browser.
- Payroll menggunakan tarif dan komponen masukan perusahaan; belum ada otomatisasi pembayaran bank atau mesin pajak berdasarkan aturan hukum.
- Workspace dashboard membatasi beberapa daftar besar, sedangkan rekap dan antrean tertentu menyediakan pagination khusus.

## 16. Referensi source lokal

- [README proyek](../README.md)
- [Panduan deployment](DEPLOYMENT.md)
- [Routes web](../routes/web.php) dan [settings](../routes/settings.php)
- [Controller bisnis](../app/Http/Controllers/Alfar/)
- [Service Access](../app/Services/Access.php), [Attendance](../app/Services/Attendance.php), [Performance](../app/Services/Performance.php), [Payroll](../app/Services/Payroll.php)
- [Migrasi database](../database/migrations/)
- [Workspace Vue](../resources/js/pages/alfar/Workspace.vue) dan [komponen](../resources/js/components/alfar/)
- [Feature test alur bisnis](../tests/Feature/AlfarWorkflowTest.php)
- [Workflow CI/CD](../.github/workflows/tests.yml) dan [script deployment](../scripts/deploy.sh)

**Kesimpulan:** source lokal menunjukkan bahwa RDW memiliki rancangan deployment untuk Alfar People, sistem internal manajemen SDM dengan absensi, KPI, pengawasan, lembur serta penggajian. Analisis alur dan arsitektur telah disusun dari implementasi lokal. Identitas versi dan kondisi produksi akan dapat dipastikan setelah terdapat akses SSH ke target.

## 17. Pembaruan verifikasi production — 25 Desember 2026

SSH berhasil setelah akses lingkungan diberikan. Server mengonfirmasi Laravel 13.42.0, PHP 8.4.28, environment production, debug off, zona Asia/Jakarta dan database MySQL. Remote Git kini `https://github.com/AlfarButcher/HRIS.git`. Kode fingerprint-only commit `a193f14` telah di-deploy dalam mode pilot, kedua migrasi metadata fingerprint sukses, dan health check serta login merespons HTTP 200. Rincian lanjutan tersedia di [UPDATE-ALFAR-PEOPLE-FINGERPRINT-ONLY.md](UPDATE-ALFAR-PEOPLE-FINGERPRINT-ONLY.md).
