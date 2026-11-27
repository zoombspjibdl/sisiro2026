from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _


# ==============================================================================
# 1. CUSTOM USER MODEL
# ==============================================================================

class User(AbstractUser):
    """
    Custom user model dengan tambahan field 'role'.
    Menggantikan django.contrib.auth.models.User secara penuh.
    Pastikan AUTH_USER_MODEL = 'core.User' di settings.py.
    """

    class Role(models.TextChoices):
        ADMIN = 'ADMIN', _('Admin')
        VERIFIKATOR = 'VERIFIKATOR', _('Verifikator')
        PIC_OPERASIONAL = 'PIC_OPERASIONAL', _('PIC Operasional')
        AUDITOR = 'AUDITOR', _('Auditor')
        PEMOHON = 'PEMOHON', _('Pemohon')
        PPC = 'PPC', _('Petugas Pengambil Contoh')
        EVALUATOR = 'EVALUATOR', _('Evaluator')
        MO = 'MO', _('Manajer Operasional')

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.PEMOHON,
        verbose_name='Peran Pengguna',
    )
    no_hp = models.CharField(
        max_length=20, blank=True,
        verbose_name='Nomor HP / WhatsApp',
        help_text='Format: 08xx atau 628xx. Digunakan untuk notifikasi WhatsApp.',
    )
    kompetensi = models.ManyToManyField(
        'core.KompetensiAuditor',
        blank=True,
        verbose_name='Kompetensi',
        related_name='auditor_set',
        help_text='Centang kompetensi yang dimiliki auditor ini.',
    )

    peran_tambahan = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Peran Tambahan',
        help_text='Peran/akses tambahan selain peran utama.',
    )

    STAFF_ROLES = {'ADMIN', 'VERIFIKATOR', 'PIC_OPERASIONAL', 'AUDITOR', 'PPC', 'EVALUATOR', 'MO'}
    # Role yang mendapat akses luas ke semua model admin (kecuali yang diblokir eksplisit)
    BROAD_ADMIN_ROLES = {'ADMIN', 'VERIFIKATOR', 'PIC_OPERASIONAL', 'MO'}

    def semua_peran(self):
        peran = {self.role}
        peran.update(self.peran_tambahan or [])
        return peran

    def has_role(self, *roles):
        return bool(self.semua_peran() & set(roles))

    class Meta:
        verbose_name = 'Pengguna'
        verbose_name_plural = 'Pengguna'

    def _has_broad_admin_access(self):
        return self.is_active and bool(self.semua_peran() & self.BROAD_ADMIN_ROLES)

    def has_perm(self, perm, obj=None):
        if self.is_active and bool(self.semua_peran() & self.STAFF_ROLES):
            return True
        return super().has_perm(perm, obj)

    def has_module_perms(self, app_label):
        # Semua role internal boleh masuk admin; kontrol akses per model
        # ditangani masing-masing ModelAdmin (EvaluatorOrAdminMixin, dll.)
        if self.is_active and bool(self.semua_peran() & self.STAFF_ROLES):
            return True
        return super().has_module_perms(app_label)

    def save(self, *args, **kwargs):
        # Role internal otomatis mendapat akses admin (is_staff)
        if self.semua_peran() & self.STAFF_ROLES:
            self.is_staff = True
        else:
            self.is_staff = False
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"


# ==============================================================================
# 2. MASTER DATA
# ==============================================================================

class SektorSNI(models.Model):
    """Master data sektor SNI, misal: AMDK, Minyak Goreng, Elektronik."""

    nama = models.CharField(max_length=100, unique=True, verbose_name='Nama Sektor')
    deskripsi = models.TextField(blank=True, verbose_name='Deskripsi')

    class Meta:
        verbose_name = 'Sektor SNI'
        verbose_name_plural = 'Sektor SNI'
        ordering = ['nama']

    def __str__(self):
        return self.nama


class DaftarSNI(models.Model):
    """Daftar standar SNI yang tersedia untuk disertifikasi."""

    judul = models.CharField(max_length=255, verbose_name='Judul SNI')
    nomor_sni = models.CharField(
        max_length=50,
        unique=True,
        verbose_name='Nomor SNI',
        help_text='Contoh: SNI 01-3553-2006',
    )
    sektor = models.ForeignKey(
        SektorSNI,
        on_delete=models.PROTECT,  # Cegah hapus sektor jika masih ada SNI terkait
        related_name='daftar_sni',
        verbose_name='Sektor',
    )
    is_aktif = models.BooleanField(default=True, verbose_name='Status Aktif')

    class Meta:
        verbose_name = 'Daftar SNI'
        verbose_name_plural = 'Daftar SNI'
        ordering = ['nomor_sni']

    def __str__(self):
        return f"{self.nomor_sni} - {self.judul}"


# ==============================================================================
# 3. DATA PERMOHONAN
# ==============================================================================

class Perusahaan(models.Model):
    """Data perusahaan pemohon sertifikasi."""

    nama = models.CharField(max_length=255, verbose_name='Nama Perusahaan')
    nib = models.CharField(
        max_length=30,
        unique=True,
        verbose_name='NIB',
        help_text='Nomor Induk Berusaha',
    )
    alamat = models.TextField(verbose_name='Alamat Lengkap')
    nama_kontak = models.CharField(max_length=150, verbose_name='Nama Kontak PIC')
    email_kontak = models.EmailField(blank=True, verbose_name='Email Kontak')
    telepon_kontak = models.CharField(max_length=20, blank=True, verbose_name='Telepon Kontak')

    class Meta:
        verbose_name = 'Perusahaan'
        verbose_name_plural = 'Perusahaan'
        ordering = ['nama']

    def __str__(self):
        return f"{self.nama} (NIB: {self.nib})"


class PermohonanSertifikasi(models.Model):
    """Inti dari sistem: permohonan sertifikasi SNI dari sebuah perusahaan."""

    class Status(models.TextChoices):
        DRAFT = 'DRAFT', _('Draft')
        DIAJUKAN = 'DIAJUKAN', _('Diajukan')
        VERIFIKASI = 'VERIFIKASI', _('Dalam Verifikasi')
        AUDIT = 'AUDIT', _('Dalam Audit')
        SELESAI = 'SELESAI', _('Selesai')
        DITOLAK = 'DITOLAK', _('Ditolak')

    perusahaan = models.ForeignKey(
        Perusahaan,
        on_delete=models.PROTECT,
        related_name='permohonan',
        verbose_name='Perusahaan',
    )
    sni = models.ForeignKey(
        DaftarSNI,
        on_delete=models.PROTECT,
        related_name='permohonan',
        verbose_name='SNI yang Dimohon',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name='Status Permohonan',
    )
    tanggal_pengajuan = models.DateField(
        null=True,
        blank=True,
        verbose_name='Tanggal Pengajuan',
    )
    catatan_internal = models.TextField(
        blank=True,
        verbose_name='Catatan Internal',
        help_text='Catatan untuk keperluan internal tim verifikator/auditor.',
    )
    dibuat_pada = models.DateTimeField(auto_now_add=True)
    diperbarui_pada = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Permohonan Sertifikasi'
        verbose_name_plural = 'Permohonan Sertifikasi'
        ordering = ['-dibuat_pada']

    def __str__(self):
        return f"[{self.get_status_display()}] {self.perusahaan.nama} - {self.sni.nomor_sni}"


def dokumen_upload_path(instance, filename):
    """
    Tentukan path upload dinamis berdasarkan ID permohonan.
    File akan tersimpan di: media/dokumen/permohonan_<id>/<filename>
    """
    return f"dokumen/permohonan_{instance.permohonan.id}/{filename}"


class DokumenLampiran(models.Model):
    """Dokumen PDF yang dilampirkan pada sebuah permohonan."""

    class KategoriDokumen(models.TextChoices):
        NIB = 'NIB', _('NIB (Nomor Induk Berusaha)')
        MANUAL_MUTU = 'MANUAL_MUTU', _('Manual Mutu')
        PROSEDUR = 'PROSEDUR', _('Prosedur Kerja')
        HASIL_UJI = 'HASIL_UJI', _('Hasil Uji Laboratorium')
        LAINNYA = 'LAINNYA', _('Lainnya')

    permohonan = models.ForeignKey(
        PermohonanSertifikasi,
        on_delete=models.CASCADE,  # Hapus dokumen jika permohonan dihapus
        related_name='dokumen',
        verbose_name='Permohonan',
    )
    kategori = models.CharField(
        max_length=20,
        choices=KategoriDokumen.choices,
        verbose_name='Kategori Dokumen',
    )
    file = models.FileField(
        upload_to=dokumen_upload_path,
        verbose_name='File Dokumen (PDF)',
    )
    keterangan = models.CharField(max_length=255, blank=True, verbose_name='Keterangan')
    diunggah_pada = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Dokumen Lampiran'
        verbose_name_plural = 'Dokumen Lampiran'

    def __str__(self):
        return f"{self.get_kategori_display()} - {self.permohonan}"


# ==============================================================================
# 4. AUDIT & SERTIFIKAT
# ==============================================================================

class JadwalAudit(models.Model):
    """Jadwal audit lapangan untuk sebuah permohonan."""

    class HasilAudit(models.TextChoices):
        BELUM = 'BELUM', _('Belum Dilaksanakan')
        LULUS = 'LULUS', _('Lulus')
        TIDAK_LULUS = 'TIDAK_LULUS', _('Tidak Lulus')
        PERLU_TINDAK_LANJUT = 'PTL', _('Perlu Tindak Lanjut')

    permohonan = models.OneToOneField(
        PermohonanSertifikasi,
        on_delete=models.CASCADE,
        related_name='jadwal_audit',
        verbose_name='Permohonan',
    )
    auditor = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        # Batasi pilihan hanya user dengan role AUDITOR
        limit_choices_to={'role': User.Role.AUDITOR},
        related_name='jadwal_audit',
        verbose_name='Auditor Ditugaskan',
    )
    tanggal_audit = models.DateField(verbose_name='Tanggal Audit')
    hasil = models.CharField(
        max_length=20,
        choices=HasilAudit.choices,
        default=HasilAudit.BELUM,
        verbose_name='Hasil Audit',
    )
    catatan_hasil = models.TextField(blank=True, verbose_name='Catatan Hasil Audit')

    class Meta:
        verbose_name = 'Jadwal Audit'
        verbose_name_plural = 'Jadwal Audit'
        ordering = ['-tanggal_audit']

    def __str__(self):
        return f"Audit: {self.permohonan.perusahaan.nama} pada {self.tanggal_audit}"


class Sertifikat(models.Model):
    """Sertifikat SNI yang diterbitkan setelah permohonan selesai."""

    permohonan = models.OneToOneField(
        PermohonanSertifikasi,
        on_delete=models.PROTECT,
        related_name='sertifikat',
        verbose_name='Permohonan',
    )
    nomor_sertifikat = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='Nomor Sertifikat',
    )
    tanggal_terbit = models.DateField(verbose_name='Tanggal Terbit')
    tanggal_kadaluwarsa = models.DateField(verbose_name='Tanggal Kadaluwarsa')
    file_sertifikat = models.FileField(
        upload_to='sertifikat/',
        blank=True,
        verbose_name='File Sertifikat (PDF)',
    )

    class Meta:
        verbose_name = 'Sertifikat'
        verbose_name_plural = 'Sertifikat'
        ordering = ['-tanggal_terbit']

    def __str__(self):
        return f"Sertifikat {self.nomor_sertifikat} - {self.permohonan.perusahaan.nama}"

# Import model formulir
from apps.core.models_form import FormulirPermohonan, SertifikasiSebelumnya, VolumeProduksi

from apps.core.models_kaji_ulang import KajiUlangPermohonan, ChecklistDokumen

from apps.core.models_upload import DokumenPendukung

from apps.core.models_invoice import Invoice

from apps.core.models_pks import PerjanjianKerjaSama

from apps.core.models_audit import PenugasanAudit

from apps.core.models_checklist import ChecklistAuditISO, ItemChecklistISO

from apps.core.models_tindakan import HasilAuditUpload, TindakanPerbaikan, RiwayatTindakanPerbaikan

from apps.core.models_evaluasi import EvaluasiAudit

from apps.core.models_penandatangan import ProfilPenandatangan

from apps.core.models_berita_acara import BeritaAcaraPenerimaanContoh, ItemContohBA

from apps.core.models_konfigurasi import KonfigurasiSFTP

from apps.core.models_wa import KonfigurasiWAGateway

from apps.core.models_menu import KonfigurasiMenuRole


# ==============================================================================
# 2. KOMPETENSI AUDITOR
# ==============================================================================

class KompetensiAuditor(models.Model):
    STANDAR_CHOICES = [
        ('PRODUK_SNI', 'Sertifikasi Produk SNI'),
        ('ISO9001',    'ISO 9001'),
        ('HACCP',      'HACCP'),
        ('SEMUA',      'Semua Jenis'),
    ]
    nama = models.CharField(max_length=200, verbose_name='Nama Kompetensi')
    kode_standar = models.CharField(
        max_length=20,
        choices=STANDAR_CHOICES,
        default='SEMUA',
        verbose_name='Berlaku untuk Standar',
        help_text='Jenis standar/sertifikasi yang membutuhkan kompetensi ini.',
    )
    keterangan = models.TextField(blank=True, verbose_name='Keterangan')

    class Meta:
        verbose_name = 'Kompetensi Auditor'
        verbose_name_plural = 'Kompetensi Auditor'
        ordering = ['kode_standar', 'nama']

    def __str__(self):
        return self.nama + ' (' + self.get_kode_standar_display() + ')'
