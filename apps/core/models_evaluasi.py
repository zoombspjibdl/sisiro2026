from django.db import models
from django.conf import settings


class EvaluasiAudit(models.Model):
    class Rekomendasi(models.TextChoices):
        PENDING = 'PENDING', 'Menunggu Evaluasi'
        TERBITKAN = 'TERBITKAN', 'Rekomendasikan Terbitkan Sertifikat'
        AUDIT_ULANG = 'AUDIT_ULANG', 'Perlu Audit Ulang'

    formulir = models.OneToOneField(
        'core.FormulirPermohonan',
        on_delete=models.CASCADE,
        related_name='evaluasi_audit',
        verbose_name='Formulir Permohonan',
    )
    kesimpulan_evaluasi = models.TextField(
        blank=True,
        verbose_name='Kesimpulan Evaluasi',
        help_text='Ringkasan hasil evaluasi seluruh proses dari pengajuan hingga penutupan temuan.',
    )
    rekomendasi = models.CharField(
        max_length=20,
        choices=Rekomendasi.choices,
        default=Rekomendasi.PENDING,
        verbose_name='Rekomendasi',
    )
    dievaluasi_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        verbose_name='Dievaluasi Oleh',
    )
    tanggal_evaluasi = models.DateField(null=True, blank=True, verbose_name='Tanggal Evaluasi')
    nomor_sertifikat = models.CharField(
        max_length=100, blank=True,
        verbose_name='Nomor Sertifikat',
        help_text='Contoh: LSPr-BRS-BL-121-2024',
    )
    tanggal_berlaku_sampai = models.DateField(
        null=True, blank=True,
        verbose_name='Tanggal Berlaku Sampai',
        help_text='Kosongkan untuk otomatis 5 tahun dari tanggal terbit.',
    )
    # Pengiriman sertifikat ke server SFTP
    sftp_terkirim_pada = models.DateTimeField(null=True, blank=True, verbose_name='Terkirim ke Server')
    sftp_terkirim_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='kirim_sertifikat',
        verbose_name='Dikirim Oleh',
    )
    sftp_nama_file = models.CharField(max_length=255, blank=True, verbose_name='Nama File di Server')
    sftp_status_terakhir = models.TextField(blank=True, verbose_name='Log Pengiriman Terakhir')


    nomor_rekomendasi = models.CharField(
        max_length=100, blank=True,
        verbose_name='Nomor Surat Rekomendasi',
        help_text='Contoh: 123/BSPJI-BL/IV/2025',
    )

    # === UNSUR PENILAIAN AUDIT ===
    NILAI_CHOICES = [('M', 'Memenuhi'), ('T', 'Tidak'), ('', '—')]

    penilaian_1 = models.CharField(
        max_length=1, blank=True, choices=NILAI_CHOICES,
        verbose_name='1. Persyaratan administrasi berkas permohonan',
        help_text='tipe 1b/4/5',
    )
    penilaian_2 = models.CharField(
        max_length=1, blank=True, choices=NILAI_CHOICES,
        verbose_name='2. Kelengkapan Dokumen Sistem Mutu',
        help_text='tipe 5',
    )
    penilaian_3 = models.CharField(
        max_length=1, blank=True, choices=NILAI_CHOICES,
        verbose_name='3. Kesesuaian penerapan Dokumen Sistem Mutu',
        help_text='tipe 5',
    )
    penilaian_4 = models.CharField(
        max_length=1, blank=True, choices=NILAI_CHOICES,
        verbose_name='4. Kesesuaian dengan Peraturan Perundangan',
        help_text='tipe 1b/4/5',
    )
    penilaian_5 = models.CharField(
        max_length=1, blank=True, choices=NILAI_CHOICES,
        verbose_name='5. Kesesuaian Mutu Produk dengan standar yang diacu',
        help_text='tipe 1b/4/5',
    )
    penilaian_6 = models.CharField(
        max_length=1, blank=True, choices=NILAI_CHOICES,
        verbose_name='6. Pengambilan Contoh',
        help_text='tipe 4/5',
    )
    penilaian_7 = models.CharField(
        max_length=1, blank=True, choices=NILAI_CHOICES,
        verbose_name='7. Verifikasi Tindakan Perbaikan',
        help_text='tipe 4/5',
    )
    dibuat_pada = models.DateTimeField(auto_now_add=True)
    diperbarui_pada = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Evaluasi Audit'
        verbose_name_plural = 'Evaluasi Audit'
        ordering = ['-dibuat_pada']

    def __str__(self):
        return f"Evaluasi — {self.formulir.nama_perusahaan} ({self.get_rekomendasi_display()})"
