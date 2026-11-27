from django.db import models


class ProfilPenandatangan(models.Model):
    """
    Konfigurasi data Kepala Balai sebagai penandatangan sertifikat.
    Hanya boleh ada satu record aktif (singleton).
    """
    nama = models.CharField(max_length=255, verbose_name='Nama Lengkap')
    nip = models.CharField(max_length=30, verbose_name='NIP')
    jabatan = models.CharField(
        max_length=255,
        default='Kepala Balai Standardisasi dan Pelayanan Jasa Industri Bandar Lampung',
        verbose_name='Jabatan',
    )
    nik_bsre = models.CharField(
        max_length=20,
        verbose_name='NIK BSrE',
        help_text='NIK yang terdaftar di sistem BSrE untuk penandatanganan digital.',
    )
    nomor_akreditasi_lspro = models.CharField(
        max_length=50, blank=True,
        verbose_name='Nomor Akreditasi LSPro (KAN)',
        help_text='Contoh: LSPr-035-IDN',
    )
    aktif = models.BooleanField(
        default=True,
        verbose_name='Aktif',
        help_text='Hanya satu profil yang boleh aktif.',
    )
    keterangan_ttd = models.CharField(
        max_length=255,
        default='Ditandatangani secara elektronik',
        verbose_name='Keterangan TTD',
        help_text='Teks keterangan yang muncul di bawah QR Code pada sertifikat.',
    )
    link_qr = models.URLField(
        blank=True,
        verbose_name='Link QR Code',
        help_text='URL yang di-encode dalam QR Code. Kosongkan untuk pakai default.',
    )
    logo_lembaga = models.ImageField(
        upload_to='profil/logo/',
        blank=True,
        null=True,
        verbose_name='Logo Lembaga',
        help_text='Logo yang tampil di sertifikat (PNG/JPG, rekomendasi tinggi 80px).',
    )
    logo_kan = models.ImageField(
        upload_to='profil/logo/',
        blank=True,
        null=True,
        verbose_name='Logo KAN',
        help_text='Logo KAN untuk pojok kanan sertifikat.',
    )
    ttd_x = models.IntegerField(default=390, verbose_name='QR X')
    ttd_y = models.IntegerField(default=20, verbose_name='QR Y')
    ttd_w = models.IntegerField(default=110, verbose_name='QR Lebar')
    ttd_h = models.IntegerField(default=110, verbose_name='QR Tinggi')

    class Meta:
        verbose_name = 'Profil Penandatangan'
        verbose_name_plural = 'Profil Penandatangan'

    def __str__(self):
        return f"{self.nama} — {self.jabatan}"

    @classmethod
    def get_aktif(cls):
        """Ambil profil aktif. Return None jika belum dikonfigurasi."""
        return cls.objects.filter(aktif=True).first()
