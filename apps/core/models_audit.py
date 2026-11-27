from django.db import models
from django.db.models import Q
from django.conf import settings
import re


class PenugasanAudit(models.Model):
    class Status(models.TextChoices):
        DIJADWALKAN = 'DIJADWALKAN', 'Dijadwalkan'
        BERLANGSUNG = 'BERLANGSUNG', 'Sedang Berlangsung'
        SELESAI = 'SELESAI', 'Selesai'
        DITUNDA = 'DITUNDA', 'Ditunda'

    formulir = models.OneToOneField(
        'core.FormulirPermohonan',
        on_delete=models.CASCADE,
        related_name='penugasan_audit',
        verbose_name='Formulir Permohonan',
    )
    auditor = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        limit_choices_to=Q(is_active=True) & (Q(role='AUDITOR') | Q(peran_tambahan__contains=['AUDITOR'])),
        related_name='penugasan_sebagai_auditor',
        verbose_name='Anggota Tim Auditor',
        blank=True,
    )
    lead_auditor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        limit_choices_to=Q(is_active=True) & (Q(role='AUDITOR') | Q(peran_tambahan__contains=['AUDITOR'])),
        related_name='penugasan_sebagai_lead',
        verbose_name='Lead Auditor',
        help_text='Lead Auditor yang berhak mengisi checklist audit.',
    )
    petugas_sampel = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        limit_choices_to=Q(is_active=True) & (Q(role='PPC') | Q(peran_tambahan__contains=['PPC'])),
        related_name='penugasan_sebagai_ppc',
        verbose_name='Petugas Pengambil Contoh',
    )
    tanggal_audit = models.DateField(verbose_name='Tanggal Rencana Audit')
    tanggal_sampel = models.DateField(
        null=True, blank=True,
        verbose_name='Tanggal Pengambilan Contoh',
    )
    lokasi_audit = models.TextField(blank=True, verbose_name='Lokasi Audit')
    catatan = models.TextField(blank=True, verbose_name='Catatan Penugasan')
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DIJADWALKAN,
        verbose_name='Status Audit',
    )
    checklist_dipilih = models.JSONField(
        default=list, blank=True,
        verbose_name='Checklist yang Digunakan',
        help_text='Ditentukan oleh Manajer Operasional. Kosongkan untuk deteksi otomatis dari Standar Sertifikasi pada formulir.',
    )
    sertifikat_uji_produk = models.FileField(
        upload_to='sertifikat_uji/%Y/',
        null=True, blank=True,
        verbose_name='Sertifikat Hasil Uji Produk',
        help_text='Upload file sertifikat hasil uji produk dari laboratorium (PDF/gambar).',
    )
    dibuat_pada = models.DateTimeField(auto_now_add=True)
    diperbarui_pada = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Penugasan Audit'
        verbose_name_plural = 'Penugasan Audit'
        ordering = ['-dibuat_pada']

    def __str__(self):
        return f"Audit — {self.formulir.nama_perusahaan} ({self.get_status_display()})"

    def daftar_auditor(self):
        parts = []
        if self.lead_auditor:
            parts.append(f'{self.lead_auditor.get_full_name() or self.lead_auditor.username} (Lead)')
        for u in self.auditor.all():
            if not self.lead_auditor or u.pk != self.lead_auditor.pk:
                parts.append(u.get_full_name() or u.username)
        return ', '.join(parts) if parts else '—'

    def daftar_petugas_sampel(self):
        if not self.petugas_sampel:
            return '—'
        return self.petugas_sampel.get_full_name() or self.petugas_sampel.username
