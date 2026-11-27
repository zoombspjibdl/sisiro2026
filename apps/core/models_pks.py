from django.db import models
from django.conf import settings


def pks_upload_path(instance, filename):
    return f"pks/{instance.formulir.pk}/{filename}"


def pks_ttd_upload_path(instance, filename):
    return f"pks_ttd/{instance.formulir.pk}/{filename}"


class PerjanjianKerjaSama(models.Model):
    class Status(models.TextChoices):
        MENUNGGU_TTD = 'MENUNGGU_TTD', 'Menunggu Tanda Tangan'
        DITANDATANGANI = 'DITANDATANGANI', 'Sudah Ditandatangani'
        SELESAI = 'SELESAI', 'Selesai'

    formulir = models.OneToOneField(
        'core.FormulirPermohonan',
        on_delete=models.CASCADE,
        related_name='pks',
        verbose_name='Formulir Permohonan',
    )
    file_pks = models.FileField(
        upload_to=pks_upload_path,
        verbose_name='Dokumen PKS (PDF)',
    )
    catatan = models.TextField(blank=True, verbose_name='Catatan')
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.MENUNGGU_TTD,
        verbose_name='Status PKS',
    )
    file_pks_ttd = models.FileField(
        upload_to=pks_ttd_upload_path,
        blank=True,
        verbose_name='Dokumen PKS Ditandatangani (dari Pemohon)',
    )
    diunggah_pada = models.DateTimeField(auto_now_add=True)
    ttd_diunggah_pada = models.DateTimeField(null=True, blank=True)
    dikonfirmasi_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        verbose_name='Dikonfirmasi Oleh',
    )

    class Meta:
        verbose_name = 'Perjanjian Kerja Sama'
        verbose_name_plural = 'Perjanjian Kerja Sama'
        ordering = ['-diunggah_pada']

    def __str__(self):
        return f"PKS — {self.formulir.nama_perusahaan} ({self.get_status_display()})"
