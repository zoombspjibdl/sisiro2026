from django.db import models
from django.conf import settings


def sertifikat_ttd_upload_path(instance, filename):
    return f"sertifikat_ttd/{instance.formulir.pk}/{filename}"


def sertifikat_signed_upload_path(instance, filename):
    return f"sertifikat_signed/{instance.formulir.pk}/{filename}"


class PermohonanTTD(models.Model):
    """Sertifikat yang diajukan untuk ditandatangani digital oleh Kepala Balai via BSrE."""

    class Status(models.TextChoices):
        MENUNGGU = 'MENUNGGU', 'Menunggu TTD'
        DIPROSES = 'DIPROSES', 'Sedang Diproses'
        SELESAI = 'SELESAI', 'Selesai TTD'
        GAGAL = 'GAGAL', 'Gagal'

    formulir = models.OneToOneField(
        'core.FormulirPermohonan',
        on_delete=models.CASCADE,
        related_name='permohonan_ttd',
        verbose_name='Formulir Permohonan',
        limit_choices_to={'status': 'TERBIT'},
    )
    file_sertifikat = models.FileField(
        upload_to=sertifikat_ttd_upload_path,
        verbose_name='File Sertifikat (PDF)',
        help_text='Upload file PDF sertifikat yang akan ditandatangani.',
    )
    file_sertifikat_signed = models.FileField(
        upload_to=sertifikat_signed_upload_path,
        blank=True, null=True,
        verbose_name='File Sertifikat Ter-TTD (PDF)',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.MENUNGGU,
        verbose_name='Status TTD',
    )
    catatan = models.TextField(blank=True, verbose_name='Catatan / Pesan Error')
    diajukan_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='ttd_diajukan',
        verbose_name='Diajukan Oleh',
    )
    ditandatangani_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='ttd_ditandatangani',
        verbose_name='Ditandatangani Oleh',
    )
    dibuat_pada = models.DateTimeField(auto_now_add=True)
    ditandatangani_pada = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'Permohonan TTD'
        verbose_name_plural = 'Permohonan Tanda Tangan Digital'
        ordering = ['-dibuat_pada']

    def __str__(self):
        return f"TTD — {self.formulir.nama_perusahaan} [{self.get_status_display()}]"


def amandemen_upload_path(instance, filename):
    return f"sertifikat/amandemen/{instance.formulir_id}/{filename}"


class AmandemenSertifikat(models.Model):
    formulir = models.ForeignKey(
        'core.FormulirPermohonan',
        on_delete=models.CASCADE,
        related_name='amandemen_set',
        verbose_name='Formulir Permohonan',
    )
    nomor_amandemen = models.PositiveSmallIntegerField(
        verbose_name='Ke-',
        editable=False,
        default=1,
    )
    alasan = models.TextField(verbose_name='Alasan Amandemen')
    tanggal = models.DateField(verbose_name='Tanggal Amandemen')
    file_sertifikat = models.FileField(
        upload_to=amandemen_upload_path,
        blank=True, null=True,
        verbose_name='File Sertifikat Amandemen (PDF)',
        help_text='Upload PDF sertifikat amandemen yang sudah ditandatangani.',
    )
    dibuat_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        verbose_name='Dibuat Oleh',
        related_name='amandemen_dibuat',
    )
    catatan = models.TextField(blank=True, verbose_name='Catatan Tambahan')
    dibuat_pada = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['formulir', 'nomor_amandemen']
        verbose_name = 'Amandemen Sertifikat'
        verbose_name_plural = 'Amandemen Sertifikat'

    def __str__(self):
        return f"Amandemen ke-{self.nomor_amandemen} \u2014 {self.formulir.nama_perusahaan}"

    def save(self, *args, **kwargs):
        if not self.pk:
            last = AmandemenSertifikat.objects.filter(
                formulir=self.formulir
            ).order_by('nomor_amandemen').last()
            self.nomor_amandemen = (last.nomor_amandemen + 1) if last else 1
        super().save(*args, **kwargs)

    def teks_sertifikat(self):
        """Teks siap tempel di bawah Dikeluarkan di/Tanggal pada sertifikat."""
        from django.utils.formats import date_format
        tgl = date_format(self.tanggal, format='j F Y', use_l10n=True)
        evaluasi = getattr(self.formulir, 'evaluasi_audit', None)
        nomor_asal = evaluasi.nomor_sertifikat if evaluasi else '-'
        tgl_asal = (
            date_format(self.formulir.tanggal_terbit_sertifikat, format='j F Y', use_l10n=True)
            if self.formulir.tanggal_terbit_sertifikat else '-'
        )
        return (
            "AMANDEMEN KE-" + str(self.nomor_amandemen) + "\n\n"
            "Sertifikat No. " + nomor_asal + " tanggal " + tgl_asal +
            " dinyatakan TIDAK BERLAKU sejak tanggal amandemen ini diterbitkan (" + tgl + ").\n\n"
            "Alasan: " + self.alasan
        )
