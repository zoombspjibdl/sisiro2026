# Dokumentasi Aplikasi SISIRO
## Sistem Informasi Sertifikasi — BSPJI Bandar Lampung

---

## Daftar Isi

1. [Gambaran Umum](#gambaran-umum)
2. [Peran Pengguna](#peran-pengguna)
3. [Jenis Permohonan](#jenis-permohonan)
4. [Alur Lengkap Sertifikasi](#alur-lengkap-sertifikasi)
5. [Fitur SPM (Standar Pelayanan Minimum)](#fitur-spm)
6. [Fitur Jeda SPM](#fitur-jeda-spm)
7. [Notifikasi WhatsApp](#notifikasi-whatsapp)
8. [Notifikasi Lonceng (In-App)](#notifikasi-lonceng-in-app)
9. [Fitur Tambahan](#fitur-tambahan)
10. [Diagram Status](#diagram-status)
11. [Konfigurasi Teknis](#konfigurasi-teknis)

---

## Gambaran Umum

SISIRO adalah sistem informasi berbasis web untuk mengelola proses sertifikasi SNI di BSPJI Bandar Lampung. Dibangun dengan Django + Unfold Admin, berjalan di port 8001.

- Portal pemohon: `http://36.91.220.133:8001`
- Panel admin: `http://36.91.220.133:8001/admin/`
- WA Gateway: `http://36.91.220.133:8000`

---

## Peran Pengguna

| Peran | Akses | Keterangan |
|---|---|---|
| Pemohon | Portal user (`/formulir/`) | Perusahaan yang mengajukan sertifikasi |
| Admin | Panel admin (`/admin/`) | Staf BSPJI yang memproses permohonan |
| Auditor | Panel admin (terbatas) | Auditor yang ditugaskan melakukan audit |

---

## Jenis Permohonan

| Jenis | Dokumen Wajib | Keterangan |
|---|---|---|
| Sertifikasi Awal | 25 dokumen | Permohonan baru |
| Surveilen | 9 dokumen (1,2,6,7,12,13,14,19,20) | Pemantauan berkala |
| Resertifikasi | 14 dokumen (1-8,10,12-14,19,20) | Perpanjangan sertifikat |

---

## Alur Lengkap Sertifikasi

### Tahap 1 — Registrasi & Login

**Pemohon:**
1. Daftar akun di `/signup/` (nama, email, username, password)
2. Login di `/login/`
3. Setelah login diarahkan ke `/formulir/daftar/`

**Admin/Auditor:**
1. Login di `/login/`
2. Admin diarahkan ke `/admin/core/formulirpermohonan/`
3. Auditor diarahkan ke `/admin/core/penugasanaudit/`

---

### Tahap 2 — Pengisian Formulir Permohonan (Pemohon)

URL: `/formulir/` atau `/formulir/<pk>/step/<0-4>/`

Formulir terdiri dari 5 step:

**Step 0 — Keterangan Umum**
- Pilih jenis permohonan (Sertifikasi Awal / Surveilen / Resertifikasi)
- Pilih jenis industri
- Data pemohon: nama, alamat, telepon, fax, email, kewarganegaraan, jabatan
- Data perusahaan: nama, badan hukum, alamat kantor & pabrik, akte notaris, NPWP, struktur organisasi
- Informasi tambahan: multi lokasi, subkontrak, konsultasi sistem, sertifikasi sebelumnya

**Step 1 — Lingkup Sertifikasi**
- Data produk: komoditi, tipe/jenis, merek dagang, kapasitas produksi, SNI yang digunakan
- Organisasi: diagram bisnis, subkontrak, perintah kerja
- Bahan baku: jenis, spesifikasi, supplier utama
- Proses produksi: diagram alir, tahapan kritis
- Peralatan: mesin produksi, peralatan lab, kerjasama lab independen
- Dokumentasi: dokumen mutu, daftar dokumen induk, sistem manajemen
- Tanda SNI: ilustrasi, tahapan pembubuhan

**Step 2 — Tenaga Kerja**
- Total tenaga kerja, rincian per fungsi (produksi, QC, perawatan, internal auditor, staf)
- Tenaga ahli Indonesia & asing
- Informasi shift kerja

**Step 3 — Pemasaran & Lain-lain**
- Pemasaran lokal, ekspor ASEAN, ekspor negara lain
- Persyaratan mutu pasar
- Volume produksi per tahun (tabel)
- Motivasi sertifikasi (checkbox)

**Step 4 — Tanda Tangan**
- Tempat, tanggal, nama penandatangan, jabatan
- Pernyataan persetujuan
- Submit → status berubah ke DIAJUKAN
- Notifikasi WA otomatis dikirim ke pemohon

---

### Tahap 3 — Verifikasi Awal (Admin)

URL: `/admin/core/formulirpermohonan/`

1. Admin melihat daftar permohonan berstatus DIAJUKAN
2. Buka detail permohonan
3. Ubah status ke DIVERIFIKASI (bulk action atau per item)
4. Tambahkan catatan verifikator jika ada kekurangan
5. Catatan verifikator muncul di notifikasi dan halaman pemohon

Notifikasi admin: permohonan baru diajukan muncul di lonceng 🔔

---

### Tahap 4 — Kaji Ulang Dokumen (Admin)

URL: `/admin/core/kajiulangpermohonan/`

1. Admin membuat entri Kaji Ulang baru, pilih formulir permohonan
2. Sistem otomatis mengisi data perusahaan dari formulir
3. Sistem otomatis membuat checklist dokumen berdasarkan dokumen yang sudah diupload pemohon
4. Admin mengisi checklist: centang Kelengkapan dan Kesesuaian per dokumen
5. Klik Simpan Checklist — status kelengkapan dihitung otomatis
6. Status menjadi Lengkap jika semua item dicentang kelengkapannya
7. Admin mengisi data verifikasi: nama verifikator, jabatan, tanggal
8. Cetak PDF kaji ulang tersedia di list view (kolom Cetak)

Catatan: Dokumen yang ditampilkan di checklist menyesuaikan jenis permohonan (Awal/Surveilen/Resertifikasi)

---

### Tahap 5 — Invoice & Pembayaran

**Admin:**
1. Buka `/admin/core/invoice/` → tambah invoice baru
2. Pilih formulir permohonan, upload file invoice (PDF)
3. Isi catatan invoice jika perlu
4. Simpan → status bayar otomatis MENUNGGU
5. Notifikasi WA otomatis dikirim ke pemohon

**Pemohon:**
1. Notifikasi lonceng 🔔 muncul: "Invoice tersedia"
2. Di timeline permohonan, step Pembayaran aktif dengan tombol Unduh Invoice
3. Pemohon unduh invoice, lakukan pembayaran
4. Upload bukti bayar via tombol Bayar (format PDF/JPG/PNG, maks 5MB)
5. Status berubah ke DIBAYAR

**Admin:**
1. Notifikasi lonceng 🔔: "Bukti bayar diterima"
2. Konfirmasi pembayaran via bulk action "Konfirmasi Pembayaran"
3. Status berubah ke DIKONFIRMASI
4. Notifikasi WA otomatis dikirim ke pemohon

---

### Tahap 6 — Perjanjian Kerja Sama (PKS)

**Admin:**
1. Buka `/admin/core/perjanjiankerjasama/` → tambah PKS baru
2. Pilih formulir permohonan, upload file PKS (PDF)
3. Simpan → status PKS: MENUNGGU_TTD
4. Notifikasi WA otomatis dikirim ke pemohon

**Pemohon:**
1. Notifikasi: "Dokumen PKS tersedia"
2. Di timeline, step PKS aktif dengan tombol Unduh PKS dan TTD
3. Pemohon unduh PKS, tandatangani, upload kembali via modal
4. Status berubah ke DITANDATANGANI

**Admin:**
1. Notifikasi: "PKS sudah ditandatangani"
2. Konfirmasi PKS via bulk action "Tandai PKS Selesai" → status SELESAI
3. Ubah status formulir ke DISETUJUI
4. Notifikasi WA otomatis dikirim ke pemohon

---

### Tahap 7 — Upload Dokumen Pendukung (Pemohon)

URL: `/formulir/<pk>/upload/`

Tersedia setelah status DISETUJUI, AUDIT, atau TERBIT.

1. Pemohon upload dokumen pendukung sesuai jenis permohonan (PDF, maks 3MB per file)
2. Daftar dokumen menyesuaikan jenis permohonan:
   - Sertifikasi Awal: 25 dokumen
   - Surveilen: 9 dokumen
   - Resertifikasi: 14 dokumen
3. Status per dokumen: Terupload / Belum
4. Progress ditampilkan: X diupload, Y/Z wajib

---

### Tahap 8 — Penugasan Audit (Admin)

URL: `/admin/core/penugasanaudit/`

1. Admin membuat penugasan audit baru
2. Pilih formulir permohonan
3. Tentukan:
   - Lead Auditor (berhak isi checklist)
   - Anggota Tim Auditor
   - Petugas Pengambil Contoh
   - Tanggal rencana audit & tanggal pengambilan contoh
   - Lokasi audit
   - Catatan penugasan
4. Status awal: DIJADWALKAN
5. Notifikasi WA otomatis dikirim ke pemohon
6. Ubah status ke BERLANGSUNG saat audit dimulai

Notifikasi auditor: penugasan baru dan audit berlangsung muncul di lonceng 🔔 auditor

---

### Tahap 9 — Pelaksanaan Audit (Auditor)

**Detail Penugasan** — URL: `/penugasan/<pk>/detail/`

Auditor melihat:
- Informasi perusahaan lengkap
- Daftar dokumen pendukung yang diupload pemohon (bisa diunduh)
- Status checklist audit

**Checklist Audit ISO** — URL: `/checklist/<pk>/`

Hanya Lead Auditor yang bisa mengisi:
1. Isi hasil per klausul: Sesuai / Minor / Major / Observasi
2. Tambahkan catatan per item
3. Simpan checklist
4. Tentukan kesimpulan: Lulus / Lulus Bersyarat / Tidak Lulus / Draft
5. Cetak checklist PDF tersedia

**Upload Laporan Audit:**
1. Di detail penugasan admin, section Upload Laporan Audit
2. Upload file laporan audit yang sudah ditandatangani (PDF)
3. Status penugasan diubah ke SELESAI

---

### Tahap 10 — Tindakan Perbaikan

**Pemohon:**
1. Notifikasi: "Tindakan perbaikan diperlukan"
2. Buka halaman tindakan perbaikan: `/tindakan-perbaikan/<penugasan_pk>/`
3. Per temuan (klausul), pemohon:
   - Isi deskripsi tindakan perbaikan
   - Upload bukti perbaikan (foto/dokumen)
   - Submit → status DIAJUKAN

**Auditor/Admin:**
1. Notifikasi auditor: "Tindakan perbaikan perlu diverifikasi"
2. Review di `/admin/core/tindakanperbaikan/`
3. Verifikasi via bulk action: Terima atau Tolak
4. Notifikasi WA otomatis dikirim ke pemohon (diterima/ditolak)
5. Jika ditolak → pemohon revisi dan submit ulang

---

### Tahap 11 — Evaluasi Audit (Admin)

URL: `/evaluasi/` dan `/evaluasi/<formulir_pk>/`

1. Admin membuat evaluasi audit setelah semua tindakan perbaikan selesai
2. Isi:
   - Tanggal evaluasi
   - Kesimpulan evaluasi (teks)
   - Rekomendasi: Terbitkan Sertifikat / Audit Ulang / Tunda
3. Jika rekomendasi Terbitkan → pemohon mendapat notifikasi positif
4. Jika Audit Ulang → pemohon mendapat notifikasi untuk proses ulang

---

### Tahap 12 — Penerbitan Sertifikat (Admin)

1. Ubah status formulir ke TERBIT via bulk action "Tandai: Terbit Sertifikat"
2. Notifikasi WA otomatis dikirim ke pemohon
3. Pemohon melihat step Sertifikat aktif di timeline

---

## Fitur SPM

SPM (Standar Pelayanan Minimum) mengukur waktu penyelesaian permohonan dalam 28 hari kerja.

### Cara Kerja

- Dihitung dari tanggal formulir dibuat hingga hari ini
- Exclude: Sabtu, Minggu, hari libur nasional, dan periode jeda SPM
- Setiap tahap punya batas hari kerja kumulatif:

| Status | Batas Hari Kerja |
|---|---|
| DIAJUKAN | 3 hari |
| DIVERIFIKASI | 8 hari |
| DISETUJUI | 11 hari |
| AUDIT | 23 hari |
| TERBIT/DITOLAK | — (selesai) |

### Indikator Warna

| Warna | Kondisi |
|---|---|
| Hijau | Sisa > 7 hari |
| Kuning | Sisa 4–7 hari |
| Merah | Sisa ≤ 3 hari atau sudah lewat |
| Biru | Sedang dijeda |

### Hari Libur Nasional

URL: `/admin/core/harilibur/`

Admin dapat mengelola daftar hari libur nasional yang akan dikecualikan dari perhitungan SPM. Tersedia juga command import otomatis:

```bash
python manage.py import_hari_libur
```

---

## Fitur Jeda SPM

Jeda SPM memungkinkan admin menghentikan sementara perhitungan waktu SPM untuk suatu permohonan, misalnya saat menunggu dokumen dari pemohon atau kondisi force majeure.

### Cara Menggunakan

**Menjeda SPM:**
1. Di daftar formulir permohonan admin (`/admin/core/formulirpermohonan/`)
2. Kolom Aksi → klik tombol kuning "⏸ Jeda SPM"
3. Isi form jeda: alasan dan tanggal mulai jeda
4. Simpan → SPM berhenti dihitung

**Status Jeda di Kolom Aksi:**
- Badge kuning "⏸ Dijeda sejak [tanggal] — [alasan singkat]" muncul di bawah button utama
- Hover badge untuk melihat alasan lengkap
- Tombol "▶ Resume SPM" muncul di sebelah badge

**Melanjutkan SPM (Resume):**
1. Klik tombol hijau "▶ Resume SPM" di kolom Aksi
2. Modal konfirmasi muncul, menampilkan alasan jeda
3. Klik "Lanjutkan SPM" → jeda berakhir, SPM dilanjutkan dari titik berhenti
4. Hari-hari selama jeda tidak dihitung dalam 28 hari kerja

### Catatan Teknis

- Model: `JedaSPM` di `apps/core/models_jeda_spm.py`
- Jeda aktif = record dengan `selesai_jeda = NULL`
- Satu formulir bisa memiliki beberapa riwayat jeda
- Perhitungan di `apps/core/utils_spm.py` → fungsi `hitung_hari_kerja()` dan `hitung_sla()`

---

## Notifikasi WhatsApp

Sistem mengirim notifikasi WA otomatis ke nomor `telepon_pemohon` pada setiap event penting.

### Konfigurasi

File: `sni_project/settings.py`

```python
WA_API_URL = 'http://localhost:8000/api/send-message'
WA_API_KEY  = 'HeFozqqafCioZWT'       # API key user admin di WA Gateway
WA_SENDER   = '6288287691107'          # Nomor device yang Connected
```

WA Gateway berjalan di port 8000, dikelola terpisah di folder `/home/bspji-node/WhatsApp-Gateway-AI/`.

### Daftar Notifikasi WA

| Event | Trigger | Penerima |
|---|---|---|
| Formulir diajukan | Pemohon submit step terakhir | Pemohon |
| Permohonan disetujui | Admin bulk action "Tandai: Disetujui" | Pemohon |
| Permohonan ditolak | Admin bulk action "Tandai: Ditolak" | Pemohon |
| Invoice tersedia | Admin simpan invoice baru | Pemohon |
| Pembayaran dikonfirmasi | Admin bulk action "Konfirmasi Pembayaran" | Pemohon |
| PKS tersedia | Admin simpan PKS baru | Pemohon |
| Audit dijadwalkan | Admin simpan penugasan audit baru | Pemohon |
| Tindakan perbaikan diterima | Admin bulk action "Terima Tindakan" | Pemohon |
| Tindakan perbaikan ditolak | Admin bulk action "Tolak Tindakan" | Pemohon |
| Sertifikat terbit | Admin bulk action "Tandai: Terbit Sertifikat" | Pemohon |

### Format Nomor

Nomor diambil dari field `telepon_pemohon` di formulir. Sistem otomatis mengkonversi:
- `08xx` → `628xx`
- Karakter non-angka dihapus otomatis

### Penanganan Error

Jika pengiriman WA gagal (device disconnect, timeout, dll):
- Proses utama tetap berjalan normal, tidak ada error ke user
- Error dicatat di log: `sisiro.log`
- Cek status device di: `http://36.91.220.133:8000/admin/`

### File Utility

`apps/core/utils_wa.py` — fungsi-fungsi notifikasi:

```python
from apps.core.utils_wa import kirim_wa

# Kirim pesan custom
kirim_wa('08123456789', 'Pesan Anda di sini')

# Atau gunakan fungsi template yang sudah ada:
notif_permohonan_diterima(formulir)
notif_permohonan_disetujui(formulir)
notif_permohonan_ditolak(formulir)
notif_invoice_tersedia(invoice)
notif_invoice_dikonfirmasi(invoice)
notif_pks_tersedia(pks)
notif_audit_dijadwalkan(penugasan)
notif_sertifikat_terbit(formulir)
notif_tindakan_diverifikasi(tindakan, diterima=True/False)
```

---

## Notifikasi Lonceng (In-App)

Notifikasi real-time di panel admin via ikon lonceng 🔔.

### Admin

| Event | Keterangan |
|---|---|
| Permohonan baru diajukan | Status DIAJUKAN |
| Bukti bayar diterima | Status invoice DIBAYAR, menunggu konfirmasi |
| PKS sudah ditandatangani | Status PKS DITANDATANGANI |
| Tindakan perbaikan diajukan | Status tindakan DIAJUKAN |
| Penilaian kinerja diterima | Pemohon mengisi form penilaian |

### Auditor

| Event | Keterangan |
|---|---|
| Penugasan audit baru | Status DIJADWALKAN |
| Audit sedang berlangsung | Status BERLANGSUNG |
| Checklist belum selesai | Kesimpulan masih DRAFT |
| Tindakan perbaikan perlu diverifikasi | Status tindakan DIAJUKAN |

### Pemohon (via context processor)

| Event | Keterangan |
|---|---|
| Invoice tersedia | Invoice baru diunggah admin |
| Pembayaran dikonfirmasi | Status invoice DIKONFIRMASI |
| PKS tersedia | PKS baru diunggah admin |
| PKS dikonfirmasi | Status PKS SELESAI |
| Audit dijadwalkan | Penugasan audit dibuat |
| Audit berlangsung | Status penugasan BERLANGSUNG |
| Tindakan perbaikan diperlukan | Checklist audit selesai |
| Tindakan perbaikan ditolak | Perlu revisi |
| Evaluasi selesai | Rekomendasi terbitkan/audit ulang |
| Catatan dari verifikator | Ada catatan_verifikator |

---

## Fitur Tambahan

### Dashboard Monitoring (Admin)

URL: `/dashboard/`
- Statistik permohonan per status
- Grafik dan ringkasan aktivitas

### Histori Permohonan (Pemohon)

URL: `/formulir/<pk>/histori/`
- Timeline lengkap semua event: pengajuan, invoice, PKS, audit, tindakan perbaikan, evaluasi
- Urut dari terbaru

### Tracking Status Publik

URL: `/tracking/<pk>/`
- Halaman publik untuk cek status permohonan tanpa login

### Penilaian Kinerja Auditor

URL: `/penilaian/<penugasan_pk>/`
- Pemohon mengisi form penilaian kinerja auditor setelah audit selesai
- Cetak PDF: `/penilaian/<penugasan_pk>/cetak/`

### Cetak PDF

| Dokumen | URL |
|---|---|
| Formulir permohonan | `/formulir/<pk>/cetak/` |
| Kaji ulang permohonan | `/formulir/kaji-ulang/<pk>/cetak/` |
| Checklist audit ISO | `/checklist/print/<checklist_pk>/` |
| Penilaian kinerja | `/penilaian/<penugasan_pk>/cetak/` |

### Alert Sertifikat Kadaluarsa

Di halaman daftar permohonan pemohon, muncul alert otomatis jika:
- Jadwal surveilen sudah dekat (berdasarkan tanggal terbit sertifikat)
- Sertifikat akan kadaluarsa

Warna alert: kuning (peringatan) atau merah (mendesak).

---

## Diagram Status

### Formulir Permohonan

```
DRAFT → DIAJUKAN → DIVERIFIKASI → DISETUJUI → AUDIT → TERBIT
                                     ↓
                                  DITOLAK (bisa dari tahap manapun)
```

### Penugasan Audit

```
DIJADWALKAN → BERLANGSUNG → SELESAI
            ↘ DITUNDA
```

### Invoice

```
MENUNGGU → DIBAYAR → DIKONFIRMASI
```

### PKS

```
MENUNGGU_TTD → DITANDATANGANI → SELESAI
```

### Tindakan Perbaikan

```
DRAFT → DIAJUKAN → DITERIMA
                 ↘ DITOLAK → (pemohon revisi) → DIAJUKAN
```

---

## Konfigurasi Teknis

### Stack

| Komponen | Detail |
|---|---|
| Framework | Django 4.x |
| Admin UI | Unfold Admin |
| Database | SQLite (`db.sqlite3`) |
| Server | Gunicorn, 3 workers, port 8001 |
| Service | systemd (`sisiro.service`) |
| WA Gateway | WhatsApp-Gateway-AI (Laravel), port 8000 |

### Menjalankan Server

```bash
# Start
sudo systemctl start sisiro

# Stop
sudo systemctl stop sisiro

# Restart
sudo systemctl restart sisiro

# Cek status
sudo systemctl status sisiro

# Lihat log
sudo journalctl -u sisiro -f
```

### Migrasi Database

```bash
venv/bin/python manage.py migrate
```

### Collect Static

```bash
venv/bin/python manage.py collectstatic --noinput
```

### Import Hari Libur

```bash
venv/bin/python manage.py import_hari_libur
```

### Log Aplikasi

File: `sisiro.log` di root project.

### Struktur File Penting

```
sisiro/
├── apps/core/
│   ├── models_form.py          # Model FormulirPermohonan
│   ├── models_invoice.py       # Model Invoice
│   ├── models_pks.py           # Model PerjanjianKerjaSama
│   ├── models_audit.py         # Model PenugasanAudit
│   ├── models_checklist.py     # Model ChecklistAuditISO
│   ├── models_tindakan.py      # Model TindakanPerbaikan
│   ├── models_evaluasi.py      # Model EvaluasiAudit
│   ├── models_jeda_spm.py      # Model JedaSPM
│   ├── models_hari_libur.py    # Model HariLibur
│   ├── models_penilaian.py     # Model PenilaianKinerja
│   ├── utils_spm.py            # Kalkulasi SPM & hari kerja
│   ├── utils_wa.py             # Notifikasi WhatsApp
│   ├── admin.py                # Konfigurasi panel admin
│   ├── views.py                # Views portal pemohon
│   └── views_notif.py          # API notifikasi lonceng
├── sni_project/
│   └── settings.py             # Konfigurasi Django + WA Gateway
└── templates/
    ├── core/                   # Template portal pemohon
    └── admin/core/             # Template panel admin
```
