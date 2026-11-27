# Catatan Inovasi — SISIRO (Sistem Informasi Sertifikasi BSPJI Bandar Lampung)

Catatan untuk mengisi Matriks Rekapitulasi Inovasi Pelayanan.
Sumber: `DOKUMENTASI_APLIKASI.md`, `apps/core/urls.py`, struktur kode aplikasi.

---

## 1. Menu & Fitur yang Sudah Ada

### Portal Pemohon (`/`)
- Signup, Login, Logout
- Formulir permohonan 5 step (Keterangan Umum, Lingkup, Tenaga Kerja, Pemasaran, TTD)
- Daftar permohonan & detail
- Upload dokumen pendukung (PDF, sesuai jenis permohonan)
- Upload bukti bayar
- Upload PKS yang sudah ditandatangani
- Tindakan perbaikan (input + upload bukti)
- Tracking status publik (tanpa login) — `/tracking/<pk>/`
- Histori permohonan (timeline)
- Ajukan surveilen
- Penilaian kinerja auditor (+ cetak PDF)
- Cetak PDF formulir & kaji ulang

### Panel Admin (`/admin/`)
- Manajemen formulir permohonan (verifikasi, jeda SPM, bulk action status)
- Kaji ulang permohonan (checklist dokumen otomatis per jenis permohonan)
- Invoice & konfirmasi pembayaran
- Perjanjian Kerja Sama (PKS)
- Penugasan audit (assign lead/anggota/PPC)
- Evaluasi audit
- Cetak sertifikat (reguler + SIINAS)
- Manajemen hari libur nasional
- Dashboard monitoring

### Panel Auditor
- Detail penugasan + akses dokumen pemohon
- Checklist audit ISO (Sesuai/Minor/Major/Observasi + catatan)
- Cetak checklist PDF
- Verifikasi tindakan perbaikan
- Laporan auditor + cetak PDF
- Berita Acara penugasan + label contoh (cetak)
- Upload BA yang sudah ditandatangani

### TTD Digital (eSign)
- Pengajuan TTD, sign per dokumen, sign massal, koordinat TTD, download

### Otomatisasi & Notifikasi
- Notifikasi WhatsApp otomatis di 10 event penting (ajukan, invoice, PKS, audit, sertifikat, dll)
- Notifikasi lonceng 🔔 in-app (admin, auditor, pemohon)
- Kalkulasi SPM otomatis (28 hari kerja, exclude hari libur)
- Indikator warna SPM (hijau/kuning/merah/biru)
- Jeda SPM (pause/resume untuk force majeure)
- Alert sertifikat akan kadaluarsa di portal pemohon

---

## 2. Kelebihan Sistem

| Aspek | Kelebihan |
|---|---|
| Cakupan workflow | End-to-end: pengajuan → sertifikat terbit, semua tahap di satu sistem |
| Multi-role | Pemohon, Admin, Auditor, PPC — terpisah aksesnya |
| Multi-jenis permohonan | Sertifikasi Awal / Surveilen / Resertifikasi, dokumen wajib berbeda otomatis |
| Otomatisasi notifikasi | WA + lonceng — kurangi telepon/email manual |
| SLA terukur | SPM 28 hari kerja terkomputasi, dengan jeda + libur nasional |
| Anti-fraud TTD | eSign digital + koordinat tanda tangan |
| Tracking publik | Pemohon bisa cek status tanpa login |
| Cetak PDF lengkap | Formulir, kaji ulang, checklist, BA, sertifikat — terstandardisasi |
| Penilaian kinerja auditor | Feedback loop dari pemohon untuk evaluasi auditor |
| Integrasi WA Gateway | Memanfaatkan device WA sendiri, biaya komunikasi rendah |

---

## 3. Ide Inovasi yang BERBEDA (belum ada di sistem)

Berikut kandidat inovasi yang siap ditulis ke matriks. Untuk setiap ide, sudah dirumuskan dalam format kolom matriks.

### A. QR Code Verifikasi Keaslian Sertifikat SNI

| Kolom | Isi |
|---|---|
| Isu/Permasalahan | Pemalsuan sertifikat SNI sulit dideteksi pihak ketiga (importir/distributor/dinas) tanpa menghubungi BSPJI |
| Inovasi | **Sertifikat SNI Ber-QR Verifikasi Publik** |
| Deskripsi Singkat | Sertifikat yang diterbitkan SISIRO disematkan QR code unik. QR tersebut mengarah ke halaman verifikasi publik yang menampilkan status keabsahan, masa berlaku, lingkup sertifikasi, dan nama perusahaan |
| Kondisi Sebelum Adanya Inovasi | Verifikasi keaslian sertifikat hanya bisa dilakukan dengan menghubungi BSPJI via telepon/email, memakan waktu & sulit bagi pihak ketiga |
| Dampak Setelah Inovasi | Verifikasi keaslian sertifikat instan oleh siapa pun (3 detik scan QR); mencegah peredaran sertifikat palsu; meningkatkan kepercayaan pasar |

### B. Sistem Pengaduan & Whistleblower (WBS)

| Kolom | Isi |
|---|---|
| Isu/Permasalahan | Belum ada kanal resmi & terstruktur bagi pemohon/publik untuk mengadukan dugaan pelanggaran integritas auditor atau proses sertifikasi (persyaratan akreditasi KAN/SNI ISO 17065) |
| Inovasi | **SISIRO WBS — Whistleblower & Pengaduan Online** |
| Deskripsi Singkat | Kanal pengaduan online di portal SISIRO, dapat diakses publik (anonim atau dengan identitas), dengan pelacakan tindak lanjut & jaminan kerahasiaan |
| Kondisi Sebelum Adanya Inovasi | Pengaduan hanya via surat resmi/telepon, tidak terdokumentasi sistematis, sulit ditelusuri |
| Dampak Setelah Inovasi | Memenuhi persyaratan akreditasi KAN; mempercepat respons pengaduan; meningkatkan akuntabilitas & integritas lembaga sertifikasi |

### C. Reminder Surveilen & Resertifikasi Otomatis Berjenjang

| Kolom | Isi |
|---|---|
| Isu/Permasalahan | Pemohon sering lupa jadwal surveilen tahunan → sertifikat berisiko dicabut karena terlambat surveilen |
| Inovasi | **Auto-Reminder Surveilen 3 Tahap via WhatsApp** |
| Deskripsi Singkat | Sistem mengirim WA otomatis 60 hari, 30 hari, dan 7 hari sebelum jadwal surveilen / kadaluarsa sertifikat, lengkap dengan link langsung ke form ajukan surveilen |
| Kondisi Sebelum Adanya Inovasi | Hanya ada alert visual di portal (perlu pemohon login dulu); tidak ada pengingat aktif → banyak pemohon terlambat |
| Dampak Setelah Inovasi | Tingkat ketepatan jadwal surveilen meningkat; mengurangi risiko pencabutan sertifikat; mengurangi beban admin untuk follow-up manual |

### D. AI Chatbot WhatsApp untuk Pemohon

| Kolom | Isi |
|---|---|
| Isu/Permasalahan | Pemohon banyak bertanya hal repetitif (persyaratan, status, dokumen yang kurang) ke admin via WA → beban kerja admin tinggi |
| Inovasi | **SISIBOT — Asisten Cerdas WA Pemohon** |
| Deskripsi Singkat | Chatbot WA berbasis AI yang menjawab FAQ persyaratan, cek status permohonan berdasarkan nomor, info dokumen yang masih kurang, dan estimasi waktu — terintegrasi dengan database SISIRO |
| Kondisi Sebelum Adanya Inovasi | Setiap pertanyaan harus dijawab admin manual, jam kerja terbatas |
| Dampak Setelah Inovasi | Layanan informasi 24/7; beban admin turun ±40% untuk pertanyaan repetitif; respons instan ke pemohon |

### E. Pre-Flight Check Dokumen (Validasi Otomatis Sebelum Verifikasi)

| Kolom | Isi |
|---|---|
| Isu/Permasalahan | Admin sering menemukan dokumen yang diunggah salah jenis / tidak terbaca / kosong, harus mengembalikan ke pemohon → waktu verifikasi terbuang |
| Inovasi | **Pre-Flight Check Dokumen Otomatis** |
| Deskripsi Singkat | Saat pemohon upload dokumen, sistem otomatis cek: ukuran file, PDF tidak korup, kata kunci wajib (mis. "NPWP" di dokumen NPWP), jumlah halaman minimum. Beri tanda hijau/merah sebelum disubmit |
| Kondisi Sebelum Adanya Inovasi | Dokumen salah baru ketahuan saat admin verifikasi → bolak-balik ulang upload → mundur 1-3 hari |
| Dampak Setelah Inovasi | Dokumen salah ketahuan instan saat upload; waktu verifikasi awal turun ±30%; pemohon dapat feedback lebih cepat |

### F. Dashboard Transparansi Publik (Open Data)

| Kolom | Isi |
|---|---|
| Isu/Permasalahan | Data jumlah sertifikat & kinerja layanan sertifikasi BSPJI tidak terbuka untuk publik → transparansi rendah |
| Inovasi | **Dashboard Publik SISIRO — Open Data Sertifikasi** |
| Deskripsi Singkat | Halaman publik berisi statistik agregat: jumlah sertifikat terbit per tahun/komoditi, rata-rata waktu layanan, IKM, daftar perusahaan tersertifikasi aktif — semuanya tanpa data pribadi |
| Kondisi Sebelum Adanya Inovasi | Data hanya internal, publik tidak punya akses ke kinerja layanan |
| Dampak Setelah Inovasi | Transparansi & akuntabilitas naik; memenuhi keterbukaan informasi publik (UU 14/2008); mempermudah laporan ke Kemenperin |

### G. Survey IKM (Indeks Kepuasan Masyarakat) Otomatis

| Kolom | Isi |
|---|---|
| Isu/Permasalahan | Pelaporan IKM ke Kemenperin masih manual (sebar form, rekap, hitung). Penilaian kinerja auditor yang ada saat ini hanya untuk auditor, bukan IKM layanan keseluruhan |
| Inovasi | **e-IKM SISIRO** |
| Deskripsi Singkat | Setelah sertifikat terbit, sistem otomatis kirim link form IKM (Permenpan RB 14/2017, 9 unsur) via WA ke pemohon. Hasil terekap real-time, laporan bulanan/tahunan auto-generate |
| Kondisi Sebelum Adanya Inovasi | Survey IKM sebar manual sekali setahun, response rate rendah, rekap manual |
| Dampak Setelah Inovasi | Response rate IKM naik (langsung WA setelah layanan selesai); laporan IKM auto siap kapan saja; nilai SAKIP/RB unit kerja naik |

---

## 4. Ringkasan Pilihan Prioritas

Jika harus memilih **1-3 inovasi** untuk dimasukkan ke Matriks Rekapitulasi, urutan rekomendasi berdasarkan dampak vs effort:

1. **C — Auto-Reminder Surveilen** — dampak besar, effort rendah (memanfaatkan WA Gateway yang sudah ada)
2. **A — QR Verifikasi Sertifikat** — dampak besar untuk citra & anti-pemalsuan, effort menengah
3. **G — e-IKM Otomatis** — dampak besar untuk nilai unit kerja, effort menengah
4. **B — WBS** — dampak penting untuk akreditasi, effort menengah
5. **E — Pre-Flight Check Dokumen** — dampak operasional, effort rendah-menengah
6. **F — Dashboard Publik** — dampak transparansi, effort menengah
7. **D — AI Chatbot WA** — dampak besar tapi effort paling tinggi (perlu integrasi LLM/NLU)

---

*Catatan ini dapat diperbarui sewaktu-waktu. Disusun otomatis dari survey kode dan dokumentasi resmi SISIRO.*
