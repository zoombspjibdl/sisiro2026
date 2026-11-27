from django.db import models


class KonfigurasiSFTP(models.Model):
    host = models.CharField(max_length=255, verbose_name='Alamat IP / Host Server Tujuan')
    port = models.PositiveIntegerField(default=22, verbose_name='Port SSH')
    username = models.CharField(max_length=100, verbose_name='Username')
    password = models.CharField(max_length=255, blank=True, verbose_name='Password')
    private_key_path = models.CharField(
        max_length=500, blank=True, verbose_name='Path Private Key',
        help_text='Kosongkan jika menggunakan password. Contoh: /home/bspji-node/.ssh/id_rsa',
    )
    remote_dir = models.CharField(
        max_length=500, default='/home/bspji-node/sertifikat/',
        verbose_name='Direktori Tujuan di Server',
        help_text='Path absolut di server tujuan tempat file PDF disimpan.',
    )
    timeout = models.PositiveIntegerField(default=15, verbose_name='Timeout Koneksi (detik)')
    diperbarui_pada = models.DateTimeField(auto_now=True, verbose_name='Terakhir Diperbarui')

    class Meta:
        verbose_name = 'Konfigurasi Server SFTP'
        verbose_name_plural = 'Konfigurasi Server SFTP'

    def __str__(self):
        return f'SFTP → {self.username}@{self.host}:{self.port}'

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        pass

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1, defaults={
            'host': '',
            'port': 22,
            'username': '',
            'password': '',
            'remote_dir': '/home/bspji-node/sertifikat/',
            'timeout': 15,
        })
        return obj
