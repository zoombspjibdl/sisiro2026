from django.db import models
from django.conf import settings
from .models_form import FormulirPermohonan

DAFTAR_DOKUMEN = [
    (1,  'Surat Permohonan', True),
    (2,  'Data perusahaan', True),
    (3,  'Daftar Isian Permohonan', True),
    (4,  'Diagram Alir Proses Bisnis dan/ Produksi', True),
    (5,  'Struktur Organisasi', True),
    (6,  'Audit Internal Terakhir (khusus untuk skema sertifikasi tertentu)', True),
    (7,  'Rapat Tinjauan Manajemen (RTM) Terakhir (khusus untuk skema sertifikasi tertentu)', True),
    (8,  'NPWP', True),
    (9,  'NIB / Izin Usaha (Nomor Induk Berusaha)', True),
    (10, 'Dokumen Sistem Manajemen yang Diterapkan (ex. dokumen mutu / manual HACCP) (khusus untuk sertifikasi produk dan SMM ISO 9001)', True),
    (11, 'Tanda Bukti Kepemilikan Merek (khusus untuk sertifikasi produk)', True),
    (12, 'Pencatatan kerja sama lisensi atau merek * (khusus untuk sertifikasi produk)', False),
    (13, 'Surat Pernyataan Diri / Fotocopy Sertifikat Sistem Manajemen yang Diterapkan. Untuk ISPO menggunakan ISO 9001/22000. (khusus sertifikasi produk dan ISPO)', True),
    (14, 'Sertifikat Hasil Uji (khusus untuk sertifikasi produk komoditi tertentu)', True),
    (15, 'Label Contoh Produk (khusus untuk sertifikasi produk)', True),
    (16, 'Fotocopy Anggota Asosiasi *', False),
    (17, 'Surat Keterangan Pencucian (khusus untuk produk Garam Konsumsi Beriodium)', True),
    (18, 'Surat Pernyataan Diri Penerapan CPPOB (khusus untuk sertifikasi produk komoditi tertentu)', True),
    (19, 'Daftar Induk Dokumen/ Informasi Terdokumentasi *', False),
    (20, 'Daftar Peralatan Utama Produksi (khusus untuk sertifikasi produk)', True),
    (21, 'Daftar Peralatan Laboratorium Mutu Produk (khusus untuk Air Mineral/ Demineral/ sejenis)', True),
    (22, 'Daftar Pengendalian Mutu Produk (Bahan Baku - Produk Akhir) *', False),
    (23, 'API (khusus sertifikasi produk impor, tipe 1b)', True),
    (24, 'Bill of Lading (khusus sertifikasi produk impor, tipe 1b)', True),
    (25, 'Commercial Invoice/ Contract Agreement (khusus sertifikasi produk impor, tipe 1b)', True),
    (26, 'HACCP Plan (khusus untuk sertifikasi HACCP)', True),
    (27, 'Daftar auditor internal ISPO', True),
    (28, 'Surat Pernyataan Tidak Mengedarkan Produk Sebelum SPPT SNI Terbit (khusus sertifikasi produk)', True),
    (29, 'Foto Produk Tampak Depan', True),
    (30, 'Foto Produk Tampak Samping', True),
    (31, 'Foto Produk Tampak Belakang', True),
    (32, 'Peta Lokasi', True),
    (33, 'Rencana Mutu', True),
    (34, 'Laporan Hasil Uji (LHU) *', False),
    (35, 'Sertifikat Kalibrasi Alat *', False),
    (36, 'Prosedur Sistem Manajemen yang Diterapkan', True),
    (37, 'Cara Memisahkan Produk Tidak Sesuai (opsional, pengganti isian teks di formulir)', False),
    (38, 'Spesifikasi Bahan Baku (opsional, pengganti isian teks di formulir)', False),
    (39, 'Supplier Utama (opsional, pengganti isian teks di formulir)', False),
    (40, 'Daftar Mesin Produksi (opsional, pengganti isian teks di formulir)', False),
    (41, 'Peralatan Inspeksi dan Pengujian (opsional, pengganti isian teks di formulir)', False),
    (42, 'Akta Notaris Pendirian Perusahaan', True),
    (43, 'Denah/Layout Pabrik (opsional, pengganti isian teks di formulir)', False),
]

# Nomor dokumen berupa foto (format JPG/PNG, bukan PDF)
DOKUMEN_FOTO = [29, 30, 31]

# ==========================================================================
# Kategori resmi sesuai Form Kaji Ulang Permohonan Sertifikasi (FR.MS-SS.23)
# ==========================================================================
DOKUMEN_TIPE5 = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 19, 20, 21, 22, 23]
DOKUMEN_TIPE1B = [1, 2, 3, 8, 9, 11, 12, 15, 16, 18, 24, 25, 26]
DOKUMEN_SMM_ISO9001 = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
DOKUMEN_HACCP_RESMI = [1, 2, 3, 4, 5, 8, 9, 20, 27]
DOKUMEN_ISPO = [1, 2, 3, 4, 5, 8, 9, 21, 28]

# Subset tambahan untuk Surveilen & Resertifikasi (irisan dengan kategori di atas)
DOKUMEN_SURVEILEN = [1, 2, 6, 7, 8, 13, 14, 15, 20, 21]
DOKUMEN_RESERTIFIKASI = [1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 13, 14, 15, 20, 21]


def get_daftar_dokumen(jenis_permohonan='SERTIFIKASI_AWAL', jenis_standar='PRODUK_SNI', perluasan_ruang_lingkup=False, tipe_sertifikasi=''):
    """Kembalikan daftar dokumen sesuai tipe sertifikasi, standar, dan jenis permohonan.

    `jenis_standar` boleh berupa satu kode (str) atau list kode (permohonan dengan
    beberapa standar sekaligus) — hasil digabung (union).
    `tipe_sertifikasi` ('5' atau '1B') menentukan basis dokumen produk SNI sesuai
    kategori resmi (Sertifikasi Produk Tipe 5 / Tipe 1b). Kosongkan jika belum
    ditentukan (fallback ke Tipe 5, daftar paling lengkap).
    `perluasan_ruang_lingkup=True` membuat daftar dokumen selengkap sertifikasi awal.
    """
    daftar_standar = [jenis_standar] if isinstance(jenis_standar, str) else (list(jenis_standar) or ['PRODUK_SNI'])

    nomor_aktif = set()

    if tipe_sertifikasi == '5':
        nomor_aktif |= set(DOKUMEN_TIPE5)
    elif tipe_sertifikasi == '1B':
        nomor_aktif |= set(DOKUMEN_TIPE1B)
    elif 'PRODUK_SNI' in daftar_standar:
        nomor_aktif |= set(DOKUMEN_TIPE5)

    if 'ISO9001' in daftar_standar:
        nomor_aktif |= set(DOKUMEN_SMM_ISO9001)
    if 'HACCP' in daftar_standar:
        nomor_aktif |= set(DOKUMEN_HACCP_RESMI)
    if 'ISPO' in daftar_standar:
        nomor_aktif |= set(DOKUMEN_ISPO)

    if not nomor_aktif:
        nomor_aktif = set(n for n, _, _ in DAFTAR_DOKUMEN)

    if not perluasan_ruang_lingkup:
        if jenis_permohonan == 'SURVEILEN':
            nomor_aktif &= set(DOKUMEN_SURVEILEN)
        elif jenis_permohonan == 'RESERTIFIKASI':
            nomor_aktif &= set(DOKUMEN_RESERTIFIKASI)

    return [(n, nama, wajib) for n, nama, wajib in DAFTAR_DOKUMEN if n in nomor_aktif]


class KajiUlangPermohonan(models.Model):

    class JenisSertifikasi(models.TextChoices):
        TIPE5 = 'TIPE5', 'Sertifikasi Produk Tipe 5'
        TIPE1B = 'TIPE1B', 'Sertifikasi Produk Tipe 1b'
        ISO9001 = 'ISO9001', 'ISO 9001'
        HACCP = 'HACCP', 'HACCP'

    class StatusKelengkapan(models.TextChoices):
        BELUM = 'BELUM', 'Belum Lengkap'
        LENGKAP = 'LENGKAP', 'Lengkap'

    # Header
    formulir = models.OneToOneField(
        FormulirPermohonan, on_delete=models.CASCADE,
        related_name='kaji_ulang', verbose_name='Formulir Permohonan'
    )
    dokumen_no = models.CharField(max_length=50, default='FR.MS-SS.23', verbose_name='Nomor Dokumen')
    edisi_revisi = models.CharField(max_length=20, default='1/00', verbose_name='Edisi/Revisi')
    tanggal_terbit = models.DateField(verbose_name='Tanggal Terbit')
    halaman = models.CharField(max_length=20, default='1 dari 2', verbose_name='Halaman')

    # Informasi Perusahaan
    nama_perusahaan = models.CharField(max_length=255, verbose_name='Nama Perusahaan')
    jenis_sertifikasi = models.CharField(max_length=20, choices=JenisSertifikasi.choices, verbose_name='Jenis Sertifikasi')
    ruang_lingkup = models.TextField(verbose_name='Ruang Lingkup')
    tipe_jenis = models.CharField(max_length=255, verbose_name='Tipe/Jenis')
    nomor_surat = models.CharField(max_length=100, verbose_name='Nomor Surat')
    tanggal_surat = models.DateField(verbose_name='Tanggal Surat')

    # Jasa Konsultansi
    jasa_konsultansi = models.TextField(blank=True, verbose_name='Jasa Konsultansi')

    # Kesiapan Lembaga
    auditor = models.CharField(max_length=255, default='Sesuai SK Kepala BSPJI Bandar Lampung', verbose_name='Auditor')
    ppc = models.CharField(max_length=255, default='Sesuai SK Kepala BSPJI Bandar Lampung', verbose_name='PPC')
    laboratorium = models.CharField(max_length=255, default='Lab BSPJI + Subkontrak KAN', verbose_name='Laboratorium')

    # Status
    status_kelengkapan = models.CharField(
        max_length=10, choices=StatusKelengkapan.choices,
        default=StatusKelengkapan.BELUM, verbose_name='Status Kelengkapan'
    )

    # Tanda Tangan
    kota_tanggal = models.CharField(max_length=100, default='Bandar Lampung', verbose_name='Kota')
    tanggal_verifikasi = models.DateField(null=True, blank=True, verbose_name='Tanggal Verifikasi')
    nama_verifikator = models.CharField(max_length=255, blank=True, verbose_name='Nama Verifikator')
    jabatan_verifikator = models.CharField(max_length=150, default='Staf Operasional', verbose_name='Jabatan Verifikator')
    disposisi_ketua_tim = models.TextField(blank=True, verbose_name='Disposisi Ketua Tim')
    disposisi_kepala = models.TextField(blank=True, verbose_name='Disposisi Kepala')

    dibuat_pada = models.DateTimeField(auto_now_add=True)
    diperbarui_pada = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Kaji Ulang Permohonan'
        verbose_name_plural = 'Kaji Ulang Permohonan'

    def __str__(self):
        return f'Kaji Ulang – {self.nama_perusahaan}'

    def hitung_status(self):
        """Status LENGKAP jika semua item checklist WAJIB sudah dicentang kelengkapannya (item opsional diabaikan)."""
        wajib_nomor = {n for n, nama, wajib in DAFTAR_DOKUMEN if wajib}
        items = list(self.checklist.filter(nomor__in=wajib_nomor))
        if not items:
            return self.StatusKelengkapan.BELUM
        for item in items:
            if not item.kelengkapan:
                return self.StatusKelengkapan.BELUM
        return self.StatusKelengkapan.LENGKAP

    def save(self, *args, **kwargs):
        if self.pk:
            self.status_kelengkapan = self.hitung_status()
        super().save(*args, **kwargs)


class ChecklistDokumen(models.Model):
    kaji_ulang = models.ForeignKey(
        KajiUlangPermohonan, on_delete=models.CASCADE,
        related_name='checklist', verbose_name='Kaji Ulang'
    )
    nomor = models.IntegerField(verbose_name='No')
    nama_dokumen = models.CharField(max_length=255, verbose_name='Jenis Dokumen')
    kelengkapan = models.BooleanField(default=False, verbose_name='Kelengkapan')
    kesesuaian = models.BooleanField(default=False, verbose_name='Kesesuaian')
    keterangan = models.TextField(blank=True, verbose_name='Keterangan')
    file_user = models.FileField(null=True, blank=True, verbose_name='File dari User')
    sudah_di_siinas = models.BooleanField(default=False, verbose_name='Sudah di SIINAS')

    class Meta:
        verbose_name = 'Checklist Dokumen'
        verbose_name_plural = 'Checklist Dokumen'
        ordering = ['nomor']

    def __str__(self):
        return f'{self.nomor}. {self.nama_dokumen}'
