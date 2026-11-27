from django.db import models
from django.core.exceptions import ValidationError
from .models_form import FormulirPermohonan
from .models_kaji_ulang import DAFTAR_DOKUMEN


def validate_pdf_size(file):
    if file.size > 3 * 1024 * 1024:
        raise ValidationError('Ukuran file maksimal 3MB.')


def upload_dokumen_path(instance, filename):
    return f'dokumen_pendukung/{instance.formulir.id}/{instance.nomor_dokumen}/{filename}'


PILIHAN_DOKUMEN = [(str(d[0]), f"{d[0]}. {d[1]}") for d in DAFTAR_DOKUMEN]


class DokumenPendukung(models.Model):
    formulir = models.ForeignKey(
        FormulirPermohonan, on_delete=models.CASCADE,
        related_name='dokumen_pendukung', verbose_name='Formulir'
    )
    nomor_dokumen = models.CharField(
        max_length=5, choices=PILIHAN_DOKUMEN,
        verbose_name='Jenis Dokumen'
    )
    file = models.FileField(
        upload_to=upload_dokumen_path,
        validators=[validate_pdf_size],
        blank=True, null=True,
        verbose_name='File PDF (maks 3MB)'
    )
    sudah_di_siinas = models.BooleanField(default=False, verbose_name='Sudah di SIINAS')
    keterangan = models.CharField(max_length=255, blank=True, verbose_name='Keterangan')
    diunggah_pada = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Dokumen Pendukung'
        verbose_name_plural = 'Dokumen Pendukung'
        unique_together = ('formulir', 'nomor_dokumen')
        ordering = ['nomor_dokumen']

    def __str__(self):
        return f'Dok {self.nomor_dokumen} – {self.formulir.nama_perusahaan}'

    @property
    def nama_dokumen(self):
        for d in DAFTAR_DOKUMEN:
            if str(d[0]) == self.nomor_dokumen:
                return d[1]
        return self.nomor_dokumen

    @property
    def wajib(self):
        for d in DAFTAR_DOKUMEN:
            if str(d[0]) == self.nomor_dokumen:
                return d[2]
        return True
