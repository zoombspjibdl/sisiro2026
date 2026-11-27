import uuid
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _


def formulir_upload_path(instance, filename):
    return f"formulir/{instance.id or 'baru'}/{filename}"


class FormulirPermohonan(models.Model):

    class JenisIndustri(models.TextChoices):
        MAKANAN = 'MAKANAN', 'Makanan & Minuman'
        ELEKTRONIK = 'ELEKTRONIK', 'Elektronik'
        KIMIA = 'KIMIA', 'Kimia'
        TEKSTIL = 'TEKSTIL', 'Tekstil'
        LOGAM = 'LOGAM', 'Logam & Mesin'
        LAINNYA = 'LAINNYA', 'Lainnya'

    class JenisStandar(models.TextChoices):
        PRODUK_SNI = 'PRODUK_SNI', 'Sertifikasi Produk SNI'
        ISO9001 = 'ISO9001', 'ISO 9001'
        HACCP = 'HACCP', 'HACCP'
        ISO22000 = 'ISO22000', 'ISO 22000 (Sistem Manajemen Keamanan Pangan)'

    class JenisPermohonan(models.TextChoices):
        SERTIFIKASI_AWAL = 'SERTIFIKASI_AWAL', 'Sertifikasi Awal'
        SURVEILEN = 'SURVEILEN', 'Surveilen'
        SURVEILEN_PERLUASAN = 'SURVEILEN_PERLUASAN', 'Surveilen + Perluasan Ruang Lingkup'
        RESERTIFIKASI = 'RESERTIFIKASI', 'Resertifikasi'

    class TipeSertifikasi(models.TextChoices):
        TIPE_1B = '1B', 'Tipe 1b'
        TIPE_5 = '5', 'Tipe 5'
        PBSN = 'PBSN', 'Tipe PBSN (Peraturan Badan Standardisasi Nasional)'

    class StatusFormulir(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        DIAJUKAN = 'DIAJUKAN', 'Diajukan'
        DIVERIFIKASI = 'DIVERIFIKASI', 'Dalam Verifikasi'
        DISETUJUI = 'DISETUJUI', 'Disetujui'
        PENJADWALAN_AUDIT = 'PENJADWALAN_AUDIT', 'Penjadwalan Audit'
        AUDIT = 'AUDIT', 'Dalam Audit'
        TINDAKAN_PERBAIKAN = 'TINDAKAN_PERBAIKAN', 'Proses Tindakan Perbaikan'
        EVALUASI = 'EVALUASI', 'Proses Evaluasi'
        TERBIT = 'TERBIT', 'Terbit Sertifikat'
        DITOLAK = 'DITOLAK', 'Ditolak'

    pemohon = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='formulir_permohonan',
        verbose_name='Pemohon (User)',
    )
    tracking_token = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
        verbose_name='Token Tracking',
        help_text='Token unik untuk lacak status permohonan tanpa login.',
    )
    jenis_permohonan = models.CharField(
        max_length=20,
        choices=JenisPermohonan.choices,
        default=JenisPermohonan.SERTIFIKASI_AWAL,
        verbose_name='Jenis Permohonan',
    )
    perluasan_ruang_lingkup = models.BooleanField(
        default=False,
        verbose_name='Perluasan Ruang Lingkup',
        help_text='Permohonan ini turut menambah produk/ruang lingkup sertifikasi.',
    )
    jenis_standar = models.CharField(
        max_length=20,
        choices=JenisStandar.choices,
        default=JenisStandar.PRODUK_SNI,
        verbose_name='Standar Sertifikasi (Utama)',
        help_text='Otomatis diisi dari standar pertama yang dicentang di bawah.',
    )
    jenis_standar_list = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Standar Sertifikasi',
        help_text='Bisa pilih lebih dari satu standar dalam satu permohonan.',
    )
    status = models.CharField(
        max_length=20, choices=StatusFormulir.choices,
        default=StatusFormulir.DRAFT, verbose_name='Status'
    )
    pic_operasional = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        limit_choices_to={'role': 'PIC_OPERASIONAL', 'is_active': True},
        related_name='permohonan_ditangani',
        verbose_name='PIC Operasional',
    )
    catatan_verifikator = models.TextField(blank=True, verbose_name='Catatan Verifikator')
    tanggal_terbit_sertifikat = models.DateField(
        null=True, blank=True,
        verbose_name='Tanggal Terbit Sertifikat',
        help_text='Diisi otomatis saat status berubah ke Terbit.',
    )
    surat_permohonan_ttd = models.FileField(
        upload_to='formulir/surat_ttd/',
        blank=True, null=True,
        verbose_name='Surat Permohonan (Sudah Ditandatangani)',
    )
    surat_permohonan_ttd_pada = models.DateTimeField(null=True, blank=True, verbose_name='Surat TTD Diunggah Pada')

    laporan_produksi = models.FileField(
        upload_to='formulir/laporan_produksi/',
        blank=True, null=True,
        verbose_name='Laporan Produksi',
    )
    laporan_produksi_pada = models.DateTimeField(null=True, blank=True, verbose_name='Laporan Produksi Diunggah Pada')

    dibuat_pada = models.DateTimeField(auto_now_add=True)
    diperbarui_pada = models.DateTimeField(auto_now=True)

    @property
    def perlu_surveilen_dan_dokumen_lengkap(self):
        """Tipe 1B tidak memerlukan surveilen/perluasan ruang lingkup/checklist dokumen lengkap - cukup laporan produksi."""
        return self.tipe_sertifikasi != self.TipeSertifikasi.TIPE_1B

    def save(self, *args, **kwargs):
        if self.status == self.StatusFormulir.TERBIT and not self.tanggal_terbit_sertifikat:
            from django.utils import timezone
            self.tanggal_terbit_sertifikat = timezone.now().date()
        # Lepas klaim PIC otomatis saat permohonan selesai atau ditolak
        if self.status in (self.StatusFormulir.TERBIT, self.StatusFormulir.DITOLAK):
            self.pic_operasional = None
        # Sinkronkan standar utama (dipakai kode lama & notifikasi WA) dari daftar pilihan
        if self.jenis_standar_list:
            self.jenis_standar = self.jenis_standar_list[0]
        super().save(*args, **kwargs)

    def get_jenis_standar_list_display(self):
        labels = dict(self.JenisStandar.choices)
        return [labels.get(kode, kode) for kode in (self.jenis_standar_list or [self.jenis_standar])]

    def get_jenis_permohonan_display(self):
        label = dict(self.JenisPermohonan.choices).get(self.jenis_permohonan, self.jenis_permohonan)
        if self.perluasan_ruang_lingkup and self.jenis_permohonan != self.JenisPermohonan.SURVEILEN_PERLUASAN:
            label += ' + Perluasan Ruang Lingkup'
        return label

    @property
    def daftar_standar_efektif(self):
        """List kode standar terpilih; fallback ke standar tunggal untuk data lama."""
        return self.jenis_standar_list or [self.jenis_standar]

    def get_jenis_standar_checklist(self):
        """Daftar semua pilihan standar beserta status centang, untuk tampilan cetak."""
        terpilih = set(self.jenis_standar_list or [self.jenis_standar])
        return [
            {'kode': kode, 'label': label, 'checked': kode in terpilih}
            for kode, label in self.JenisStandar.choices
        ]

    # === I. KETERANGAN UMUM ===
    jenis_industri = models.CharField(max_length=20, choices=JenisIndustri.choices, verbose_name='Jenis Industri')
    punya_akun_siinas = models.BooleanField(default=False, verbose_name='Sudah memiliki akun SIINAS?')
    nomor_akun_siinas = models.CharField(max_length=100, blank=True, verbose_name='Nomor / Username Akun SIINAS')

    # Pemohon
    nama_pemohon = models.CharField(max_length=255, verbose_name='Nama Pemohon')
    alamat_pemohon = models.TextField(verbose_name='Alamat Pemohon')
    telepon_pemohon = models.CharField(max_length=30, verbose_name='Telepon/WhatsApp Aktif', help_text='Gunakan nomor WhatsApp yang aktif. Nomor ini akan digunakan untuk notifikasi perkembangan permohonan.')
    fax_pemohon = models.CharField(max_length=30, blank=True, verbose_name='Fax Pemohon')
    email_pemohon = models.EmailField(verbose_name='Email Pemohon')
    kewarganegaraan = models.CharField(max_length=100, verbose_name='Kewarganegaraan')
    jabatan_pemohon = models.CharField(max_length=150, verbose_name='Jabatan / Bertindak Sebagai')

    # Perusahaan
    nama_perusahaan = models.CharField(max_length=255, verbose_name='Nama Perusahaan')
    bentuk_badan_hukum = models.CharField(max_length=50, verbose_name='Bentuk Badan Hukum')
    alamat_kantor = models.TextField(verbose_name='Alamat Kantor')
    telepon_kantor = models.CharField(max_length=30, verbose_name='Telepon Kantor')
    alamat_pabrik = models.TextField(verbose_name='Alamat Pabrik')
    telepon_pabrik = models.CharField(max_length=30, verbose_name='Telepon Pabrik')
    akte_notaris_nomor = models.CharField(max_length=100, verbose_name='Nomor Akte Notaris')
    akte_notaris_tanggal = models.DateField(null=True, blank=True, verbose_name='Tanggal Akte Notaris')
    nama_notaris = models.CharField(max_length=255, verbose_name='Nama Notaris')
    alamat_notaris = models.TextField(verbose_name='Alamat Notaris')
    izin_usaha_industri = models.CharField(max_length=255, verbose_name='Nomor Induk Berusaha')
    nomor_izin_berusaha = models.CharField(max_length=100, blank=True, verbose_name='Nomor Izin Berusaha (NIB)')
    npwp_perusahaan = models.CharField(max_length=30, verbose_name='NPWP Perusahaan')
    direksi = models.CharField(max_length=255, blank=True, verbose_name='Direksi')
    penanggung_jawab_pabrik = models.CharField(max_length=255, blank=True, verbose_name='Penanggung Jawab Pabrik')
    importir = models.CharField(max_length=100, blank=True, verbose_name='Importir')
    tipe_sertifikasi = models.CharField(
        max_length=5, choices=TipeSertifikasi.choices, blank=True,
        verbose_name='Tipe Sertifikasi',
    )
    struktur_organisasi_file = models.FileField(upload_to='formulir/struktur_org/', blank=True, verbose_name='File Struktur Organisasi')
    denah_pabrik = models.TextField(blank=True, verbose_name='Denah/Layout Pabrik')
    penanggung_jawab_mutu = models.CharField(max_length=255, verbose_name='Penanggung Jawab Mutu')
    keanggotaan_asosiasi = models.TextField(blank=True, verbose_name='Keanggotaan Asosiasi')
    multi_lokasi_pabrik = models.BooleanField(default=False, verbose_name='Multi Lokasi Pabrik?')
    lokasi_sama_sebutkan = models.TextField(blank=True, verbose_name='Sebutkan Lokasi Pabrik')
    audit_per_lokasi = models.BooleanField(default=False, verbose_name='Audit Per Lokasi?')
    kegiatan_disubkontrak = models.TextField(blank=True, verbose_name='Kegiatan yang Disubkontrak')
    pernah_konsultasi_sistem = models.BooleanField(default=False, verbose_name='Pernah Konsultasi Sistem?')
    nama_konsultan = models.CharField(max_length=255, blank=True, verbose_name='Nama Konsultan')
    ada_subkontrak_fungsi = models.BooleanField(default=False, verbose_name='Ada Subkontrak Fungsi?')
    detail_subkontrak = models.TextField(blank=True, verbose_name='Detail Subkontrak')
    automasi_tinggi = models.BooleanField(default=False, verbose_name='Automasi Tinggi?')
    pernah_sertifikasi_lain = models.BooleanField(default=False, verbose_name='Pernah Sertifikasi Lain?')

    # === II. LINGKUP SERTIFIKASI ===
    # Bagian 1 - Produk
    komoditi = models.CharField(max_length=255, blank=True, verbose_name='Komoditi')
    tipe_jenis_produk = models.CharField(max_length=255, blank=True, verbose_name='Tipe/Jenis Produk')
    ruang_lingkup_sni = models.ManyToManyField(
        'core.KompetensiAuditor',
        blank=True,
        verbose_name='Ruang Lingkup Sertifikasi',
        related_name='formulir_set',
        help_text='Pilih ruang lingkup sertifikasi yang dimohonkan, menyesuaikan Standar Sertifikasi yang dipilih. Bisa pilih lebih dari satu jika mengajukan beberapa standar sekaligus (mis. SNI dan HACCP).',
    )
    merek_dagang = models.CharField(max_length=255, blank=True, verbose_name='Merek Dagang')
    file_izin_merek = models.FileField(upload_to='formulir/merek/', blank=True, verbose_name='Sertifikat Merek')
    file_lisensi_merek = models.FileField(upload_to='formulir/lisensi/', blank=True, verbose_name='File Lisensi Merek')
    kapasitas_produksi_per_tahun = models.CharField(max_length=100, blank=True, verbose_name='Kapasitas Produksi/Tahun')
    tahun_mulai_produksi = models.IntegerField(null=True, blank=True, verbose_name='Tahun Mulai Produksi')
    sni_digunakan = models.CharField(max_length=100, blank=True, verbose_name='SNI yang Digunakan')
    produksi_berdasarkan_lisensi = models.BooleanField(default=False, verbose_name='Produksi Berdasarkan Lisensi?')
    asal_lisensi = models.CharField(max_length=255, blank=True, verbose_name='Asal Lisensi')

    # Bagian 2 - Organisasi
    diagram_bisnis_file = models.FileField(upload_to='formulir/diagram/', blank=True, verbose_name='File Diagram Bisnis')
    berdasarkan_subkontrak = models.BooleanField(default=False, verbose_name='Berdasarkan Subkontrak?')
    memberikan_subkontrak = models.BooleanField(default=False, verbose_name='Memberikan Subkontrak?')
    menerbitkan_perintah_kerja = models.BooleanField(default=False, verbose_name='Menerbitkan Perintah Kerja?')
    perintah_kerja_identifikasi_batch = models.BooleanField(default=False, verbose_name='Identifikasi Batch pada Perintah Kerja?')
    identifikasi_pada_kontainer = models.BooleanField(default=False, verbose_name='Identifikasi pada Kontainer?')
    cara_pisah_produk_tidak_sesuai = models.TextField(blank=True, verbose_name='Cara Memisahkan Produk Tidak Sesuai')

    # Bagian 3 - Bahan Baku
    jenis_bahan_baku = models.TextField(blank=True, verbose_name='Jenis Bahan Baku')
    spesifikasi_bahan_baku = models.TextField(blank=True, verbose_name='Spesifikasi Bahan Baku')
    supplier_utama = models.TextField(blank=True, verbose_name='Supplier Utama')

    # Bagian 4 - Proses Produksi
    diagram_alir_proses_file = models.FileField(upload_to='formulir/diagram_alir/', blank=True, verbose_name='File Diagram Alir Proses')
    tahapan_proses_kritis = models.TextField(blank=True, verbose_name='Tahapan Proses Kritis')

    # Bagian 5 - Peralatan
    daftar_mesin_produksi = models.TextField(blank=True, verbose_name='Daftar Mesin Produksi')
    peralatan_inspeksi_pengujian = models.TextField(blank=True, verbose_name='Peralatan Inspeksi & Pengujian')
    pengujian_di_lab_sendiri = models.BooleanField(default=False, verbose_name='Pengujian di Lab Sendiri?')
    file_laporan_pengujian = models.FileField(upload_to='formulir/laporan_uji/', blank=True, verbose_name='File Laporan Pengujian')
    kerjasama_lab_independen = models.BooleanField(default=False, verbose_name='Kerjasama Lab Independen?')
    nama_laboratorium = models.CharField(max_length=255, blank=True, verbose_name='Nama Laboratorium')
    file_perjanjian_uji = models.FileField(upload_to='formulir/perjanjian_uji/', blank=True, verbose_name='File Perjanjian Uji')

    # Bagian 6 - Dokumentasi
    file_dokumen_mutu = models.FileField(upload_to='formulir/dok_mutu/', blank=True, verbose_name='File Dokumen Mutu')
    file_daftar_dokumen_induk = models.FileField(upload_to='formulir/dok_induk/', blank=True, verbose_name='File Daftar Dokumen Induk')
    sistem_manajemen_dipakai = models.CharField(max_length=255, blank=True, verbose_name='Sistem Manajemen yang Dipakai')

    # Bagian 7 - Tanda SNI
    ilustrasi_tanda_sni_file = models.FileField(upload_to='formulir/tanda_sni/', blank=True, verbose_name='File Ilustrasi Tanda SNI')
    tahapan_pembubuhan_sni = models.TextField(blank=True, verbose_name='Tahapan Pembubuhan SNI')

    # === III. TENAGA KERJA ===
    total_tenaga_kerja = models.IntegerField(default=0, null=True, blank=True, verbose_name='Total Tenaga Kerja')
    tk_produksi = models.IntegerField(default=0, null=True, blank=True, verbose_name='TK Produksi Terlatih')
    tk_quality_control = models.IntegerField(default=0, null=True, blank=True, verbose_name='TK Quality Control')
    tk_perawatan = models.IntegerField(default=0, null=True, blank=True, verbose_name='TK Perawatan')
    internal_auditor = models.IntegerField(default=0, null=True, blank=True, verbose_name='Internal Auditor')
    tk_staf = models.IntegerField(default=0, null=True, blank=True, verbose_name='TK Staf (Tidak Langsung)')
    tk_non_staf = models.IntegerField(default=0, null=True, blank=True, verbose_name='TK Non-Staf (Tidak Langsung)')
    tenaga_ahli_indonesia = models.IntegerField(default=0, null=True, blank=True, verbose_name='Tenaga Ahli Indonesia')
    tenaga_ahli_asing = models.IntegerField(default=0, null=True, blank=True, verbose_name='Tenaga Ahli Asing')
    kerja_shift = models.BooleanField(default=False, verbose_name='Kerja Shift?')
    jumlah_shift = models.IntegerField(default=0, null=True, blank=True, verbose_name='Jumlah Shift')
    pekerjaan_shift_sama = models.BooleanField(default=False, verbose_name='Pekerjaan Shift Sama?')
    jumlah_pekerja_per_shift = models.IntegerField(default=0, null=True, blank=True, verbose_name='Jumlah Pekerja per Shift')
    detail_pekerja_per_shift = models.TextField(blank=True, verbose_name='Detail Jumlah Pekerja per Shift (jika beda tiap shift)')

    # === IV. PEMASARAN ===
    pemasaran_lokal = models.TextField(blank=True, verbose_name='Pemasaran Lokal')
    ekspor_asean = models.TextField(blank=True, verbose_name='Ekspor ASEAN')
    ekspor_negara_lain = models.TextField(blank=True, verbose_name='Ekspor Negara Lain')
    persyaratan_mutu_pasar = models.TextField(blank=True, verbose_name='Persyaratan Mutu Pasar')

    # === VI. LAIN-LAIN ===
    motivasi_sertifikasi = models.JSONField(default=list, verbose_name='Motivasi Sertifikasi')
    motivasi_lainnya = models.CharField(max_length=255, blank=True, verbose_name='Motivasi Lainnya')

    # === TANDA TANGAN ===
    nomor_surat_permohonan = models.CharField(max_length=100, blank=True, verbose_name='Nomor Surat Permohonan')
    tempat_tanda_tangan = models.CharField(max_length=100, blank=True, verbose_name='Tempat')
    tanggal_tanda_tangan = models.DateField(null=True, blank=True, verbose_name='Tanggal')
    nama_penandatangan = models.CharField(max_length=255, blank=True, verbose_name='Nama Penandatangan')
    jabatan_penandatangan = models.CharField(max_length=150, blank=True, verbose_name='Jabatan Penandatangan')
    pernyataan_disetujui = models.BooleanField(default=False, verbose_name='Menyetujui Pernyataan')

    class Meta:
        verbose_name = 'Formulir Permohonan'
        verbose_name_plural = 'Formulir Permohonan'
        ordering = ['-dibuat_pada']

    def __str__(self):
        return f"Formulir - {self.nama_perusahaan} ({self.get_status_display()})"


class SertifikasiSebelumnya(models.Model):
    formulir = models.ForeignKey(FormulirPermohonan, on_delete=models.CASCADE, related_name='sertifikasi_sebelumnya')
    bidang_sertifikasi = models.CharField(max_length=255, verbose_name='Bidang Sertifikasi')
    lembaga_sertifikasi = models.CharField(max_length=255, verbose_name='Lembaga Sertifikasi')
    standar_teknis = models.CharField(max_length=255, verbose_name='Standar Teknis')

    class Meta:
        verbose_name = 'Sertifikasi Sebelumnya'
        verbose_name_plural = 'Sertifikasi Sebelumnya'


class VolumeProduksi(models.Model):
    formulir = models.ForeignKey(FormulirPermohonan, on_delete=models.CASCADE, related_name='volume_produksi')
    tahun = models.IntegerField(verbose_name='Tahun')
    jenis_produk = models.CharField(max_length=255, verbose_name='Jenis Produk')
    spesifikasi = models.CharField(max_length=255, verbose_name='Spesifikasi')
    jumlah_produksi = models.CharField(max_length=100, verbose_name='Jumlah Produksi')

    class Meta:
        verbose_name = 'Volume Produksi'
        verbose_name_plural = 'Volume Produksi'
        ordering = ['-tahun']


class DokumenMutu(models.Model):
    """Satu formulir bisa upload lebih dari satu file dokumen mutu."""
    formulir = models.ForeignKey(FormulirPermohonan, on_delete=models.CASCADE, related_name='dokumen_mutu_files')
    file = models.FileField(upload_to='formulir/dok_mutu/')
    keterangan = models.CharField(max_length=255, blank=True, verbose_name='Keterangan')

    class Meta:
        verbose_name = 'Dokumen Mutu'
        verbose_name_plural = 'Dokumen Mutu'


class MerekProduk(models.Model):
    """Satu formulir bisa punya beberapa merek, tiap merek bisa beda jenis produknya."""
    formulir = models.ForeignKey(FormulirPermohonan, on_delete=models.CASCADE, related_name='merek_produk')
    merek_dagang = models.CharField(max_length=255, verbose_name='Merek Dagang')
    tipe_jenis_produk = models.TextField(verbose_name='Tipe/Jenis Produk', help_text='Bisa lebih dari satu baris untuk beberapa ukuran kemasan.')
    komoditi = models.CharField(max_length=255, blank=True, verbose_name='Komoditi')
    sertifikat_merek = models.FileField(upload_to='formulir/merek/', blank=True, null=True, verbose_name='Sertifikat Merek')

    class Meta:
        verbose_name = 'Merek & Jenis Produk'
        verbose_name_plural = 'Merek & Jenis Produk'


class TrackingStatus(models.Model):
    """Riwayat perubahan status formulir permohonan."""
    formulir = models.ForeignKey(
        FormulirPermohonan, on_delete=models.CASCADE,
        related_name='tracking', verbose_name='Formulir'
    )
    status = models.CharField(max_length=20, verbose_name='Status')
    catatan = models.TextField(blank=True, verbose_name='Catatan')
    diubah_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, verbose_name='Diubah Oleh'
    )
    waktu = models.DateTimeField(auto_now_add=True, verbose_name='Waktu')

    class Meta:
        verbose_name = 'Tracking Status'
        verbose_name_plural = 'Tracking Status'
        ordering = ['waktu']

    def __str__(self):
        return f"{self.formulir} → {self.status}"
