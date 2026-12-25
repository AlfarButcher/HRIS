# Deployment Alfar People

Workflow `.github/workflows/tests.yml` menjalankan build, TypeScript, Pint, PHPStan, dan seluruh feature test. Push ke `main` hanya melakukan deployment jika CI berhasil dan `DEPLOY_ENABLED=true`. Pull request tidak melakukan deployment. Manual run tersedia melalui Actions.

## GitHub Actions → Settings → Secrets and variables

Isi pada **Repository variables**. Variabel ini diperlukan untuk kondisi job CI dan deployment:

| Variable             | Nilai                                                                                                  |
| -------------------- | ------------------------------------------------------------------------------------------------------ |
| `DEPLOY_ENABLED`     | `true` untuk mengaktifkan, `false` untuk menghentikan deployment                                       |
| `DEPLOY_HOST`        | `69.161.221.204` (IP SSH produksi)                                      |
| `DEPLOY_PORT`        | `22` atau port SSH aktual                                                                              |
| `DEPLOY_USER`        | `icad`                                                                                                 |
| `DEPLOY_PATH`        | `/home/icad/web/rdw.biz.id/public_html` (juga menjadi default script)                                  |
| `DEPLOY_KNOWN_HOSTS` | Baris **lengkap** public host key server dalam format OpenSSH `known_hosts`, bukan fingerprint singkat |

Isi pada **environment production → Secrets**:

| Secret           | Isi                                                                                                                                                                                         |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `DEPLOY_SSH_KEY` | Private key OpenSSH khusus deployment, tanpa passphrase untuk proses noninteraktif. Public key pasang pada `~icad/.ssh/authorized_keys` di server. Jangan unggah private key ke repository. |

Untuk port selain 22, entry known_hosts harus menggunakan `[hostname]:port`. Verifikasi host key melalui panel/console server atau saluran tepercaya sebelum menyimpannya. Workflow memakai StrictHostKeyChecking; tidak mengambil dan langsung mempercayai key dari jaringan. Host key RDW telah diverifikasi melalui koneksi SSH yang sudah dipercaya.

Workflow menggunakan GitHub environment `production`. Untuk deployment otomatis, environment tersebut tidak memerlukan approval manual. Kunci SSH khusus Actions telah diuji ke RDW dan disimpan sebagai secret environment, dengan public key beropsi restrict pada authorized_keys server.

## Persiapan server satu kali

1. PHP CLI dan PHP-FPM **8.4.1 atau lebih baru** dengan mbstring, XML/DOM/XMLReader/XMLWriter, zip, fileinfo, PDO dan driver database; Composer 2; Git, Bash, tar serta `flock`. Node.js **22.12+** dan npm digunakan di runner CI untuk build frontend; server menerima aset hasil build.
2. Checkout repositori di `DEPLOY_PATH`, branch `main`. Remote origin adalah `https://github.com/AlfarButcher/HRIS.git`. GitHub Actions mengirim Git bundle commit yang sudah diuji melalui SSH, sehingga server tidak membutuhkan kredensial GitHub. Tidak ada token GitHub yang disalin melalui workflow.
3. Siapkan `.env` production secara manual (jangan commit): `APP_NAME="Alfar People"`, `APP_ENV=production`, `APP_DEBUG=false`, `APP_URL=https://rdw.biz.id`, `APP_TIMEZONE=Asia/Jakarta`, `SESSION_SECURE_COOKIE=true`, `DB_*` dan mail transport perusahaan. Buat database dan user database dengan izin migrasi. SQLite dipakai untuk pengembangan/test; produksi dapat memakai PostgreSQL atau MySQL dengan driver PDO yang sesuai.
4. Dari direktori aplikasi:

    ```bash
    composer install --no-dev --prefer-dist --no-interaction --optimize-autoloader
    php artisan key:generate
    mkdir -p storage/framework/{cache,sessions,views} storage/logs bootstrap/cache
    php artisan migrate --force
    php artisan storage:link
    php artisan alfar:admin --generate
    php artisan optimize
    ```

    `alfar:admin --generate` menghasilkan password sementara acak dan menampilkannya sekali pada console server (simpan aman, jangan jalankan melalui Actions). Tanpa `--generate`, perintah meminta password secara tersembunyi. Perintah ini membuat **superadmin@alfar.id**, dan mewajibkan perubahan password saat login pertama. Perintah berhenti jika akun sudah ada. Tidak ada password bawaan di kode atau workflow. Password minimal 12 karakter dengan huruf dan angka. Akun karyawan dibuat melalui panel internal.

5. Pastikan user `icad` dan PHP-FPM dapat membaca aplikasi dan menulis `storage/` serta `bootstrap/cache/`. Jangan memakai chmod 777. Atur pemilik/grup sesuai konfigurasi panel server.
6. **Document root domain harus `/home/icad/web/rdw.biz.id/public_html/public`.** Front controller adalah `public/index.php`; `.env`, `vendor/`, dan `storage/app/private` tidak boleh diakses melalui web. Pada Nginx gunakan `try_files $uri $uri/ /index.php?$query_string;`. Pastikan HTTPS aktif untuk kamera, sesi aman, dan API perangkat.
7. Verifikasi `https://rdw.biz.id/up`, login, penggantian password awal, dan akses dashboard. Backup database otomatis dilakukan sebelum penerapan rilis melalui helper deployment.

## Yang dilakukan deployment

Runner CI membuat Git bundle dan arsip aset hasil build setelah seluruh check lulus. Job deploy mengambil artifact berumur tujuh hari, mengirimnya ke direktori sementara server melalui SSH dengan host key yang sudah diverifikasi, lalu menjalankan script deployment. Script memakai lock, menolak perubahan tracked/branch selain main, memverifikasi SHA bundle, memastikan fast-forward, membuat backup database privat di home user, maintenance, merge commit, Composer install, salin aset build, optimize:clear, migrate --force, storage:link, optimize, queue:restart, update ref origin/main, lalu up. Job melakukan health check HTTPS pada /up dan /login. Direktori artifact sementara dihapus setelah selesai.

Ini deployment sederhana **di tempat**, dengan downtime singkat. `.env` dan database tidak ditimpa; tidak ada `migrate:fresh`, reset paksa, atau seeder otomatis. Jika langkah gagal setelah maintenance, aplikasi **tetap maintenance** agar perubahan parsial tidak disajikan. Periksa Actions dan log Laravel, perbaiki penyebab, ulangi deployment atau pulihkan backup; jalankan `php artisan up` setelah kondisi konsisten. Tidak ada rollback database otomatis. Backup dipertahankan di ~/backups/alfar-hris; tidak ada penghapusan backup otomatis.

`/up` membuktikan bootstrap Laravel, bukan kesehatan seluruh fitur. Setelah deploy periksa login/dashboard dan database. Jika menggunakan queue untuk email, jalankan worker melalui process manager server. Konfigurasi PHP-FPM/opcache mengikuti panel server; workflow tidak menjalankan sudo atau me-restart layanan lain.

## Fingerprint dan Windows

Deployment otomatis mempertahankan konfigurasi production yang sudah ada. Mode pilot tetap aktif sampai pengujian USB dan SDK P208 selesai. Langkah Windows tersedia di [Attendance Bridge](../attendance-bridge/README.md). Cutover diputuskan melalui environment server setelah pilot lulus, sebagaimana [dokumen update fingerprint](UPDATE-ALFAR-PEOPLE-FINGERPRINT-ONLY.md).
