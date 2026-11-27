from django.db import models


class KonfigurasiWAGateway(models.Model):
    api_url = models.CharField(
        max_length=255,
        default='http://36.91.220.133:8000',
        verbose_name='URL Gateway',
        help_text='Contoh: http://36.91.220.133:8000',
    )
    api_key = models.CharField(
        max_length=255, blank=True,
        verbose_name='API Key',
        help_text='API Key user di CloudLinkd. Lihat di menu Profil gateway.',
    )
    token_pengirim = models.CharField(
        max_length=100,
        verbose_name='Nomor Pengirim (Sender)',
        help_text='Nomor WA pengirim yang terdaftar dan terhubung di gateway (contoh: 6281279153778).',
        blank=True,
    )
    aktif = models.BooleanField(
        default=True,
        verbose_name='Aktifkan Notifikasi WA',
        help_text='Nonaktifkan untuk menghentikan semua notifikasi sementara.',
    )

    # ── Notifikasi ke Pemohon ────────────────────────────────────────────
    notif_permohonan_diterima = models.BooleanField(
        default=True, verbose_name='Permohonan diterima (submit awal)')
    notif_permohonan_disetujui_ditolak = models.BooleanField(
        default=True, verbose_name='Permohonan disetujui / ditolak')
    notif_sertifikat_terbit = models.BooleanField(
        default=True, verbose_name='Sertifikat terbit')
    notif_invoice_tersedia = models.BooleanField(
        default=True, verbose_name='Invoice tersedia')
    notif_pembayaran_dikonfirmasi = models.BooleanField(
        default=True, verbose_name='Pembayaran dikonfirmasi')
    notif_pks_tersedia = models.BooleanField(
        default=True, verbose_name='PKS (Perjanjian Kerja Sama) tersedia')
    notif_audit_dijadwalkan = models.BooleanField(
        default=True, verbose_name='Audit dijadwalkan')
    notif_tindakan_diverifikasi = models.BooleanField(
        default=True, verbose_name='Hasil verifikasi tindakan perbaikan')
    notif_pengingat_bulanan = models.BooleanField(
        default=True, verbose_name='Pengingat surveilans & resertifikasi (bulanan)')

    # ── Notifikasi ke Auditor / PIC ──────────────────────────────────────
    notif_pendaftaran_baru_pic = models.BooleanField(
        default=True, verbose_name='Pendaftaran pemohon baru (ke PIC Operasional)')
    notif_penugasan_auditor = models.BooleanField(
        default=True, verbose_name='Penugasan audit baru (ke auditor & PPC)')
    notif_bukti_tindakan_auditor = models.BooleanField(
        default=True, verbose_name='Bukti tindakan perbaikan diunggah (ke auditor)')

    diperbarui_pada = models.DateTimeField(auto_now=True, verbose_name='Terakhir Diperbarui')

    class Meta:
        verbose_name = 'Konfigurasi WA Gateway'
        verbose_name_plural = 'Konfigurasi WA Gateway'

    def __str__(self):
        status = 'Aktif' if self.aktif else 'Nonaktif'
        return f'WA Gateway ({status}) — {self.api_url}'

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        pass

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1, defaults={
            'api_url': 'http://36.91.220.133:8000',
            'api_key': '',
            'token_pengirim': '',
            'aktif': False,
        })
        return obj
