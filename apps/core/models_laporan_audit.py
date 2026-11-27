from django.conf import settings
from django.db import models


class LaporanAuditLengkap(models.Model):
    class Rekomendasi(models.TextChoices):
        MEMENUHI = 'MEMENUHI', 'Memenuhi persyaratan; dapat dilanjutkan jika hasil pengujian memenuhi SNI'
        MEMENUHI_DENGAN_NC = 'MEMENUHI_DENGAN_NC', 'Memenuhi persyaratan; dilanjutkan setelah ketidaksesuaian diselesaikan'
        TIDAK_MEMENUHI = 'TIDAK_MEMENUHI', 'Tidak memenuhi persyaratan'

    penugasan = models.OneToOneField(
        'core.PenugasanAudit',
        on_delete=models.CASCADE,
        related_name='laporan_lengkap',
        verbose_name='Penugasan Audit',
    )
    hasil_audit_sebelumnya = models.TextField(blank=True, verbose_name='Hasil Audit Sebelumnya')
    perubahan_signifikan = models.TextField(blank=True, verbose_name='Perubahan Signifikan sejak Audit Sebelumnya')
    penggunaan_tanda_sertifikasi = models.TextField(blank=True, verbose_name='Penggunaan Tanda Sertifikasi')
    saran_tim_selanjutnya = models.TextField(blank=True, verbose_name='Saran untuk Tim Selanjutnya')
    rekomendasi = models.CharField(max_length=25, choices=Rekomendasi.choices, blank=True, verbose_name='Rekomendasi')

    dibuat_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='laporan_audit_dibuat', verbose_name='Dibuat oleh (Ketua Tim)',
    )
    tanggal_dibuat = models.DateField(null=True, blank=True, verbose_name='Tanggal Dibuat')
    disetujui_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='laporan_audit_disetujui', verbose_name='Disetujui oleh (Manajer Operasional)',
    )
    tanggal_disetujui = models.DateField(null=True, blank=True, verbose_name='Tanggal Disetujui')

    dibuat_pada = models.DateTimeField(auto_now_add=True)
    diperbarui_pada = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Laporan Lengkap Hasil Audit'
        verbose_name_plural = 'Laporan Lengkap Hasil Audit'

    def __str__(self):
        return f"Laporan Audit — {self.penugasan.formulir.nama_perusahaan}"


class LaporanRingkasan(models.Model):
    penugasan = models.OneToOneField(
        'core.PenugasanAudit',
        on_delete=models.CASCADE,
        related_name='laporan_ringkasan',
        verbose_name='Penugasan Audit',
    )
    kekuatan_kelemahan = models.TextField(blank=True, verbose_name='Kekuatan dan Kelemahan')
    komitmen_manajemen = models.TextField(blank=True, verbose_name='Komitmen Manajemen')
    audit_internal_tinjauan = models.TextField(blank=True, verbose_name='Audit Internal, Tinjauan Manajemen, dan Peningkatan Berkelanjutan')
    rekomendasi = models.TextField(blank=True, verbose_name='Rekomendasi')

    nama_wakil_perusahaan = models.CharField(max_length=255, blank=True, verbose_name='Nama Wakil Perusahaan')
    jabatan_wakil_perusahaan = models.CharField(max_length=150, blank=True, verbose_name='Jabatan Wakil Perusahaan')

    dibuat_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='laporan_ringkasan_dibuat', verbose_name='Dibuat oleh (Ketua Tim)',
    )
    tanggal_dibuat = models.DateField(null=True, blank=True, verbose_name='Tanggal Dibuat')

    dibuat_pada = models.DateTimeField(auto_now_add=True)
    diperbarui_pada = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Laporan Ringkasan'
        verbose_name_plural = 'Laporan Ringkasan'

    def __str__(self):
        return f"Laporan Ringkasan — {self.penugasan.formulir.nama_perusahaan}"


class LaporanAuditKecukupan(models.Model):
    """Laporan Audit Kecukupan HACCP (Tahap 1), FR.MS-SS.26-2 — khusus skema HACCP.
    Skema lain (mis. ISO 9001) punya form kecukupan sendiri (lihat LaporanAuditKecukupanISO).
    Dinilai sebelum audit Tahap 2 (lapangan) dilaksanakan, utk evaluasi kecukupan
    dokumentasi & kesiapan perusahaan."""

    class MetodeAudit(models.TextChoices):
        ON_SITE = 'ON_SITE', 'On site'
        REMOTE = 'REMOTE', 'Remote Audit'

    penugasan = models.OneToOneField(
        'core.PenugasanAudit',
        on_delete=models.CASCADE,
        related_name='audit_kecukupan',
        verbose_name='Penugasan Audit',
    )

    kategori_pangan = models.CharField(max_length=255, blank=True, verbose_name='Kategori Pangan')
    metode_audit = models.CharField(max_length=10, choices=MetodeAudit.choices, blank=True, verbose_name='Metode Audit')
    supervisor = models.CharField(max_length=255, blank=True, verbose_name='Supervisor')

    # III. Hasil Audit Tahap 1 (9 poin sesuai form FR.MS-SS.26-2)
    dokumentasi = models.TextField(blank=True, verbose_name='1. Dokumentasi')
    lokasi_kondisi_spesifik = models.TextField(blank=True, verbose_name='2. Lokasi dan Kondisi Spesifik')
    pemahaman_persyaratan = models.TextField(blank=True, verbose_name='3. Pemahaman tentang Persyaratan Standar')
    ruang_lingkup_deskripsi = models.TextField(blank=True, verbose_name='4. Ruang Lingkup')
    alokasi_sumber_daya = models.TextField(blank=True, verbose_name='5. Alokasi Sumber Daya dan Kesiapan untuk Tahap 2')
    kesesuaian_analisis_bahaya = models.TextField(blank=True, verbose_name='6. Kesesuaian Analisis Bahaya dan HACCP Plan')
    kondisi_tim_keamanan_pangan = models.TextField(blank=True, verbose_name='7. Kondisi Tim Keamanan Pangan')
    evaluasi_audit_internal = models.TextField(blank=True, verbose_name='8. Evaluasi Audit Internal dan Tinjauan Manajemen')
    fokus_audit_tahap2 = models.TextField(blank=True, verbose_name='9. Fokus Audit Tahap 2')

    # IV. Jumlah Temuan LKS
    jumlah_mayor = models.PositiveIntegerField(default=0, verbose_name='Jumlah Mayor')
    jumlah_minor = models.PositiveIntegerField(default=0, verbose_name='Jumlah Minor')
    jumlah_observasi = models.PositiveIntegerField(default=0, verbose_name='Jumlah Observasi')

    kesimpulan = models.TextField(blank=True, verbose_name='Kesimpulan Audit Tahap 1')

    dibuat_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='audit_kecukupan_dibuat', verbose_name='Diterbitkan oleh (Ketua Tim)',
    )
    tanggal_dibuat = models.DateField(null=True, blank=True, verbose_name='Tanggal Dibuat')
    disetujui_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='audit_kecukupan_disetujui', verbose_name='Diketahui oleh (Manajer Operasional)',
    )
    tanggal_disetujui = models.DateField(null=True, blank=True, verbose_name='Tanggal Disetujui')

    dibuat_pada = models.DateTimeField(auto_now_add=True)
    diperbarui_pada = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Laporan Audit Kecukupan (HACCP)'
        verbose_name_plural = 'Laporan Audit Kecukupan (HACCP)'

    def __str__(self):
        return f"Audit Kecukupan HACCP — {self.penugasan.formulir.nama_perusahaan}"

    @property
    def jumlah_total(self):
        return self.jumlah_mayor + self.jumlah_minor + self.jumlah_observasi


class TemuanKecukupan(models.Model):
    class Kategori(models.TextChoices):
        MAYOR = 'MAYOR', 'Mayor'
        MINOR = 'MINOR', 'Minor'
        OBSERVASI = 'OBSERVASI', 'Observasi'

    laporan = models.ForeignKey(
        LaporanAuditKecukupan,
        on_delete=models.CASCADE,
        related_name='temuan_list',
        verbose_name='Laporan Audit Kecukupan',
    )
    urutan = models.PositiveIntegerField(default=0, verbose_name='Urutan')
    elemen_klausul = models.CharField(max_length=255, blank=True, verbose_name='Elemen/Klausul')
    kategori = models.CharField(max_length=20, choices=Kategori.choices, blank=True, verbose_name='Kategori')

    class Meta:
        verbose_name = 'Temuan Kecukupan'
        verbose_name_plural = 'Temuan Kecukupan'
        ordering = ['urutan']

    def __str__(self):
        return f"{self.elemen_klausul} — {self.get_kategori_display()}"


# Katalog persyaratan kecukupan dokumen ISO 9001:2015, FR.MS-SS.26-1 — dipakai utk
# auto-isi ItemAuditKecukupanISO saat laporan baru dibuat. Tuple: (nama_persyaratan, wajib).
ISO9001_KECUKUPAN_DATA = [
    {"bagian": "1. Konteks Organisasi", "items": [
        ("Organisasi dan Konteksnya", True),
        ("Kebutuhan dan harapan dari pihak-pihak yang berkepentingan", True),
        ("Ruang lingkup SMM", True),
        ("Sistem MM dan proses-prosesnya", True),
    ]},
    {"bagian": "2. Kepemimpinan", "items": [
        ("Kepemimpinan dan komitmen", True),
        ("Kebijakan", True),
        ("Peran organisasi, tanggung jawab dan otoritas", True),
    ]},
    {"bagian": "3. Perencanaan", "items": [
        ("Tindakan untuk menangani risiko dan peluang", True),
        ("Sasaran mutu dan perencanaan", True),
        ("Perencanaan perubahan", True),
    ]},
    {"bagian": "4. Dukungan", "items": [
        ("Sumberdaya", True),
        ("Kompetensi", True),
        ("Kesadaran", False),
        ("Komunikasi", True),
        ("Informasi terdokumentasi", True),
    ]},
    {"bagian": "5. Operasi", "items": [
        ("Perencanaan dan pengendalian operasional", True),
        ("Persyaratan untuk produk", True),
        ("Desain dan pengembangan produk", False),
        ("Pengendalian produk eksternal yang disediakan", True),
        ("Produksi", True),
        ("Pelepasan atas produk", True),
        ("Kendali atas output yang tidak sesuai", True),
    ]},
    {"bagian": "6. Evaluasi Kinerja", "items": [
        ("Pemantauan, pengukuran, analisis dan evaluasi", True),
        ("Audit internal", True),
        ("Tinjauan Manajemen", True),
    ]},
    {"bagian": "7. Peningkatan", "items": [
        ("Umum", False),
        ("Ketidaksesuaian dan tindakan perbaikan", True),
        ("Peningkatan terus-menerus", False),
    ]},
]


class LaporanAuditKecukupanISO(models.Model):
    """Kecukupan Dokumen ISO 9001 (Tahap 1), FR.MS-SS.26-1 — khusus skema ISO 9001.
    Checklist kecukupan dokumen per klausul ISO 9001:2015, dinilai sebelum audit
    Tahap 2 (lapangan) dilaksanakan."""

    class Kesimpulan(models.TextChoices):
        MEMENUHI = 'MEMENUHI', 'Memenuhi'
        TIDAK_MEMENUHI = 'TIDAK_MEMENUHI', 'Tidak Memenuhi'

    penugasan = models.OneToOneField(
        'core.PenugasanAudit',
        on_delete=models.CASCADE,
        related_name='audit_kecukupan_iso',
        verbose_name='Penugasan Audit',
    )

    kesimpulan = models.CharField(max_length=20, choices=Kesimpulan.choices, blank=True, verbose_name='Kesimpulan')
    catatan = models.TextField(blank=True, verbose_name='Catatan', default='Dapat dilanjutkan ke audit tahap 2.')

    nama_kepala = models.CharField(max_length=255, blank=True, verbose_name='Nama Kepala (Disetujui Oleh)')
    tanggal_kepala = models.DateField(null=True, blank=True, verbose_name='Tanggal Paraf Kepala')

    dibuat_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='audit_kecukupan_iso_dibuat', verbose_name='Diaudit oleh (Auditor)',
    )
    tanggal_dibuat = models.DateField(null=True, blank=True, verbose_name='Tanggal Dibuat')
    disetujui_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='audit_kecukupan_iso_disetujui', verbose_name='Diketahui oleh (Manajer Operasional)',
    )
    tanggal_disetujui = models.DateField(null=True, blank=True, verbose_name='Tanggal Disetujui')

    dibuat_pada = models.DateTimeField(auto_now_add=True)
    diperbarui_pada = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Laporan Audit Kecukupan (ISO 9001)'
        verbose_name_plural = 'Laporan Audit Kecukupan (ISO 9001)'

    def __str__(self):
        return f"Kecukupan Dokumen ISO 9001 — {self.penugasan.formulir.nama_perusahaan}"


class ItemAuditKecukupanISO(models.Model):
    class StatusPemeriksaan(models.TextChoices):
        M = 'M', 'Memenuhi'
        TM = 'TM', 'Tidak Memenuhi'

    laporan = models.ForeignKey(
        LaporanAuditKecukupanISO,
        on_delete=models.CASCADE,
        related_name='item_list',
        verbose_name='Laporan Audit Kecukupan ISO 9001',
    )
    urutan = models.PositiveIntegerField(default=0, verbose_name='Urutan')
    bagian = models.CharField(max_length=100, verbose_name='Bagian')
    nama_persyaratan = models.CharField(max_length=255, verbose_name='Persyaratan')
    wajib = models.BooleanField(default=True, verbose_name='Wajib')
    status_pemeriksaan = models.CharField(max_length=5, choices=StatusPemeriksaan.choices, blank=True, verbose_name='Status Pemeriksaan')
    keterangan = models.TextField(blank=True, verbose_name='Keterangan')

    class Meta:
        verbose_name = 'Item Kecukupan ISO 9001'
        verbose_name_plural = 'Item Kecukupan ISO 9001'
        ordering = ['urutan']

    def __str__(self):
        return f"{self.nama_persyaratan} — {self.get_status_pemeriksaan_display() or 'Belum diperiksa'}"
