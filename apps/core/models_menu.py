from django.db import models


class KonfigurasiMenuRole(models.Model):
    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'Admin'
        VERIFIKATOR = 'VERIFIKATOR', 'Verifikator'
        PIC_OPERASIONAL = 'PIC_OPERASIONAL', 'PIC Operasional'

    role = models.CharField(
        max_length=20, choices=Role.choices, unique=True,
        verbose_name='Role',
    )

    # ── Grup Permohonan ─────────────────────────────────────────────────────
    menu_dashboard           = models.BooleanField(default=True,  verbose_name='Dashboard')
    menu_formulir            = models.BooleanField(default=True,  verbose_name='Daftar Formulir Permohonan')
    menu_kaji_ulang          = models.BooleanField(default=True,  verbose_name='Kaji Ulang Permohonan')
    menu_audit_lapangan      = models.BooleanField(default=True,  verbose_name='Audit Lapangan')
    menu_tindakan_perbaikan  = models.BooleanField(default=True,  verbose_name='Tindakan Perbaikan')
    menu_evaluasi_audit      = models.BooleanField(default=True,  verbose_name='Evaluasi Audit')

    # ── Grup Pengaturan Sistem (umumnya ADMIN saja) ─────────────────────────
    menu_pengguna            = models.BooleanField(default=False, verbose_name='Pengguna')
    menu_setting_sftp        = models.BooleanField(default=False, verbose_name='Setting SFTP')
    menu_setting_notifikasi  = models.BooleanField(default=False, verbose_name='Setting Notifikasi')

    class Meta:
        verbose_name = 'Konfigurasi Menu'
        verbose_name_plural = 'Konfigurasi Menu'
        ordering = ['role']

    def __str__(self):
        return f'Menu — {self.get_role_display()}'
