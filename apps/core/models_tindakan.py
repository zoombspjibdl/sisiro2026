from django.db import models
from django.conf import settings


def laporan_audit_path(instance, filename):
    return f"laporan_audit/{instance.penugasan.pk}/{filename}"


def bukti_perbaikan_path(instance, filename):
    item = instance.checklist_item
    return f"bukti_perbaikan/{item.checklist.penugasan.pk}/{item.pk}/{filename}"


class HasilAuditUpload(models.Model):
    """Admin upload PDF laporan audit yang sudah ditandatangani."""
    penugasan = models.OneToOneField(
        'core.PenugasanAudit',
        on_delete=models.CASCADE,
        related_name='hasil_audit',
        verbose_name='Penugasan Audit',
    )
    file_laporan = models.FileField(
        upload_to=laporan_audit_path,
        verbose_name='File Laporan Audit (PDF)',
    )
    catatan = models.TextField(blank=True, verbose_name='Catatan')
    diunggah_pada = models.DateTimeField(auto_now_add=True)
    diunggah_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        verbose_name='Diunggah Oleh',
    )

    class Meta:
        verbose_name = 'Hasil Audit Upload'
        verbose_name_plural = 'Hasil Audit Upload'

    def __str__(self):
        return f"Laporan — {self.penugasan.formulir.nama_perusahaan}"


class TindakanPerbaikan(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        DIAJUKAN = 'DIAJUKAN', 'Diajukan'
        DITERIMA = 'DITERIMA', 'Diterima'
        DITOLAK = 'DITOLAK', 'Perlu Revisi'

    item = models.OneToOneField(
        'core.ItemChecklistISO',
        on_delete=models.CASCADE,
        related_name='tindakan_perbaikan',
        verbose_name='Item Temuan (ISO 9001)',
        null=True, blank=True,
    )
    item_haccp = models.OneToOneField(
        'core.ItemChecklistHACCP',
        on_delete=models.CASCADE,
        related_name='tindakan_perbaikan',
        verbose_name='Item Temuan (HACCP)',
        null=True, blank=True,
    )
    item_iso22000 = models.OneToOneField(
        'core.ItemChecklistISO22000',
        on_delete=models.CASCADE,
        related_name='tindakan_perbaikan',
        verbose_name='Item Temuan (ISO 22000)',
        null=True, blank=True,
    )
    akar_masalah = models.TextField(blank=True, verbose_name='Akar Masalah')
    tindakan_perbaikan = models.TextField(blank=True, verbose_name='Tindakan Perbaikan')
    target_selesai = models.DateField(null=True, blank=True, verbose_name='Target Selesai')
    bukti_file = models.FileField(
        upload_to=bukti_perbaikan_path,
        blank=True,
        verbose_name='Bukti Perbaikan (PDF/Gambar)',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name='Status',
    )
    catatan_verifikator = models.TextField(blank=True, verbose_name='Catatan Verifikator')
    diajukan_pada = models.DateTimeField(null=True, blank=True)
    diverifikasi_pada = models.DateTimeField(null=True, blank=True)
    diverifikasi_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        verbose_name='Diverifikasi Oleh',
    )

    class Meta:
        verbose_name = 'Tindakan Perbaikan'
        verbose_name_plural = 'Tindakan Perbaikan'

    @property
    def checklist_item(self):
        """Item temuan yang sebenarnya, apapun tipe checklist-nya (ISO 9001 / HACCP / ISO 22000)."""
        return self.item or self.item_haccp or self.item_iso22000

    def __str__(self):
        return f"Perbaikan {self.checklist_item.id_klausul} — {self.get_status_display()}"

    @property
    def is_overdue(self):
        if self.status == self.Status.DITERIMA:
            return False
        if not self.target_selesai:
            return False
        from django.utils import timezone
        return self.target_selesai < timezone.now().date()


class RiwayatTindakanPerbaikan(models.Model):
    class HasilReview(models.TextChoices):
        DITERIMA = 'DITERIMA', 'Diterima'
        DITOLAK  = 'DITOLAK',  'Perlu Revisi'

    tindakan = models.ForeignKey(
        TindakanPerbaikan,
        on_delete=models.CASCADE,
        related_name='riwayat',
        verbose_name='Tindakan Perbaikan',
    )
    iterasi = models.PositiveSmallIntegerField(verbose_name='Iterasi ke-')

    # Snapshot pengajuan
    akar_masalah       = models.TextField(blank=True, verbose_name='Akar Masalah')
    tindakan_perbaikan = models.TextField(blank=True, verbose_name='Tindakan Perbaikan')
    target_selesai     = models.DateField(null=True, blank=True, verbose_name='Target Selesai')
    bukti_file         = models.FileField(
        upload_to='bukti_perbaikan_riwayat/',
        blank=True,
        verbose_name='Bukti Perbaikan',
    )
    diajukan_oleh  = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='riwayat_ajukan',
        verbose_name='Diajukan Oleh',
    )
    diajukan_pada  = models.DateTimeField(auto_now_add=True, verbose_name='Diajukan Pada')

    # Review
    hasil_review   = models.CharField(
        max_length=10, choices=HasilReview.choices,
        null=True, blank=True, verbose_name='Hasil Review',
    )
    catatan_reviewer = models.TextField(blank=True, verbose_name='Catatan Reviewer')
    diulas_oleh    = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='riwayat_ulas',
        verbose_name='Diulas Oleh',
    )
    diulas_pada    = models.DateTimeField(null=True, blank=True, verbose_name='Diulas Pada')

    class Meta:
        verbose_name          = 'Riwayat Tindakan Perbaikan'
        verbose_name_plural   = 'Riwayat Tindakan Perbaikan'
        ordering              = ['tindakan', 'iterasi']
        unique_together       = [('tindakan', 'iterasi')]

    def __str__(self):
        return f"Iterasi {self.iterasi} — {self.tindakan.item.id_klausul}"

    @property
    def label_iterasi(self):
        roman = ['I','II','III','IV','V','VI','VII','VIII','IX','X']
        idx = self.iterasi - 1
        return roman[idx] if idx < len(roman) else str(self.iterasi)
