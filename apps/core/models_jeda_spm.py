from django.db import models
from django.conf import settings


class JedaSPM(models.Model):
    formulir = models.ForeignKey(
        'core.FormulirPermohonan',
        on_delete=models.CASCADE,
        related_name='jeda_spm',
        verbose_name='Formulir Permohonan',
    )
    mulai_jeda = models.DateField(verbose_name='Mulai Jeda')
    selesai_jeda = models.DateField(null=True, blank=True, verbose_name='Selesai Jeda')
    alasan = models.TextField(verbose_name='Alasan Jeda')
    dijeda_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        verbose_name='Dijeda Oleh',
    )
    resume_otomatis = models.BooleanField(default=False, verbose_name='Resume Otomatis')
    dibuat_pada = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Jeda SPM'
        verbose_name_plural = 'Jeda SPM'
        ordering = ['-mulai_jeda']

    def __str__(self):
        status = f's/d {self.selesai_jeda}' if self.selesai_jeda else 'aktif'
        return f"Jeda {self.formulir.nama_perusahaan} ({self.mulai_jeda} {status})"

    @property
    def aktif(self):
        return self.selesai_jeda is None
