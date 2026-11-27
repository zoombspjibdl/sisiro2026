from django.db import models


class HariLibur(models.Model):
    tanggal = models.DateField(unique=True, verbose_name='Tanggal')
    keterangan = models.CharField(max_length=200, verbose_name='Keterangan')

    class Meta:
        verbose_name = 'Hari Libur Nasional'
        verbose_name_plural = 'Hari Libur Nasional'
        ordering = ['tanggal']

    def __str__(self):
        return f"{self.tanggal.strftime('%d %b %Y')} — {self.keterangan}"
