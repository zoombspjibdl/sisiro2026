from django.db import models
from django.conf import settings


class PenilaianKinerja(models.Model):
    NILAI_CHOICES = [(1, '1 - Kurang'), (2, '2 - Cukup'), (3, '3 - Baik'), (4, '4 - Amat Baik')]

    penugasan = models.OneToOneField(
        'core.PenugasanAudit',
        on_delete=models.CASCADE,
        related_name='penilaian_kinerja',
        verbose_name='Penugasan Audit',
    )
    # 8 aspek penilaian
    nilai_1 = models.PositiveSmallIntegerField(choices=NILAI_CHOICES, null=True, blank=True, verbose_name='Kematangan dan profesionalisme')
    nilai_2 = models.PositiveSmallIntegerField(choices=NILAI_CHOICES, null=True, blank=True, verbose_name='Kemampuan berkomunikasi')
    nilai_3 = models.PositiveSmallIntegerField(choices=NILAI_CHOICES, null=True, blank=True, verbose_name='Kerjasama dengan perusahaan')
    nilai_4 = models.PositiveSmallIntegerField(choices=NILAI_CHOICES, null=True, blank=True, verbose_name='Kepemimpinan')
    nilai_5 = models.PositiveSmallIntegerField(choices=NILAI_CHOICES, null=True, blank=True, verbose_name='Pengalokasian waktu untuk audit')
    nilai_6 = models.PositiveSmallIntegerField(choices=NILAI_CHOICES, null=True, blank=True, verbose_name='Kemampuan teknis')
    nilai_7 = models.PositiveSmallIntegerField(choices=NILAI_CHOICES, null=True, blank=True, verbose_name='Tanggungjawab dalam bekerja')
    nilai_8 = models.PositiveSmallIntegerField(choices=NILAI_CHOICES, null=True, blank=True, verbose_name='Lain-lain')

    komentar = models.TextField(blank=True, verbose_name='Komentar Tambahan')
    nama_penilai = models.CharField(max_length=200, blank=True, verbose_name='Nama Pimpinan Perusahaan')
    tanggal_penilaian = models.DateField(null=True, blank=True, verbose_name='Tanggal Penilaian')
    sudah_diisi = models.BooleanField(default=False, verbose_name='Sudah Diisi')

    dibuat_pada = models.DateTimeField(auto_now_add=True)
    diperbarui_pada = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Penilaian Kinerja Auditor'
        verbose_name_plural = 'Penilaian Kinerja Auditor'

    def __str__(self):
        return f"Penilaian — {self.penugasan.formulir.nama_perusahaan}"

    @property
    def aspek_list(self):
        return [
            (1, 'Kematangan dan profesionalisme', self.nilai_1),
            (2, 'Kemampuan berkomunikasi', self.nilai_2),
            (3, 'Kerjasama dengan perusahaan', self.nilai_3),
            (4, 'Kepemimpinan', self.nilai_4),
            (5, 'Pengalokasian waktu untuk audit', self.nilai_5),
            (6, 'Kemampuan teknis', self.nilai_6),
            (7, 'Tanggungjawab dalam bekerja', self.nilai_7),
            (8, 'Lain-lain', self.nilai_8),
        ]


ASPEK_LABELS = [
    'Kematangan dan profesionalisme',
    'Kemampuan berkomunikasi',
    'Kerjasama dengan perusahaan',
    'Kepemimpinan',
    'Pengalokasian waktu untuk audit',
    'Kemampuan teknis',
    'Tanggungjawab dalam bekerja',
    'Lain-lain',
]


class PenilaianPerAuditor(models.Model):
    NILAI_CHOICES = [(1, '1 - Kurang'), (2, '2 - Cukup'), (3, '3 - Baik'), (4, '4 - Amat Baik')]

    penugasan = models.ForeignKey(
        'core.PenugasanAudit',
        on_delete=models.CASCADE,
        related_name='penilaian_per_auditor',
        verbose_name='Penugasan Audit',
    )
    auditor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='penilaian_diterima',
        verbose_name='Auditor',
    )
    nilai_1 = models.PositiveSmallIntegerField(choices=NILAI_CHOICES, null=True, blank=True)
    nilai_2 = models.PositiveSmallIntegerField(choices=NILAI_CHOICES, null=True, blank=True)
    nilai_3 = models.PositiveSmallIntegerField(choices=NILAI_CHOICES, null=True, blank=True)
    nilai_4 = models.PositiveSmallIntegerField(choices=NILAI_CHOICES, null=True, blank=True)
    nilai_5 = models.PositiveSmallIntegerField(choices=NILAI_CHOICES, null=True, blank=True)
    nilai_6 = models.PositiveSmallIntegerField(choices=NILAI_CHOICES, null=True, blank=True)
    nilai_7 = models.PositiveSmallIntegerField(choices=NILAI_CHOICES, null=True, blank=True)
    nilai_8 = models.PositiveSmallIntegerField(choices=NILAI_CHOICES, null=True, blank=True)

    class Meta:
        unique_together = ('penugasan', 'auditor')
        verbose_name = 'Penilaian Per Auditor'
        verbose_name_plural = 'Penilaian Per Auditor'

    def __str__(self):
        return f"Penilaian {self.auditor} — {self.penugasan}"

    def aspek_list(self):
        return [
            (i + 1, ASPEK_LABELS[i], getattr(self, f'nilai_{i+1}'))
            for i in range(8)
        ]
