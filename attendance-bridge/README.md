# Alfar Attendance Bridge — Solution P208

Transport Windows untuk mengirim log mesin ke endpoint Laravel. Core antrean, pemrosesan ulang, deduplikasi, DPAPI dan paket pemasangan disediakan. Pembaca hardware `P208Reader.exe` belum tersedia di repo dan wajib dibuat dari SDK resmi setelah PoC USB. Installer memeriksa file tersebut sebelum memulai.

## Syarat vendor

- Solution P208 terhubung lewat kabel USB ke PC Windows.
- Driver dan ZKEM SDK resmi yang kompatibel dengan firmware dan bitness PC.
- SDK USB diuji untuk membaca log secara otomatis tanpa menghapus log atau mengambil template biometrik.
- Python 3.10+ untuk transport (dipilih karena SQLite dan HTTPS tersedia di pustaka standar, dan core bisa diuji di Mac lokal). Pembaca vendor bisa dibuat sebagai executable C# sesuai SDK.

Vendor menyatakan P208 mendukung komunikasi USB, penyimpanan 50.000 transaksi dan SDK pengembangan. Halaman SDK mencantumkan P208 dalam kelompok ZKEM, tetapi penjelasan koneksi SDK berfokus pada TCP/IP; konfirmasi jalur USB spesifik dengan SDK dan alat asli. [Produk P208](https://www.solution.co.id/en/p208.php) · [SDK resmi](https://www.solution.co.id/sdk.php).

## Kontrak pembaca vendor

Executable menerima konfigurasi SDK lokal yang dibutuhkan untuk satu unit dan melakukan pembacaan read-only. Setiap pemanggilan mengeluarkan seluruh log yang masih tersedia sebagai JSON Lines di stdout, exit 0 hanya apabila pengambilan berhasil. Jangan keluarkan data sensitif atau template biometrik. Gunakan stderr untuk pesan vendor.

```json
{"native_id":"stable-log-42","external_id":"0042","occurred_at":"2026-12-25 08:00:00"}
```

native_id harus diverifikasi unik dan stabil untuk unit, termasuk reset perangkat. Jika SDK tidak mempunyai ID transaksi stabil, desain dan uji identitas deterministik menggunakan atribut native sebelum produksi. Tidak boleh menebak signature SDK. ID karyawan harus string termasuk leading zero. Waktu harus waktu kejadian dalam Asia/Jakarta. Filter `start_at` menentukan awal pilot/pengambilan terkontrol sehingga log lama tidak otomatis menjadi absensi baru.

## Pemasangan setelah PoC

1. Daftarkan unit fingerprint dan nomor seri yang telah diverifikasi di Alfar, berikan token acak unik minimal 40 karakter dan buat mapping ID mesin.
2. Siapkan executable pembaca vendor teruji di PC Windows. Buka PowerShell dari akun Windows yang menggunakan USB.
3. Jalankan installer dari direktori bridge:

```powershell
.\install.ps1 -SerialNumber "P208-A" -AdapterPath "C:\AlfarBridge\P208Reader.exe" -StartAt "2026-12-25 08:00:00"
```

Installer meminta token lewat input tersembunyi, melindunginya dengan DPAPI untuk akun Windows tersebut, menyimpan konfigurasi dan SQLite di LocalAppData, lalu mendaftarkan Scheduled Task yang berjalan saat login (satu unit per task). Jalur executable pembaca harus sesuai hasil PoC. Sesuaikan tanggal awal dan endpoint bila staging.

Status, dari akun Windows yang sama:

```powershell
$dir = "$env:LOCALAPPDATA\AlfarBridge\P208-A"
python "$dir\bridge.py" status --config "$dir\config.json"
python "$dir\bridge.py" requeue --config "$dir\config.json" --event-id "<event-id>"
```

Requeue dilakukan setelah akar masalah mapping, jadwal atau konflik diperbaiki. Event review untuk pengguna yang sama menahan event lebih baru agar urutan punch tidak terbalik. Gangguan jaringan dan 429/5xx diproses ulang dengan backoff. Token invalid diberi jeda lima menit dan perlu dikoreksi. Status server recorded/duplicate baru dianggap sukses. Log yang sudah terkirim dipertahankan dalam SQLite agar pembacaan ulang tidak menggandakan transaksi.

Task menggunakan sesi login pengguna karena dukungan service tanpa login belum dibuktikan. Jangan menghapus file outbox saat upgrade. Backup dan batasi akses direktori LocalAppData. Untuk beberapa unit, jalankan installer terpisah dengan adapter, serial dan token masing-masing.

## Pengujian lokal

```bash
cd attendance-bridge
python3 -m unittest discover -s tests -v
```

Uji core menggunakan data sintetis dan respons API tiruan. Pemasangan Windows, pembacaan USB, SDK, DPAPI, Scheduled Task dan koneksi ke produksi belum diuji di lingkungan Mac.

## Diagnosis sebelum memasang bridge

Setelah software/driver resmi dipasang dan P208 terhubung USB, jalankan `.\diagnose.ps1` untuk memeriksa arsitektur Windows, perangkat dengan nama yang cocok dan kelas SDK yang terdaftar. Hasil ini membantu menentukan bitness dan keberadaan SDK. Pengujian fungsi pembacaan transaksi tetap memerlukan SDK resmi beserta contoh kode; diagnosis ini tidak membaca log mesin.

## Unduh melalui aplikasi

Pada RDW, login dengan akun pengelola perangkat kemudian buka **Kehadiran → Perangkat absensi → Attendance Bridge Windows → Unduh bridge Windows**. Ekstrak paket ZIP dan ikuti README; paket memuat core, installer PowerShell, diagnosis, contoh konfigurasi dan tes. SDK resmi dan executable pembaca USB yang telah diuji masih diperlukan.
