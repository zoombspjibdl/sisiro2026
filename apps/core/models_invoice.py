from django.db import models
from django.conf import settings


def invoice_upload_path(instance, filename):
    return f"invoice/{instance.formulir.pk}/{filename}"


def bukti_bayar_upload_path(instance, filename):
    return f"bukti_bayar/{instance.formulir.pk}/{filename}"


class Invoice(models.Model):
    class StatusBayar(models.TextChoices):
        MENUNGGU = 'MENUNGGU', 'Menunggu Pembayaran'
        DIBAYAR = 'DIBAYAR', 'Sudah Dibayar'
        DIKONFIRMASI = 'DIKONFIRMASI', 'Dikonfirmasi'

    formulir = models.OneToOneField(
        'core.FormulirPermohonan',
        on_delete=models.CASCADE,
        related_name='invoice',
        verbose_name='Formulir Permohonan',
    )
    file_invoice = models.FileField(
        upload_to=invoice_upload_path,
        verbose_name='File Invoice (PDF)',
    )
    catatan_invoice = models.TextField(blank=True, verbose_name='Catatan Invoice')
    status_bayar = models.CharField(
        max_length=20,
        choices=StatusBayar.choices,
        default=StatusBayar.MENUNGGU,
        verbose_name='Status Pembayaran',
    )
    file_bukti_bayar = models.FileField(
        upload_to=bukti_bayar_upload_path,
        blank=True,
        verbose_name='Bukti Pembayaran (dari Pemohon)',
    )
    diunggah_pada = models.DateTimeField(auto_now_add=True, verbose_name='Invoice Diunggah')
    bukti_diunggah_pada = models.DateTimeField(null=True, blank=True, verbose_name='Bukti Bayar Diunggah')
    dikonfirmasi_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        verbose_name='Dikonfirmasi Oleh',
    )

    class Meta:
        verbose_name = 'Invoice'
        verbose_name_plural = 'Invoice'
        ordering = ['-diunggah_pada']

    def __str__(self):
        return f"Invoice — {self.formulir.nama_perusahaan} ({self.get_status_bayar_display()})"
