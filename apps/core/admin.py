from django.contrib import admin
from django.db import models
from django import forms
from django.utils.safestring import mark_safe
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin as UnfoldModelAdmin

from .models import (
    User, SektorSNI, DaftarSNI,
    Perusahaan, PermohonanSertifikasi, DokumenLampiran,
    JadwalAudit, Sertifikat,
)


# ==============================================================================
# HELPER FUNGSI & MIXIN ROLE
# ==============================================================================

def is_pic_operasional(user):
    return user.is_authenticated and user.has_role("PIC_OPERASIONAL")


class PICBlockMixin:
    """Blokir akses PIC Operasional ke model ini (hanya boleh akses FormulirPermohonan)."""

    def _pic_block(self, request):
        return is_pic_operasional(request.user)

    def has_module_permission(self, request):
        if self._pic_block(request):
            return False
        return super().has_module_permission(request)

    def has_view_permission(self, request, obj=None):
        if self._pic_block(request):
            return False
        return super().has_view_permission(request, obj)

    def has_add_permission(self, request):
        if self._pic_block(request):
            return False
        return super().has_add_permission(request)

    def has_change_permission(self, request, obj=None):
        if self._pic_block(request):
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if self._pic_block(request):
            return False
        return super().has_delete_permission(request, obj)


# ==============================================================================
# 1. CUSTOM USER ADMIN
# ==============================================================================



# ==============================================================================
# WIDGET CHECKLIST KOMPETENSI (grouped by keterangan/kategori)
# ==============================================================================
class GroupedKompetensiWidget(forms.CheckboxSelectMultiple):
    """Render checkbox kompetensi dikelompokkan per kategori dengan CSS grid."""

    def render(self, name, value, attrs=None, renderer=None):
        from .models import KompetensiAuditor
        value = [str(v) for v in (value or [])]
        qs = KompetensiAuditor.objects.all().order_by('keterangan', 'nama')
        groups = {}
        for k in qs:
            cat = k.keterangan or 'Lainnya'
            groups.setdefault(cat, []).append(k)

        html = ['<div class="field-kompetensi" style="max-width:900px;">']
        cb_id_base = attrs.get('id', f'id_{name}') if attrs else f'id_{name}'
        idx = 0
        for cat, items in groups.items():
            html.append(
                f'<div class="kompetensi-group-title">{cat}</div>'
                f'<div class="kompetensi-group-items">'
            )
            for k in items:
                checked = 'checked' if str(k.pk) in value else ''
                cb_id = f'{cb_id_base}_{idx}'
                html.append(
                    f'<label for="{cb_id}">'
                    f'<input type="checkbox" name="{name}" value="{k.pk}" id="{cb_id}" {checked}>'
                    f'{k.nama}'
                    f'</label>'
                )
                idx += 1
            html.append('</div>')
        html.append('</div>')
        return mark_safe(''.join(html))

    def value_from_datadict(self, data, files, name):
        return data.getlist(name)


class PeranTambahanWidget(forms.CheckboxSelectMultiple):
    """Render peran tambahan sebagai checklist."""
    ROLE_LABELS = [
        ('ADMIN',          'Admin'),
        ('VERIFIKATOR',    'Verifikator'),
        ('PIC_OPERASIONAL','PIC Operasional'),
        ('AUDITOR',        'Auditor'),
        ('PPC',            'Petugas Pengambil Contoh'),
        ('EVALUATOR',      'Evaluator'),
        ('MO',             'Manajer Operasional'),
    ]

    def render(self, name, value, attrs=None, renderer=None):
        value = [str(v) for v in (value or [])]
        cb_id_base = (attrs or {}).get('id', f'id_{name}')
        html = ['<div style="display:flex;flex-wrap:wrap;gap:8px 24px;padding:4px 0;">']
        for i, (kode, label) in enumerate(self.ROLE_LABELS):
            checked = 'checked' if kode in value else ''
            html.append(
                f'<label for="{cb_id_base}_{i}" style="display:flex;align-items:center;gap:6px;'
                f'font-size:13px;cursor:pointer;padding:4px 8px;border-radius:6px;'
                f'background:#f8fafc;border:1px solid #e2e8f0;">'
                f'<input type="checkbox" name="{name}" value="{kode}" id="{cb_id_base}_{i}" {checked} '
                f'style="accent-color:#3b82f6;width:15px;height:15px;">'
                f'{label}</label>'
            )
        html.append('</div>')
        return mark_safe(''.join(html))

    def value_from_datadict(self, data, files, name):
        return data.getlist(name)


class UserKompetensiForm(forms.ModelForm):
    peran_tambahan = forms.MultipleChoiceField(
        choices=[
            ('ADMIN',          'Admin'),
            ('VERIFIKATOR',    'Verifikator'),
            ('PIC_OPERASIONAL','PIC Operasional'),
            ('AUDITOR',        'Auditor'),
            ('PPC',            'Petugas Pengambil Contoh'),
            ('EVALUATOR',      'Evaluator'),
            ('MO',             'Manajer Operasional'),
        ],
        widget=PeranTambahanWidget,
        required=False,
        label='Peran Tambahan',
        help_text='Peran/akses tambahan selain peran utama di atas.',
    )
    kompetensi = forms.ModelMultipleChoiceField(
        queryset=None,
        widget=GroupedKompetensiWidget,
        required=False,
        label='Kompetensi Auditor',
        help_text='Centang produk/ruang lingkup yang dikuasai auditor ini.',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .models import KompetensiAuditor
        self.fields['kompetensi'].queryset = KompetensiAuditor.objects.all().order_by('keterangan', 'nama')

    class Media:
        css = {'all': ('admin/css/kompetensi_checklist.css',)}

    class Meta:
        from .models import User as _User
        model = _User
        fields = '__all__'

# ==============================================================================
# KOMPETENSI AUDITOR
# ==============================================================================
from .models import KompetensiAuditor

@admin.register(KompetensiAuditor)
class KompetensiAuditorAdmin(PICBlockMixin, UnfoldModelAdmin):
    list_display = ('nama', 'kode_standar_badge', 'keterangan')
    list_filter = []
    search_fields = []
    ordering = ['kode_standar', 'nama']

    def kode_standar_badge(self, obj):
        WARNA = {
            'PRODUK_SNI': ('#dbeafe', '#1d4ed8'),
            'ISO9001':    ('#d1fae5', '#065f46'),
            'HACCP':      ('#fef9c3', '#854d0e'),
            'SEMUA':      ('#f1f5f9', '#475569'),
        }
        bg, fg = WARNA.get(obj.kode_standar, ('#f1f5f9', '#475569'))
        return format_html(
            '<span style="background:{};color:{};padding:2px 10px;border-radius:20px;font-size:11px;font-weight:700;">{}</span>',
            bg, fg, obj.get_kode_standar_display()
        )
    kode_standar_badge.short_description = 'Standar'

@admin.register(User)
class UserAdmin(PICBlockMixin, UnfoldModelAdmin, BaseUserAdmin):
    list_display = ('username', 'get_full_name', 'email', 'no_hp', 'role', 'is_active', 'tanggal_daftar')
    list_filter = []
    search_fields = []
    ordering = ('role', 'username')
    form = UserKompetensiForm

    def tanggal_daftar(self, obj):
        from django.utils.html import format_html
        if not obj.date_joined:
            return '—'
        tgl = obj.date_joined.strftime('%d %b %Y')
        jam = obj.date_joined.strftime('%H:%M')
        return format_html(
            '<span style="font-size:12px;color:#475569;">{}</span>'
            '<span style="font-size:11px;color:#94a3b8;margin-left:5px;">{}</span>',
            tgl, jam
        )
    tanggal_daftar.short_description = 'Tgl Daftar'
    tanggal_daftar.admin_order_field = 'date_joined'

    fieldsets = (
        ('Akun', {
            'fields': ('username', 'password'),
        }),
        ('Data Diri', {
            'fields': ('first_name', 'last_name', 'email'),
        }),
        ('Kontak & Peran', {
            'fields': ('no_hp', 'role', 'peran_tambahan', 'is_active'),
        }),
        ('Kompetensi Auditor', {
            'fields': ('kompetensi',),
            'description': 'Isi hanya untuk akun dengan peran Auditor. Kompetensi menentukan penugasan audit yang dapat diterima.',
            'classes': ('collapse',),
        }),
    )
    add_fieldsets = (
        ('Akun Baru', {
            'fields': ('username', 'password1', 'password2'),
        }),
        ('Kontak & Peran', {
            'fields': ('first_name', 'last_name', 'email', 'no_hp', 'role'),
        }),
    )

    def has_module_perms(self, request, app_label):
        # Sembunyikan menu Pengguna dari PIC Operasional
        if is_pic_operasional(request.user):
            return False
        return super().has_module_perms(request, app_label)

    def has_view_permission(self, request, obj=None):
        if is_pic_operasional(request.user):
            return False
        return super().has_view_permission(request, obj)

    def has_add_permission(self, request):
        if is_pic_operasional(request.user):
            return False
        return super().has_add_permission(request)

    def has_change_permission(self, request, obj=None):
        if is_pic_operasional(request.user):
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if is_pic_operasional(request.user):
            return False
        return super().has_delete_permission(request, obj)


# ==============================================================================
# 2. MASTER DATA ADMIN
# ==============================================================================

@admin.register(SektorSNI)
class SektorSNIAdmin(UnfoldModelAdmin):
    list_display = ('nama', 'deskripsi', 'jumlah_sni')

    def jumlah_sni(self, obj):
        """Tampilkan jumlah SNI yang terdaftar di sektor ini."""
        return obj.daftar_sni.count()
    jumlah_sni.short_description = 'Jumlah SNI'


@admin.register(DaftarSNI)
class DaftarSNIAdmin(UnfoldModelAdmin):
    list_display = ('nomor_sni', 'judul', 'sektor', 'is_aktif')
    list_filter = []
    search_fields = []
    list_editable = ('is_aktif',)  # Edit status aktif langsung dari list view


# ==============================================================================
# 3. PERMOHONAN ADMIN
# ==============================================================================

class DokumenLampiranInline(admin.TabularInline):
    """
    Tampilkan dokumen lampiran langsung di dalam halaman permohonan.
    Tambahkan kolom 'link_unduh' agar admin bisa langsung unduh PDF.
    """
    model = DokumenLampiran
    extra = 1
    readonly_fields = ('link_unduh', 'diunggah_pada')
    fields = ('kategori', 'file', 'keterangan', 'link_unduh', 'diunggah_pada')

    def link_unduh(self, obj):
        """Render link unduh/lihat PDF jika file sudah ada."""
        if obj.pk and obj.file:
            return format_html(
                '<a href="{}" target="_blank">📄 Lihat / Unduh</a>',
                obj.file.url,
            )
        return "-"
    link_unduh.short_description = 'Aksi File'


class JadwalAuditInline(admin.StackedInline):
    """Tampilkan jadwal audit di dalam halaman permohonan."""
    model = JadwalAudit
    extra = 0
    can_delete = False


class SertifikatInline(admin.StackedInline):
    """Tampilkan sertifikat di dalam halaman permohonan."""
    model = Sertifikat
    extra = 0
    can_delete = False


@admin.register(Perusahaan)
class PerusahaanAdmin(UnfoldModelAdmin):
    list_display = ('nama', 'nib', 'nama_kontak', 'email_kontak', 'jumlah_permohonan')

    def jumlah_permohonan(self, obj):
        count = obj.permohonan.count()
        # Buat link ke daftar permohonan yang difilter berdasarkan perusahaan ini
        url = (
            reverse('admin:core_permohonanSertifikasi_changelist'.lower())
            + f'?perusahaan__id__exact={obj.pk}'
        )
        return format_html('<a href="{}">{} permohonan</a>', url, count)
    jumlah_permohonan.short_description = 'Permohonan'


# Mapping status ke warna badge untuk tampilan yang lebih informatif
STATUS_COLOR_MAP = {
    'DRAFT': '#6c757d',
    'DIAJUKAN': '#0d6efd',
    'VERIFIKASI': '#fd7e14',
    'AUDIT': '#6f42c1',
    'SELESAI': '#198754',
    'DITOLAK': '#dc3545',
}


@admin.register(PermohonanSertifikasi)
class PermohonanSertifikasiAdmin(UnfoldModelAdmin):
    list_display = (
        'id', 'perusahaan', 'sni', 'status_badge',
        'tanggal_pengajuan', 'dibuat_pada',
    )
    list_filter = []
    search_fields = []
    readonly_fields = ('dibuat_pada', 'diperbarui_pada')
    date_hierarchy = 'dibuat_pada'

    # Tampilkan dokumen, jadwal audit, dan sertifikat dalam satu halaman
    inlines = [DokumenLampiranInline, JadwalAuditInline, SertifikatInline]

    fieldsets = (
        ('Informasi Permohonan', {
            'fields': ('perusahaan', 'sni', 'status', 'tanggal_pengajuan'),
        }),
        ('Catatan Internal', {
            'fields': ('catatan_internal',),
            'classes': ('collapse',),  # Sembunyikan secara default
        }),
        ('Metadata', {
            'fields': ('dibuat_pada', 'diperbarui_pada'),
            'classes': ('collapse',),
        }),
    )

    def status_badge(self, obj):
        """Render status sebagai badge berwarna agar mudah dibaca."""
        color = STATUS_COLOR_MAP.get(obj.status, '#6c757d')
        return format_html(
            '<span style="'
            'background-color: {}; color: white; padding: 3px 10px; '
            'border-radius: 12px; font-size: 11px; font-weight: bold;">'
            '{}</span>',
            color,
            obj.get_status_display(),
        )
    status_badge.short_description = 'Status'
    status_badge.admin_order_field = 'status'  # Tetap bisa di-sort


# ==============================================================================
# 4. DOKUMEN LAMPIRAN (standalone, untuk akses langsung)
# ==============================================================================

@admin.register(DokumenLampiran)
class DokumenLampiranAdmin(UnfoldModelAdmin):
    list_display = ('permohonan', 'kategori', 'keterangan', 'link_unduh_file', 'diunggah_pada')
    list_filter = []
    search_fields = []
    readonly_fields = ('diunggah_pada', 'preview_file')

    def link_unduh_file(self, obj):
        """Render link unduh PDF langsung dari list view."""
        if obj.file:
            return format_html(
                '<a href="{}" target="_blank">📄 Unduh</a>',
                obj.file.url,
            )
        return "-"
    link_unduh_file.short_description = 'File'

    def preview_file(self, obj):
        """Tampilkan link preview di halaman detail."""
        if obj.file:
            return format_html(
                '<a href="{url}" target="_blank">'
                '<strong>📄 Buka File: {name}</strong>'
                '</a>',
                url=obj.file.url,
                name=obj.file.name.split('/')[-1],
            )
        return "Belum ada file."
    preview_file.short_description = 'Preview Dokumen'


# ==============================================================================
# 5. AUDIT & SERTIFIKAT ADMIN
# ==============================================================================

@admin.register(JadwalAudit)
class JadwalAuditAdmin(UnfoldModelAdmin):
    list_display = ('permohonan', 'auditor', 'tanggal_audit', 'hasil')
    list_filter = []
    search_fields = []
    date_hierarchy = 'tanggal_audit'


@admin.register(Sertifikat)
class SertifikatAdmin(UnfoldModelAdmin):
    list_display = (
        'nomor_sertifikat', 'perusahaan_nama', 'sni_nomor',
        'tanggal_terbit', 'tanggal_kadaluwarsa', 'link_file_sertifikat',
    )
    list_filter = []
    search_fields = []
    date_hierarchy = 'tanggal_terbit'

    def perusahaan_nama(self, obj):
        return obj.permohonan.perusahaan.nama
    perusahaan_nama.short_description = 'Perusahaan'
    perusahaan_nama.admin_order_field = 'permohonan__perusahaan__nama'

    def sni_nomor(self, obj):
        return obj.permohonan.sni.nomor_sni
    sni_nomor.short_description = 'Nomor SNI'

    def link_file_sertifikat(self, obj):
        if obj.file_sertifikat:
            return format_html(
                '<a href="{}" target="_blank">📜 Lihat Sertifikat</a>',
                obj.file_sertifikat.url,
            )
        return "-"
    link_file_sertifikat.short_description = 'File Sertifikat'


# ==============================================================================
# 6. FORMULIR PERMOHONAN ADMIN
# ==============================================================================

from .models_form import FormulirPermohonan, SertifikasiSebelumnya, VolumeProduksi
from unfold.admin import TabularInline as UnfoldTabularInline
from unfold.admin import StackedInline as UnfoldStackedInline
from .models_invoice import Invoice
from .models_pks import PerjanjianKerjaSama
from .models_audit import PenugasanAudit


class InvoiceInline(UnfoldStackedInline):
    model = Invoice
    extra = 0
    max_num = 1
    verbose_name = 'Invoice'
    verbose_name_plural = '🧾 Invoice & Pembayaran'
    fields = ('file_invoice', 'catatan_invoice', 'status_bayar', 'bukti_bayar_card', 'bukti_diunggah_pada')
    readonly_fields = ('bukti_bayar_card', 'bukti_diunggah_pada')

    def bukti_bayar_card(self, obj):
        if not obj.pk:
            return '—'
        if obj.file_bukti_bayar:
            status_html = (
                '<span style="display:inline-flex;align-items:center;gap:6px;'
                'background:#d1fae5;color:#065f46;padding:4px 12px;border-radius:20px;'
                'font-size:12px;font-weight:600;">✅ Sudah Diupload</span>'
            )
            return format_html(
                '<div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap;">'
                '{}'
                '<a href="{}" target="_blank" style="display:inline-flex;align-items:center;gap:5px;'
                'background:#eff6ff;color:#1d4ed8;padding:6px 14px;border-radius:8px;'
                'font-size:13px;font-weight:500;text-decoration:none;border:1px solid #bfdbfe;">'
                '📎 Lihat File Bukti Bayar</a>'
                '</div>',
                format_html(status_html),
                obj.file_bukti_bayar.url,
            )
        return format_html(
            '<span style="display:inline-flex;align-items:center;gap:6px;'
            'background:#fef9c3;color:#854d0e;padding:4px 12px;border-radius:20px;'
            'font-size:12px;font-weight:600;">⏳ Belum ada bukti bayar</span>'
        )
    bukti_bayar_card.short_description = 'Bukti Pembayaran dari Pemohon'


class PKSInline(UnfoldStackedInline):
    model = PerjanjianKerjaSama
    extra = 0
    max_num = 1
    verbose_name = 'Perjanjian Kerja Sama'
    verbose_name_plural = '📄 Perjanjian Kerja Sama (PKS)'
    fields = ('file_pks', 'catatan', 'status', 'pks_ttd_card', 'ttd_diunggah_pada')
    readonly_fields = ('pks_ttd_card', 'ttd_diunggah_pada')

    def pks_ttd_card(self, obj):
        if not obj.pk:
            return '—'
        if obj.file_pks_ttd:
            return format_html(
                '<div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap;">'
                '<span style="background:#d1fae5;color:#065f46;padding:4px 12px;border-radius:20px;font-size:12px;font-weight:600;">✅ Sudah Ditandatangani</span>'
                '<a href="{}" target="_blank" style="background:#eff6ff;color:#1d4ed8;padding:6px 14px;border-radius:8px;font-size:13px;font-weight:500;text-decoration:none;border:1px solid #bfdbfe;">📎 Lihat Dokumen TTD</a>'
                '</div>',
                obj.file_pks_ttd.url,
            )
        return format_html(
            '<span style="background:#fef9c3;color:#854d0e;padding:4px 12px;border-radius:20px;font-size:12px;font-weight:600;">⏳ Belum ada dokumen TTD dari pemohon</span>'
        )
    pks_ttd_card.short_description = 'Dokumen TTD dari Pemohon'


class AuditInline(UnfoldStackedInline):
    model = PenugasanAudit
    extra = 0
    max_num = 1
    verbose_name = 'Penugasan Audit'
    verbose_name_plural = '🔍 Penugasan Audit & Pengambilan Contoh'
    fields = (
        'status', 'tanggal_audit', 'tanggal_sampel',
        'lead_auditor', 'auditor', 'petugas_sampel',
        'lokasi_audit', 'catatan',
    )


class SertifikasiSebelumnyaInline(UnfoldTabularInline):
    model = SertifikasiSebelumnya
    extra = 0


class VolumeProduksiInline(UnfoldTabularInline):
    model = VolumeProduksi
    extra = 0


FORMULIR_STATUS_COLOR = {
    'DRAFT': '#94a3b8',
    'DIAJUKAN': '#1d4ed8',
    'DIVERIFIKASI': '#d97706',
    'PENJADWALAN_AUDIT': '#0284c7',
    'AUDIT': '#7c3aed',
    'TINDAKAN_PERBAIKAN': '#ea580c',
    'EVALUASI': '#4f46e5',
    'DISETUJUI': '#059669',
    'TERBIT': '#0e7490',
    'DITOLAK': '#dc2626',
}


class StatusColorSelect(forms.Select):
    """Dropdown <select> dengan warna teks berbeda per pilihan status."""

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex, attrs)
        color = FORMULIR_STATUS_COLOR.get(value)
        if color:
            option['attrs']['style'] = f'color:{color};font-weight:600;'
        return option


@admin.register(FormulirPermohonan)
class FormulirPermohonanAdmin(UnfoldModelAdmin):
    list_display = ('info_permohonan', 'status_badge', 'pic_display', 'aksi_formulir')
    list_filter = []
    search_fields = []

    def has_module_perms(self, request, app_label):
        if is_pic_operasional(request.user):
            return True
        if is_ppc(request.user):
            return False
        return super().has_module_perms(request, app_label)

    def has_view_permission(self, request, obj=None):
        if is_pic_operasional(request.user):
            return True
        if is_ppc(request.user):
            return False
        return super().has_view_permission(request, obj)

    def has_change_permission(self, request, obj=None):
        if is_pic_operasional(request.user):
            # PIC hanya boleh edit permohonan yang diklaim sendiri
            if obj is not None:
                return obj.pic_operasional_id == request.user.pk
            return True
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if is_pic_operasional(request.user):
            return False
        return super().has_delete_permission(request, obj)

    readonly_fields = ('dibuat_pada', 'diperbarui_pada', 'pemohon')
    inlines = [InvoiceInline, PKSInline, AuditInline]
    actions = ['tandai_diverifikasi', 'tandai_disetujui', 'tandai_audit', 'tandai_terbit', 'tandai_ditolak']
    change_form_template = 'admin/core/formulirpermohonan/change_form.html'
    change_list_template = 'admin/core/formulirpermohonan/change_list.html'

    def has_add_permission(self, request):
        return False

    STATUS_COLOR = FORMULIR_STATUS_COLOR

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        if db_field.name == 'status':
            kwargs['widget'] = StatusColorSelect(choices=db_field.choices)
        return super().formfield_for_choice_field(db_field, request, **kwargs)

    def info_permohonan(self, obj):
        JENIS_COLOR = {
            'SERTIFIKASI_AWAL': '#1d4ed8',
            'SURVEILEN': '#0891b2',
            'RESERTIFIKASI': '#7c3aed',
        }
        color = JENIS_COLOR.get(obj.jenis_permohonan, '#64748b')
        jenis_label = obj.get_jenis_permohonan_display()
        return format_html(
            '<div style="font-weight:600;color:#1e293b;">{}</div>'
            '<div style="font-size:11px;color:#64748b;margin-top:2px;">{} &middot; {} &middot; {}</div>'
            '<span style="background:{};color:#fff;padding:1px 8px;border-radius:10px;font-size:10px;font-weight:600;">{}</span>',
            obj.nama_perusahaan,
            obj.nama_pemohon,
            obj.get_jenis_industri_display(),
            obj.dibuat_pada.strftime('%d %b %Y'),
            color, jenis_label,
        )
    info_permohonan.short_description = 'Permohonan'
    info_permohonan.admin_order_field = 'nama_perusahaan'

    def status_badge(self, obj):
        color = self.STATUS_COLOR.get(obj.status, '#94a3b8')
        return format_html(
            '<span style="background:{};color:#fff;padding:3px 12px;border-radius:20px;font-size:11px;font-weight:600;white-space:nowrap;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Status'
    status_badge.admin_order_field = 'status'

    def changelist_view(self, request, extra_context=None):
        self._current_request = request
        return super().changelist_view(request, extra_context)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        # PIC hanya melihat permohonan yang belum selesai
        if is_pic_operasional(request.user):
            qs = qs.exclude(status__in=['TERBIT', 'DITOLAK'])
        return qs

    def pic_display(self, obj):
        from django.utils.html import mark_safe
        request = getattr(self, '_current_request', None)
        user = request.user if request else None

        if obj.pic_operasional_id is None:
            # Belum diklaim
            return format_html(
                '<span style="color:#94a3b8;font-size:11px;" data-pk="{}" data-status="bebas">'
                '<span class="mdi mdi-account-question-outline" style="vertical-align:middle;"></span> Belum diambil'
                '</span>',
                obj.pk,
            )
        nama = obj.pic_operasional.get_full_name() or obj.pic_operasional.username
        is_mine = user and obj.pic_operasional_id == user.pk
        color = '#059669' if is_mine else '#dc2626'
        label = 'Saya' if is_mine else nama
        return mark_safe(
            f'<span style="color:{color};font-size:11px;font-weight:600;" '
            f'data-pk="{obj.pk}" data-status="{"milik" if is_mine else "orang_lain"}">'
            f'<span class="mdi mdi-account-check" style="vertical-align:middle;"></span> {label}'
            f'</span>'
        )
    pic_display.short_description = 'PIC'
    pic_display.admin_order_field = 'pic_operasional'

    def aksi_formulir(self, obj):
        from .models_jeda_spm import JedaSPM
        from django.utils.html import mark_safe
        request = getattr(self, '_current_request', None)
        user = request.user if request else None
        is_admin_full = user and (user.is_superuser or getattr(user, 'role', None) == 'ADMIN')
        is_pic = user and getattr(user, 'role', None) == 'PIC_OPERASIONAL'

        # Tombol Ambil / Lepas
        klaim_btn = ''
        if obj.pic_operasional_id is None and (is_pic or is_admin_full):
            klaim_btn = format_html(
                '<button onclick="picKlaim({}, this)" '
                'style="background:#1d4ed8;color:#fff;padding:4px 10px;border-radius:6px;'
                'font-size:11px;border:none;cursor:pointer;white-space:nowrap;font-weight:600;">'
                '<span class="mdi mdi-hand-back-right" style="vertical-align:middle;"></span> Ambil'
                '</button>',
                obj.pk,
            )
        elif obj.pic_operasional_id is not None:
            is_owner = user and obj.pic_operasional_id == user.pk
            if is_owner or is_admin_full:
                klaim_btn = format_html(
                    '<button onclick="picLepas({}, this)" '
                    'style="background:#f1f5f9;color:#dc2626;padding:4px 10px;border-radius:6px;'
                    'font-size:11px;border:1px solid #fecaca;cursor:pointer;white-space:nowrap;">'
                    '<span class="mdi mdi-account-remove" style="vertical-align:middle;"></span> Lepas'
                    '</button>',
                    obj.pk,
                )

        btns = [
            format_html('<a href="/formulir/{}/step/0/" style="background:#f1f5f9;color:#475569;padding:4px 10px;border-radius:6px;font-size:11px;text-decoration:none;border:1px solid #e2e8f0;white-space:nowrap;">Isi</a>', obj.pk),
            format_html('<a href="/formulir/{}/cetak/" target="_blank" style="background:#f1f5f9;color:#475569;padding:4px 10px;border-radius:6px;font-size:11px;text-decoration:none;border:1px solid #e2e8f0;white-space:nowrap;">Cetak</a>', obj.pk),
        ]
        if obj.status in ('DISETUJUI', 'PENJADWALAN_AUDIT', 'AUDIT', 'TINDAKAN_PERBAIKAN', 'EVALUASI', 'TERBIT'):
            btns.append(format_html(
                '<a href="/admin/core/formulirpermohonan/{}/upload/" style="background:#059669;color:#fff;padding:4px 10px;border-radius:6px;font-size:11px;text-decoration:none;white-space:nowrap;">Upload Dok.</a>',
                obj.pk,
            ))


        # Info jeda dirender terpisah di bawah baris button utama
        jeda_info_html = ''
        if obj.status not in ('TERBIT', 'DITOLAK'):
            jeda = JedaSPM.objects.filter(formulir=obj, selesai_jeda__isnull=True).first()
            if jeda:
                alasan_escaped = jeda.alasan.replace('"', '&quot;').replace("'", '&#39;')
                tgl = jeda.mulai_jeda.strftime('%d %b %Y')
                jeda_info_html = format_html(
                    '<div style="margin-top:4px;display:flex;align-items:center;gap:6px;flex-wrap:wrap;">'
                    '<span style="background:#fef9c3;color:#854d0e;padding:2px 8px;border-radius:6px;font-size:10px;font-weight:600;white-space:nowrap;" title="{}">'
                    '⏸ Dijeda sejak {} — {}</span>'
                    '<button onclick="bukaModalResume({}, \'{}\', \'{}\'); return false;" '
                    'style="background:#059669;color:#fff;padding:3px 10px;border-radius:6px;font-size:11px;font-weight:600;border:none;cursor:pointer;white-space:nowrap;">▶ Resume SPM</button>'
                    '</div>',
                    alasan_escaped, tgl, jeda.alasan[:30] + ('...' if len(jeda.alasan) > 30 else ''),
                    obj.pk, obj.nama_perusahaan.replace("'", "\\'"), alasan_escaped,
                )
            else:
                btns.append(format_html(
                    '<a href="/admin/core/formulirpermohonan/{}/jeda-spm/" '
                    'style="background:#f59e0b;color:#fff;padding:4px 10px;border-radius:6px;font-size:11px;text-decoration:none;white-space:nowrap;">⏸ Jeda SPM</a>',
                    obj.pk,
                ))

        # Tambah tombol klaim di awal jika ada
        if klaim_btn:
            btns.insert(0, klaim_btn)

        row = '<div style="display:flex;gap:4px;flex-wrap:wrap;align-items:center;">' + ''.join(str(b) for b in btns) + '</div>'
        return mark_safe('<div style="display:flex;flex-direction:column;align-items:flex-start;">' + row + str(jeda_info_html) + '</div>')
    aksi_formulir.short_description = 'Aksi'

    def link_isi_formulir(self, obj):
        return format_html('<a href="/formulir/{}/step/0/" target="_blank">Buka Formulir Digital</a>', obj.pk)
    link_isi_formulir.short_description = 'Formulir Digital'

    def link_cetak_pdf(self, obj):
        return format_html('<a href="/formulir/{}/cetak/" target="_blank">🖨️ Cetak / Simpan PDF</a>', obj.pk)
    link_cetak_pdf.short_description = 'Cetak PDF'

    # === BULK ACTIONS ===
    @admin.action(description='🔍 Tandai: Dalam Verifikasi')
    def tandai_diverifikasi(self, request, queryset):
        updated = queryset.filter(status='DIAJUKAN').update(status='DIVERIFIKASI')
        self.message_user(request, f'{updated} permohonan diubah ke Dalam Verifikasi.')

    @admin.action(description='✅ Tandai: Disetujui')
    def tandai_disetujui(self, request, queryset):
        from .utils_wa import notif_permohonan_disetujui
        qs = queryset.filter(status='DIVERIFIKASI')
        items = list(qs)
        updated = qs.update(status='DISETUJUI')
        for f in items:
            f.refresh_from_db()
            notif_permohonan_disetujui(f)
        self.message_user(request, f'{updated} permohonan diubah ke Disetujui.')

    @admin.action(description='📋 Tandai: Dalam Audit')
    def tandai_audit(self, request, queryset):
        updated = queryset.filter(status='DISETUJUI').update(status='AUDIT')
        self.message_user(request, f'{updated} permohonan diubah ke Dalam Audit.')

    @admin.action(description='🏆 Tandai: Terbit Sertifikat')
    def tandai_terbit(self, request, queryset):
        from .utils_wa import notif_sertifikat_terbit
        qs = queryset.filter(status='AUDIT')
        items = list(qs)
        updated = qs.update(status='TERBIT')
        for f in items:
            f.refresh_from_db()
            notif_sertifikat_terbit(f)
        self.message_user(request, f'{updated} permohonan diubah ke Terbit Sertifikat.')

    @admin.action(description='❌ Tandai: Ditolak')
    def tandai_ditolak(self, request, queryset):
        from .utils_wa import notif_permohonan_ditolak
        qs = queryset.exclude(status__in=['DISETUJUI', 'TERBIT'])
        items = list(qs)
        updated = qs.update(status='DITOLAK')
        for f in items:
            f.refresh_from_db()
            notif_permohonan_ditolak(f)
        self.message_user(request, f'{updated} permohonan diubah ke Ditolak.')

    fieldsets = (
        ('Status & Verifikasi', {
            'fields': ('pemohon', 'jenis_permohonan', 'status', 'catatan_verifikator'),
            'description': 'Ubah status permohonan dan tambahkan catatan verifikasi di sini.',
        }),
        ('Ruang Lingkup SNI', {
            'fields': ('ruang_lingkup_sni',),
            'description': 'Pilih produk SNI yang dimohonkan. Diisi oleh admin/MO berdasarkan isi formulir pemohon.',
        }),
    )

    def get_urls(self):
        from django.urls import path as url_path
        urls = super().get_urls()
        custom = [
            url_path('<int:pk>/upload/', self.admin_site.admin_view(self.upload_dokumen_view), name='core_formulirpermohonan_upload'),
            url_path('<int:pk>/jeda-spm/', self.admin_site.admin_view(self.jeda_spm_view), name='core_formulirpermohonan_jeda'),
            url_path('<int:pk>/resume-spm/', self.admin_site.admin_view(self.resume_spm_view), name='core_formulirpermohonan_resume'),
        ]
        return custom + urls

    def upload_dokumen_view(self, request, pk):
        from django.shortcuts import get_object_or_404, redirect
        from django.contrib import messages
        from django.template.response import TemplateResponse
        from .models_upload import DokumenPendukung
        from .models_kaji_ulang import DAFTAR_DOKUMEN, DOKUMEN_FOTO

        formulir = get_object_or_404(FormulirPermohonan, pk=pk)
        # Item 1-3 diupload jadi satu lewat "Upload Berkas Ditandatangani", jadi tidak dobel di sini.
        daftar = [(n, nama, wajib) for n, nama, wajib in DAFTAR_DOKUMEN if n not in (1, 2, 3)]

        if request.method == 'POST':
            nomor = request.POST.get('nomor_dokumen')

            if request.POST.get('tandai_siinas') and nomor:
                DokumenPendukung.objects.update_or_create(
                    formulir=formulir, nomor_dokumen=nomor,
                    defaults={'sudah_di_siinas': True, 'file': None}
                )
                messages.success(request, f'Dokumen no. {nomor} ditandai sudah tersedia di SIINAS.')
                return redirect('admin:core_formulirpermohonan_upload', pk=pk)

            file = request.FILES.get('file')
            if file and nomor:
                is_foto = nomor.isdigit() and int(nomor) in DOKUMEN_FOTO
                if file.size > 3 * 1024 * 1024:
                    messages.error(request, 'File terlalu besar. Maksimal 3MB.')
                elif is_foto and not file.name.lower().endswith(('.jpg', '.jpeg', '.png')):
                    messages.error(request, 'Hanya file JPG/PNG yang diizinkan untuk foto produk.')
                elif not is_foto and not file.name.lower().endswith('.pdf'):
                    messages.error(request, 'Hanya file PDF yang diizinkan.')
                else:
                    DokumenPendukung.objects.update_or_create(
                        formulir=formulir, nomor_dokumen=nomor,
                        defaults={'file': file, 'sudah_di_siinas': False}
                    )
                    messages.success(request, f'Dokumen no. {nomor} berhasil diupload.')
            return redirect('admin:core_formulirpermohonan_upload', pk=pk)

        tersimpan = {d.nomor_dokumen: d for d in formulir.dokumen_pendukung.all()}
        dokumen_list = []
        for nomor, nama, wajib in daftar:
            dok = tersimpan.get(str(nomor))
            lengkap = dok is not None and (bool(dok.file) or dok.sudah_di_siinas)
            dokumen_list.append({
                'nomor': nomor,
                'nama': nama,
                'wajib': wajib,
                'uploaded': lengkap,
                'sudah_di_siinas': dok.sudah_di_siinas if dok else False,
                'file_url': dok.file.url if (dok and dok.file) else None,
            })

        context = {
            **self.admin_site.each_context(request),
            'title': f'Upload Dokumen — {formulir.nama_perusahaan}',
            'formulir': formulir,
            'dokumen_list': dokumen_list,
            'jumlah_upload': sum(1 for item in dokumen_list if item['uploaded']),
            'total_dokumen': len(daftar),
            'jumlah_wajib_upload': sum(1 for item in dokumen_list if item['wajib'] and item['uploaded']),
            'total_wajib': sum(1 for d in daftar if d[2]),
            'opts': FormulirPermohonan._meta,
        }
        return TemplateResponse(request, 'admin/core/formulirpermohonan/upload_dokumen.html', context)

    def jeda_spm_view(self, request, pk):
        from django.shortcuts import get_object_or_404, redirect
        from django.contrib import messages
        from django.utils import timezone
        from django.template.response import TemplateResponse
        from .models_jeda_spm import JedaSPM

        formulir = get_object_or_404(FormulirPermohonan, pk=pk)

        # Cek apakah sudah ada jeda aktif
        if JedaSPM.objects.filter(formulir=formulir, selesai_jeda__isnull=True).exists():
            messages.warning(request, 'SPM sudah dalam kondisi dijeda.')
            return redirect('admin:core_formulirpermohonan_change', pk)

        if request.method == 'POST':
            alasan = request.POST.get('alasan', '').strip()
            if not alasan:
                messages.error(request, 'Alasan jeda wajib diisi.')
            else:
                JedaSPM.objects.create(
                    formulir=formulir,
                    mulai_jeda=timezone.now().date(),
                    alasan=alasan,
                    dijeda_oleh=request.user,
                )
                from .utils_spm import invalidate_libur_cache
                invalidate_libur_cache()
                messages.success(request, f'SPM untuk {formulir.nama_perusahaan} berhasil dijeda.')
            return redirect('admin:core_formulirpermohonan_change', pk)

        ctx = self.admin_site.each_context(request)
        return TemplateResponse(request, 'admin/core/formulirpermohonan/jeda_spm.html', {
            **ctx,
            'formulir': formulir,
            'title': f'Jeda SPM — {formulir.nama_perusahaan}',
            'opts': FormulirPermohonan._meta,
        })

    def resume_spm_view(self, request, pk):
        from django.shortcuts import get_object_or_404, redirect
        from django.contrib import messages
        from django.utils import timezone
        from .models_jeda_spm import JedaSPM

        formulir = get_object_or_404(FormulirPermohonan, pk=pk)
        jeda = JedaSPM.objects.filter(formulir=formulir, selesai_jeda__isnull=True).first()

        if not jeda:
            messages.warning(request, 'Tidak ada jeda SPM yang aktif.')
            return redirect('admin:core_formulirpermohonan_change', pk)

        jeda.selesai_jeda = timezone.now().date()
        jeda.resume_otomatis = False
        jeda.save()
        from .utils_spm import invalidate_libur_cache
        invalidate_libur_cache()
        messages.success(request, f'SPM untuk {formulir.nama_perusahaan} dilanjutkan kembali.')
        return redirect('admin:core_formulirpermohonan_change', pk)


# ==============================================================================
# 7. KAJI ULANG PERMOHONAN
# ==============================================================================

from .models_kaji_ulang import KajiUlangPermohonan, ChecklistDokumen, DAFTAR_DOKUMEN, get_daftar_dokumen
from django.urls import path as url_path
from django.http import HttpResponseRedirect


class ChecklistDokumenInline(UnfoldTabularInline):
    model = ChecklistDokumen
    extra = 0
    fields = ('nomor', 'nama_dokumen', 'link_file_user', 'kelengkapan', 'kesesuaian', 'keterangan')
    readonly_fields = ('nomor', 'nama_dokumen', 'link_file_user')
    can_delete = False
    verbose_name_plural = '📋 Checklist Dokumen'

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.order_by('nomor')

    def link_file_user(self, obj):
        if obj.file_user:
            return format_html(
                '<a href="{}" target="_blank" style="color:#1d4ed8;font-size:11px;font-weight:600;white-space:nowrap;">📄 Lihat</a>',
                obj.file_user.url
            )
        return format_html('<span style="color:#94a3b8;font-size:11px;">—</span>')
    link_file_user.short_description = 'File'


@admin.register(KajiUlangPermohonan)
class KajiUlangPermohonanAdmin(UnfoldModelAdmin):
    list_display = ('nama_perusahaan', 'jenis_sertifikasi', 'status_kelengkapan_badge', 'tanggal_verifikasi', 'aksi_cetak')
    list_filter = []
    search_fields = []
    change_form_template = 'admin/core/kajiulangpermohonan/change_form.html'

    def get_inlines(self, request, obj=None):
        return []

    readonly_fields = ('status_kelengkapan', 'dibuat_pada', 'diperbarui_pada', 'info_sistem', 'aksi_cetak_detail', 'info_perusahaan_ringkas', 'info_lembaga_ringkas')

    def get_readonly_fields(self, request, obj=None):
        if obj is None:
            return ('status_kelengkapan', 'dibuat_pada', 'diperbarui_pada')
        # Saat edit: perusahaan & lembaga jadi ringkasan readonly
        return self.readonly_fields + ('nama_perusahaan', 'ruang_lingkup', 'tipe_jenis', 'nomor_surat', 'tanggal_surat', 'auditor', 'ppc', 'laboratorium')

    def checklist_table(self, obj):
        if not obj or not obj.pk:
            return '—'
        items = obj.checklist.all().order_by('nomor')
        if not items:
            return format_html('<span style="color:#94a3b8;font-size:13px;">Belum ada dokumen.</span>')
        rows = ''
        for item in items:
            file_link = format_html('<a href="{}" target="_blank" style="color:#1d4ed8;font-size:11px;font-weight:600;">📄 Lihat</a>', item.file_user.url) if item.file_user else '—'
            lengkap = '✅' if item.kelengkapan else '❌'
            sesuai = '✅' if item.kesesuaian else '❌'
            ket = item.keterangan or '—'
            rows += (
                f'<tr style="border-bottom:1px solid #f1f5f9;">'
                f'<td style="padding:7px 10px;color:#94a3b8;font-size:12px;">{item.nomor}</td>'
                f'<td style="padding:7px 10px;font-size:12px;color:#1e293b;">{item.nama_dokumen}</td>'
                f'<td style="padding:7px 10px;text-align:center;">{file_link}</td>'
                f'<td style="padding:7px 10px;text-align:center;font-size:13px;">{lengkap}</td>'
                f'<td style="padding:7px 10px;text-align:center;font-size:13px;">{sesuai}</td>'
                f'<td style="padding:7px 10px;font-size:11px;color:#64748b;">{ket}</td>'
                f'</tr>'
            )
        return format_html(
            '<div style="overflow-x:auto;">'
            '<table style="width:100%;border-collapse:collapse;">'
            '<thead><tr style="background:#f8fafc;border-bottom:2px solid #e2e8f0;">'
            '<th style="padding:8px 10px;text-align:left;font-size:10px;color:#64748b;text-transform:uppercase;width:36px;">No</th>'
            '<th style="padding:8px 10px;text-align:left;font-size:10px;color:#64748b;text-transform:uppercase;">Nama Dokumen</th>'
            '<th style="padding:8px 10px;text-align:center;font-size:10px;color:#64748b;text-transform:uppercase;width:60px;">File</th>'
            '<th style="padding:8px 10px;text-align:center;font-size:10px;color:#64748b;text-transform:uppercase;width:70px;">Lengkap</th>'
            '<th style="padding:8px 10px;text-align:center;font-size:10px;color:#64748b;text-transform:uppercase;width:70px;">Sesuai</th>'
            '<th style="padding:8px 10px;text-align:left;font-size:10px;color:#64748b;text-transform:uppercase;">Keterangan</th>'
            '</tr></thead>'
            '<tbody>{}</tbody>'
            '</table></div>',
            format_html(rows)
        )
    checklist_table.short_description = 'Checklist Dokumen'

    def change_view(self, request, object_id, form_url='', extra_context=None):
        obj = self.get_object(request, object_id)
        # Handle POST simpan checklist
        if request.method == 'POST' and request.POST.get('_checklist') == '1' and obj:
            for item in obj.checklist.all():
                item.kelengkapan = f'kelengkapan_{item.pk}' in request.POST
                item.kesesuaian = f'kesesuaian_{item.pk}' in request.POST
                item.keterangan = request.POST.get(f'keterangan_{item.pk}', '')
                item.save()
            # Hitung dan simpan status langsung tanpa lewat model.save() yang bisa di-override
            from .models_kaji_ulang import KajiUlangPermohonan as KUP
            KUP.objects.filter(pk=obj.pk).update(status_kelengkapan=obj.hitung_status())
            from django.contrib import messages
            messages.success(request, 'Checklist berhasil disimpan.')
            from django.http import HttpResponseRedirect
            return HttpResponseRedirect(request.path)

        if obj:
            # Sinkronkan ulang file/SIINAS dari dokumen pemohon setiap kali halaman dibuka,
            # supaya upload/tandai SIINAS yang terjadi setelah kaji ulang dibuat tetap muncul.
            self._sync_checklist_dokumen(obj)

        extra_context = extra_context or {}
        if obj:
            extra_context['checklist_items'] = obj.checklist.all().order_by('nomor')
        return super().change_view(request, object_id, form_url, extra_context)

    def get_fieldsets(self, request, obj=None):
        if obj is None:
            return (
                ('Pilih Permohonan', {
                    'fields': ('formulir', 'jenis_sertifikasi', 'tanggal_terbit'),
                    'description': 'Pilih formulir permohonan yang sudah disetujui. Data perusahaan akan terisi otomatis.',
                }),
                ('Tanda Tangan & Verifikasi', {
                    'fields': ('nama_verifikator', 'tanggal_verifikasi', 'jabatan_verifikator'),
                }),
            )
        return self.fieldsets

    def status_kelengkapan_badge(self, obj):
        if obj.status_kelengkapan == 'LENGKAP':
            color = '#059669'
            label = 'Lengkap'
        else:
            color = '#dc2626'
            label = 'Belum Lengkap'
        return format_html(
            '<span style="background:{};color:#fff;padding:3px 12px;border-radius:20px;font-size:11px;font-weight:600;">{}</span>',
            color, label
        )
    status_kelengkapan_badge.short_description = 'Status'

    def aksi_cetak(self, obj):
        if not obj or not obj.pk:
            return '-'
        url = f'/formulir/kaji-ulang/{obj.pk}/cetak/'
        return format_html('<a href="{}" target="_blank">🖨️ Cetak PDF</a>', url)
    aksi_cetak.short_description = 'Cetak'

    def aksi_cetak_detail(self, obj):
        if not obj or not obj.pk:
            return '-'
        url = f'/formulir/kaji-ulang/{obj.pk}/cetak/'
        return format_html('<a href="{}" target="_blank">🖨️ Cetak Form Kaji Ulang PDF</a>', url)
    aksi_cetak_detail.short_description = 'Cetak PDF'

    def info_perusahaan_ringkas(self, obj):
        if not obj or not obj.pk:
            return '—'
        return format_html(
            '<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px 20px;font-size:12px;">'
            '<div><span style="font-size:10px;color:#94a3b8;text-transform:uppercase;font-weight:700;">Nama Perusahaan</span><div style="color:#1e293b;margin-top:2px;">{}</div></div>'
            '<div><span style="font-size:10px;color:#94a3b8;text-transform:uppercase;font-weight:700;">Jenis Sertifikasi</span><div style="color:#1e293b;margin-top:2px;">{}</div></div>'
            '<div><span style="font-size:10px;color:#94a3b8;text-transform:uppercase;font-weight:700;">Ruang Lingkup</span><div style="color:#1e293b;margin-top:2px;">{}</div></div>'
            '<div><span style="font-size:10px;color:#94a3b8;text-transform:uppercase;font-weight:700;">Tipe/Jenis</span><div style="color:#1e293b;margin-top:2px;">{}</div></div>'
            '<div><span style="font-size:10px;color:#94a3b8;text-transform:uppercase;font-weight:700;">Nomor Surat</span><div style="color:#1e293b;margin-top:2px;">{}</div></div>'
            '<div><span style="font-size:10px;color:#94a3b8;text-transform:uppercase;font-weight:700;">Tanggal Surat</span><div style="color:#1e293b;margin-top:2px;">{}</div></div>'
            '</div>',
            obj.nama_perusahaan or '—',
            obj.get_jenis_sertifikasi_display() if obj.jenis_sertifikasi else '—',
            obj.ruang_lingkup or '—',
            obj.tipe_jenis or '—',
            obj.nomor_surat or '—',
            obj.tanggal_surat or '—',
        )
    info_perusahaan_ringkas.short_description = 'Informasi Perusahaan'

    def info_lembaga_ringkas(self, obj):
        if not obj or not obj.pk:
            return '—'
        return format_html(
            '<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px 20px;font-size:12px;">'
            '<div><span style="font-size:10px;color:#94a3b8;text-transform:uppercase;font-weight:700;">Auditor</span><div style="color:#1e293b;margin-top:2px;">{}</div></div>'
            '<div><span style="font-size:10px;color:#94a3b8;text-transform:uppercase;font-weight:700;">PPC</span><div style="color:#1e293b;margin-top:2px;">{}</div></div>'
            '<div><span style="font-size:10px;color:#94a3b8;text-transform:uppercase;font-weight:700;">Laboratorium</span><div style="color:#1e293b;margin-top:2px;">{}</div></div>'
            '</div>',
            obj.auditor or '—',
            obj.ppc or '—',
            obj.laboratorium or '—',
        )
    info_lembaga_ringkas.short_description = 'Kesiapan Lembaga Sertifikasi'

    def info_sistem(self, obj):
        if not obj.pk or not obj.jenis_sertifikasi:
            return '-'
        info = {
            'TIPE5': 'Sertifikasi Produk Tipe 5 → dokumen 1–21',
            'TIPE1B': 'Sertifikasi Produk Tipe 1b → dokumen 1–8, 10, 12–14, 19–24',
            'ISO9001': 'ISO 9001 → dokumen 1–9',
            'HACCP': 'HACCP → dokumen 1, 2, 3, 4, 5, 7, 8, 18, 25',
        }
        text = info.get(obj.jenis_sertifikasi, '-')
        return format_html('<div style="padding:8px 12px;background:#f0f9ff;border-left:3px solid #1d4ed8;border-radius:4px;font-size:13px;">{}</div>', text)
    info_sistem.short_description = 'Catatan Sistem'

    fieldsets = (
        ('Permohonan', {
            'fields': ('formulir', 'jenis_sertifikasi', 'tanggal_terbit'),
            'classes': ('hidden',),
        }),
        ('Informasi Perusahaan', {
            'fields': ('info_perusahaan_ringkas',),
        }),
        ('Kesiapan Lembaga Sertifikasi', {
            'fields': ('info_lembaga_ringkas',),
            'classes': ('hidden',),
        }),
        ('Verifikasi & Tanda Tangan', {
            'fields': (
                'nama_verifikator', 'jabatan_verifikator',
                'tanggal_verifikasi',
            ),
        }),
        ('_hidden_fields', {
            'fields': ('kota_tanggal', 'disposisi_ketua_tim', 'disposisi_kepala'),
            'classes': ('hidden',),
        }),
    )

    def get_urls(self):
        from django.urls import path as url_path
        urls = super().get_urls()
        custom = [
            url_path('<int:pk>/upload/', self.admin_site.admin_view(self.upload_dokumen_view), name='formulirpermohonan_upload'),
        ]
        return custom + urls

    def upload_dokumen_view(self, request, pk):
        from django.shortcuts import get_object_or_404, redirect
        from django.contrib import messages
        from .models_upload import DokumenPendukung
        from .models_kaji_ulang import DAFTAR_DOKUMEN, DOKUMEN_FOTO
        from django.template.response import TemplateResponse

        formulir = get_object_or_404(FormulirPermohonan, pk=pk)
        # Item 1-3 diupload jadi satu lewat "Upload Berkas Ditandatangani", jadi tidak dobel di sini.
        daftar = [(n, nama, wajib) for n, nama, wajib in DAFTAR_DOKUMEN if n not in (1, 2, 3)]

        if request.method == 'POST':
            nomor = request.POST.get('nomor_dokumen')

            if request.POST.get('tandai_siinas') and nomor:
                DokumenPendukung.objects.update_or_create(
                    formulir=formulir, nomor_dokumen=nomor,
                    defaults={'sudah_di_siinas': True, 'file': None}
                )
                messages.success(request, f'Dokumen no. {nomor} ditandai sudah tersedia di SIINAS.')
                return redirect(f'/admin/core/formulirpermohonan/{pk}/upload/')

            file = request.FILES.get('file')
            if file and nomor:
                is_foto = nomor.isdigit() and int(nomor) in DOKUMEN_FOTO
                if file.size > 3 * 1024 * 1024:
                    messages.error(request, 'File terlalu besar. Maksimal 3MB.')
                elif is_foto and not file.name.lower().endswith(('.jpg', '.jpeg', '.png')):
                    messages.error(request, 'Hanya file JPG/PNG yang diizinkan untuk foto produk.')
                elif not is_foto and not file.name.lower().endswith('.pdf'):
                    messages.error(request, 'Hanya file PDF yang diizinkan.')
                else:
                    DokumenPendukung.objects.update_or_create(
                        formulir=formulir, nomor_dokumen=nomor,
                        defaults={'file': file, 'sudah_di_siinas': False}
                    )
                    messages.success(request, f'Dokumen no. {nomor} berhasil diupload.')
            return redirect(f'/admin/core/formulirpermohonan/{pk}/upload/')

        tersimpan = {d.nomor_dokumen: d for d in formulir.dokumen_pendukung.all()}
        dokumen_list = []
        for nomor, nama, wajib in daftar:
            dok = tersimpan.get(str(nomor))
            lengkap = dok is not None and (bool(dok.file) or dok.sudah_di_siinas)
            dokumen_list.append({
                'nomor': nomor,
                'nama': nama,
                'wajib': wajib,
                'uploaded': lengkap,
                'sudah_di_siinas': dok.sudah_di_siinas if dok else False,
                'file_url': dok.file.url if (dok and dok.file) else None,
            })

        context = {
            **self.admin_site.each_context(request),
            'formulir': formulir,
            'dokumen_list': dokumen_list,
            'jumlah_upload': sum(1 for item in dokumen_list if item['uploaded']),
            'total_dokumen': len(daftar),
            'jumlah_wajib_upload': sum(1 for item in dokumen_list if item['wajib'] and item['uploaded']),
            'total_wajib': sum(1 for d in daftar if d[2]),
            'opts': self.model._meta,
        }
        return TemplateResponse(request, 'admin/core/formulirpermohonan/upload_dokumen.html', context)

    def save_model(self, request, obj, form, change):
        if not change and obj.formulir:
            f = obj.formulir
            obj.nama_perusahaan = f.nama_perusahaan
            obj.ruang_lingkup = f.komoditi or f.tipe_jenis_produk or '-'
            obj.tipe_jenis = f.tipe_jenis_produk or '-'
            obj.nomor_surat = f.izin_usaha_industri or '-'
            obj.tanggal_surat = f.akte_notaris_tanggal or obj.tanggal_terbit
        # Selalu hitung ulang status kelengkapan
        if obj.pk:
            obj.status_kelengkapan = obj.hitung_status()
        super().save_model(request, obj, form, change)
        if not change:
            self._sync_checklist_dokumen(obj)

    def _sync_checklist_dokumen(self, obj):
        # Sinkronkan status file & SIINAS setiap item checklist dari data dokumen pemohon
        # (DokumenPendukung) yang sesungguhnya. Dipanggil saat KajiUlangPermohonan pertama
        # dibuat DAN setiap kali halaman detailnya dibuka, karena pemohon bisa saja masih
        # mengupload/melengkapi dokumen setelah kaji ulang dibuat -- get_or_create saja tidak
        # cukup sebab itu hanya mengisi default sekali di awal dan tidak pernah menimpa ulang.
        # kelengkapan/kesesuaian/keterangan yang SUDAH direview manual oleh admin/MO tidak pernah
        # diturunkan otomatis oleh sinkronisasi ini, hanya bisa naik dari False ke True.
        from .models_upload import DokumenPendukung
        uploaded = {d.nomor_dokumen: d for d in DokumenPendukung.objects.filter(formulir=obj.formulir)}
        daftar = [(n, nama, wajib) for n, nama, wajib in DAFTAR_DOKUMEN]
        berkas_ttd_ada = bool(obj.formulir.surat_permohonan_ttd)
        for nomor, nama, wajib in daftar:
            if nomor in (1, 2, 3):
                # Surat Permohonan/Data Perusahaan/Daftar Isian Permohonan diupload jadi satu lewat "Upload Berkas Ditandatangani"
                sudah_ada = berkas_ttd_ada
                file_terkait = obj.formulir.surat_permohonan_ttd if berkas_ttd_ada else None
                siinas = False
            else:
                dok = uploaded.get(str(nomor))
                sudah_ada = bool(dok and (dok.file or dok.sudah_di_siinas))
                file_terkait = dok.file if (dok and dok.file) else None
                siinas = bool(dok and dok.sudah_di_siinas)
            item, created = ChecklistDokumen.objects.get_or_create(
                kaji_ulang=obj, nomor=nomor,
                defaults={
                    'nama_dokumen': nama,
                    'file_user': file_terkait,
                    'kelengkapan': sudah_ada,
                    'sudah_di_siinas': siinas,
                }
            )
            if not created:
                changed = []
                if item.file_user != file_terkait:
                    item.file_user = file_terkait
                    changed.append('file_user')
                if item.sudah_di_siinas != siinas:
                    item.sudah_di_siinas = siinas
                    changed.append('sudah_di_siinas')
                if sudah_ada and not item.kelengkapan:
                    item.kelengkapan = True
                    changed.append('kelengkapan')
                if changed:
                    item.save(update_fields=changed)


# ==============================================================================
# 8. INVOICE
# ==============================================================================

from .models_invoice import Invoice
from django.utils import timezone


@admin.register(Invoice)
class InvoiceAdmin(UnfoldModelAdmin):
    list_display = ('nama_perusahaan', 'status_bayar_badge', 'diunggah_pada', 'bukti_bayar_link', 'aksi')
    list_filter = []
    search_fields = []
    readonly_fields = ('diunggah_pada', 'bukti_diunggah_pada', 'dikonfirmasi_oleh', 'preview_bukti_bayar')
    actions = ['konfirmasi_pembayaran']

    fieldsets = (
        ('Permohonan', {'fields': ('formulir',)}),
        ('Invoice dari Admin', {'fields': ('file_invoice', 'catatan_invoice')}),
        ('Status & Bukti Bayar', {'fields': ('status_bayar', 'preview_bukti_bayar', 'bukti_diunggah_pada', 'dikonfirmasi_oleh')}),
        ('Metadata', {'fields': ('diunggah_pada',)}),
    )

    def nama_perusahaan(self, obj):
        return obj.formulir.nama_perusahaan
    nama_perusahaan.short_description = 'Perusahaan'
    nama_perusahaan.admin_order_field = 'formulir__nama_perusahaan'

    STATUS_COLOR = {
        'MENUNGGU': '#d97706',
        'DIBAYAR': '#1d4ed8',
        'DIKONFIRMASI': '#059669',
    }

    def status_bayar_badge(self, obj):
        color = self.STATUS_COLOR.get(obj.status_bayar, '#94a3b8')
        return format_html(
            '<span style="background:{};color:#fff;padding:3px 12px;border-radius:20px;font-size:11px;font-weight:600;">{}</span>',
            color, obj.get_status_bayar_display()
        )
    status_bayar_badge.short_description = 'Status Bayar'

    def bukti_bayar_link(self, obj):
        if obj.file_bukti_bayar:
            return format_html(
                '<a href="{}" target="_blank" style="color:#1d4ed8;font-weight:600;">📎 Lihat Bukti</a>',
                obj.file_bukti_bayar.url
            )
        return format_html('<span style="color:#94a3b8;">Belum ada</span>')
    bukti_bayar_link.short_description = 'Bukti Bayar'

    def preview_bukti_bayar(self, obj):
        if obj.file_bukti_bayar:
            return format_html('<a href="{}" target="_blank">📎 Lihat File Bukti Pembayaran</a>', obj.file_bukti_bayar.url)
        return '—'
    preview_bukti_bayar.short_description = 'File Bukti Bayar'

    def aksi(self, obj):
        return format_html(
            '<a href="/admin/core/invoice/{}/change/" style="background:#f1f5f9;color:#475569;padding:3px 10px;border-radius:6px;font-size:12px;text-decoration:none;border:1px solid #e2e8f0;">Detail</a>',
            obj.pk
        )
    aksi.short_description = 'Aksi'

    @admin.action(description='✅ Konfirmasi Pembayaran')
    def konfirmasi_pembayaran(self, request, queryset):
        from .utils_wa import notif_invoice_dikonfirmasi
        qs = queryset.filter(status_bayar='DIBAYAR')
        items = list(qs.select_related('formulir'))
        updated = qs.update(status_bayar='DIKONFIRMASI', dikonfirmasi_oleh=request.user)
        for inv in items:
            notif_invoice_dikonfirmasi(inv)
        self.message_user(request, f'{updated} invoice dikonfirmasi.')

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        # Kirim WA ke pemohon saat invoice baru dibuat
        if not change:
            from .utils_wa import notif_invoice_tersedia
            notif_invoice_tersedia(obj)


# ==============================================================================
# 9. PERJANJIAN KERJA SAMA (PKS)
# ==============================================================================

@admin.register(PerjanjianKerjaSama)
class PKSAdmin(UnfoldModelAdmin):
    list_display = ('nama_perusahaan', 'status_badge', 'diunggah_pada', 'pks_ttd_link', 'aksi')
    list_filter = []
    search_fields = []
    readonly_fields = ('diunggah_pada', 'ttd_diunggah_pada', 'dikonfirmasi_oleh', 'preview_pks_ttd')
    actions = ['konfirmasi_pks']

    fieldsets = (
        ('Permohonan', {'fields': ('formulir',)}),
        ('Dokumen PKS dari Admin', {'fields': ('file_pks', 'catatan')}),
        ('Status & Dokumen TTD', {'fields': ('status', 'preview_pks_ttd', 'ttd_diunggah_pada', 'dikonfirmasi_oleh')}),
        ('Metadata', {'fields': ('diunggah_pada',)}),
    )

    STATUS_COLOR = {
        'MENUNGGU_TTD': '#d97706',
        'DITANDATANGANI': '#1d4ed8',
        'SELESAI': '#059669',
    }

    def nama_perusahaan(self, obj):
        return obj.formulir.nama_perusahaan
    nama_perusahaan.short_description = 'Perusahaan'

    def status_badge(self, obj):
        color = self.STATUS_COLOR.get(obj.status, '#94a3b8')
        return format_html(
            '<span style="background:{};color:#fff;padding:3px 12px;border-radius:20px;font-size:11px;font-weight:600;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Status'

    def pks_ttd_link(self, obj):
        if obj.file_pks_ttd:
            return format_html('<a href="{}" target="_blank" style="color:#1d4ed8;font-weight:600;">📎 Lihat TTD</a>', obj.file_pks_ttd.url)
        return format_html('<span style="color:#94a3b8;">Belum ada</span>')
    pks_ttd_link.short_description = 'Dok. TTD Pemohon'

    def preview_pks_ttd(self, obj):
        if obj.file_pks_ttd:
            return format_html('<a href="{}" target="_blank">📎 Lihat Dokumen TTD dari Pemohon</a>', obj.file_pks_ttd.url)
        return '—'
    preview_pks_ttd.short_description = 'File TTD Pemohon'

    def aksi(self, obj):
        return format_html(
            '<a href="/admin/core/perjanjiankerjasama/{}/change/" style="background:#f1f5f9;color:#475569;padding:3px 10px;border-radius:6px;font-size:12px;text-decoration:none;border:1px solid #e2e8f0;">Detail</a>',
            obj.pk
        )
    aksi.short_description = 'Aksi'

    @admin.action(description='✅ Tandai PKS Selesai')
    def konfirmasi_pks(self, request, queryset):
        updated = queryset.filter(status='DITANDATANGANI').update(
            status='SELESAI',
            dikonfirmasi_oleh=request.user,
        )
        self.message_user(request, f'{updated} PKS ditandai selesai.')

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        # Kirim WA ke pemohon saat PKS baru diunggah admin
        if not change:
            from .utils_wa import notif_pks_tersedia
            notif_pks_tersedia(obj)


# ==============================================================================
# 10. PENUGASAN AUDIT
# ==============================================================================

def is_auditor(user):
    return user.is_authenticated and user.has_role('AUDITOR')

def is_ppc(user):
    return user.is_authenticated and user.has_role('PPC')

def is_evaluator(user):
    return user.is_authenticated and user.has_role('EVALUATOR')

class EvaluatorOrAdminMixin:
    """Izinkan akses ke Evaluator dan admin penuh."""
    def has_module_perms(self, request, app_label):
        if is_evaluator(request.user):
            return True
        return super().has_module_perms(request, app_label)

    def has_view_permission(self, request, obj=None):
        if is_evaluator(request.user):
            return True
        return super().has_view_permission(request, obj)

    def has_change_permission(self, request, obj=None):
        if is_evaluator(request.user):
            return True
        return super().has_change_permission(request, obj)

    def has_add_permission(self, request):
        if is_evaluator(request.user):
            return False  # Evaluator hanya bisa lihat & edit, tidak tambah
        return super().has_add_permission(request)

    def has_delete_permission(self, request, obj=None):
        if is_evaluator(request.user):
            return False
        return super().has_delete_permission(request, obj)

class AuditorOrAdminMixin:
    """Izinkan akses untuk admin penuh, AUDITOR yang ditugaskan, atau PPC."""
    def has_module_perms(self, request, app_label):
        if is_auditor(request.user) or is_ppc(request.user):
            return True
        return super().has_module_perms(request, app_label)

    def _auditor_boleh_akses(self, request, obj):
        """Cek apakah auditor ini ditugaskan ke obj (sebagai lead atau anggota)."""
        from .models_audit import PenugasanAudit
        from .models_tindakan import TindakanPerbaikan
        if isinstance(obj, PenugasanAudit):
            return (
                obj.auditor.filter(pk=request.user.pk).exists() or
                obj.lead_auditor_id == request.user.pk
            )
        if isinstance(obj, TindakanPerbaikan):
            penugasan = obj.checklist_item.checklist.penugasan
            return (
                penugasan.auditor.filter(pk=request.user.pk).exists() or
                penugasan.lead_auditor_id == request.user.pk
            )
        return True

    def has_view_permission(self, request, obj=None):
        if is_ppc(request.user):
            return True
        if is_auditor(request.user):
            if obj is not None:
                return self._auditor_boleh_akses(request, obj)
            return True
        return super().has_view_permission(request, obj)

    def has_change_permission(self, request, obj=None):
        if is_ppc(request.user):
            return False  # PPC hanya bisa lihat, tidak edit penugasan
        if is_auditor(request.user):
            if obj is not None:
                return self._auditor_boleh_akses(request, obj)
            return True
        return super().has_change_permission(request, obj)

    def has_add_permission(self, request):
        if is_auditor(request.user) or is_ppc(request.user):
            return False
        return super().has_add_permission(request)

    def has_delete_permission(self, request, obj=None):
        if is_auditor(request.user) or is_ppc(request.user):
            return False
        return super().has_delete_permission(request, obj)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if is_ppc(request.user):
            # PPC bisa lihat semua penugasan
            from .models_audit import PenugasanAudit
            if qs.model == PenugasanAudit:
                return qs
            return qs.none()
        if is_auditor(request.user):
            from .models_audit import PenugasanAudit
            from .models_tindakan import TindakanPerbaikan
            if qs.model == PenugasanAudit:
                return qs.filter(
                    models.Q(lead_auditor=request.user) | models.Q(auditor=request.user)
                ).distinct()
            if qs.model == TindakanPerbaikan:
                return qs.filter(
                    models.Q(item__checklist__penugasan__lead_auditor=request.user) |
                    models.Q(item__checklist__penugasan__auditor=request.user) |
                    models.Q(item_haccp__checklist__penugasan__lead_auditor=request.user) |
                    models.Q(item_haccp__checklist__penugasan__auditor=request.user) |
                    models.Q(item_iso22000__checklist__penugasan__lead_auditor=request.user) |
                    models.Q(item_iso22000__checklist__penugasan__auditor=request.user)
                ).distinct()
        return qs

class PenugasanAuditForm(forms.ModelForm):
    checklist_dipilih = forms.MultipleChoiceField(
        choices=[
            ('iso', 'ISO 9001 / Produk SNI'),
            ('haccp', 'HACCP'),
            ('iso22000', 'ISO 22000'),
        ],
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label='Checklist yang Digunakan',
        help_text='Pilih checklist yang berlaku untuk audit ini. Kosongkan agar sistem mendeteksi otomatis dari Standar Sertifikasi formulir.',
    )

    class Meta:
        model = PenugasanAudit
        fields = '__all__'


@admin.register(PenugasanAudit)
class PenugasanAuditAdmin(AuditorOrAdminMixin, UnfoldModelAdmin):
    form = PenugasanAuditForm
    list_display = ('nama_perusahaan', 'status_badge', 'tanggal_audit', 'tanggal_sampel_display', 'tim_auditor', 'petugas_sampel_singkat', 'progress_closing', 'aksi_checklist')
    list_filter = []
    search_fields = []
    change_form_template = 'admin/core/penugasanaudit/change_form.html'
    readonly_fields = ('dibuat_pada', 'diperbarui_pada')
    actions = ['tandai_berlangsung', 'tandai_selesai', 'tandai_ditunda']
    inlines = []  # HasilAuditInline ditambah setelah class didefinisikan

    def get_inlines(self, request, obj=None):
        from .models_tindakan import HasilAuditUpload
        class _HasilInline(UnfoldStackedInline):
            model = HasilAuditUpload
            extra = 0
            max_num = 1
            verbose_name_plural = '📎 Upload Laporan Audit (TTD)'
            fields = ('file_laporan', 'catatan')
        return [_HasilInline]

    fieldsets = (
        ('Permohonan', {'fields': ('formulir', 'status')}),
        ('Jadwal', {'fields': ('tanggal_audit', 'tanggal_sampel', 'lokasi_audit')}),
        ('Tim Penugasan', {
            'fields': ('lead_auditor', 'auditor', 'petugas_sampel'),
            'description': 'Lead Auditor berhak mengisi checklist. Anggota hanya bisa melihat.',
        }),
        ('Checklist Audit', {
            'fields': ('checklist_dipilih',),
            'description': 'Ditentukan oleh Manajer Operasional. Menentukan checklist mana yang harus diisi auditor.',
        }),
        ('Catatan', {'fields': ('catatan',)}),
        ('Metadata', {'fields': ('dibuat_pada', 'diperbarui_pada'), 'classes': ('collapse',)}),
    )

    def get_readonly_fields(self, request, obj=None):
        ro = list(self.readonly_fields)
        if is_auditor(request.user):
            if 'formulir' not in ro:
                ro.append('formulir')
        role = getattr(request.user, 'role', None)
        if role not in ('MO', 'ADMIN') and not request.user.is_superuser:
            ro.append('checklist_dipilih')
        return ro

    STATUS_COLOR = {
        'DIJADWALKAN': '#d97706',
        'BERLANGSUNG': '#1d4ed8',
        'SELESAI': '#059669',
        'DITUNDA': '#dc2626',
    }

    def nama_perusahaan(self, obj):
        return obj.formulir.nama_perusahaan
    nama_perusahaan.short_description = 'Perusahaan'
    nama_perusahaan.admin_order_field = 'formulir__nama_perusahaan'

    def nama_perusahaan_plain(self, obj):
        from django.utils.html import mark_safe
        return mark_safe(
            f'<span style="color:#1e293b;font-weight:500;">{obj.formulir.nama_perusahaan}</span>'
            f'<div style="font-size:11px;color:#64748b;margin-top:2px;">{obj.formulir.get_jenis_industri_display()}</div>'
        )
    nama_perusahaan_plain.short_description = 'Perusahaan'

    def change_view(self, request, object_id, form_url='', extra_context=None):
        """Redirect auditor dan PPC ke halaman detail, bukan form edit."""
        if is_auditor(request.user) or is_ppc(request.user):
            from django.http import HttpResponseRedirect
            return HttpResponseRedirect(f'/penugasan/{object_id}/detail/')
        return super().change_view(request, object_id, form_url, extra_context)

    def get_list_display(self, request):
        if is_auditor(request.user) or is_ppc(request.user):
            return ('nama_perusahaan_plain', 'status_badge', 'tanggal_audit', 'aksi_checklist')
        return ('nama_perusahaan', 'status_badge', 'tanggal_audit', 'tanggal_sampel_display', 'tim_auditor', 'petugas_sampel_singkat', 'aksi_checklist')

    def status_badge(self, obj):
        color = self.STATUS_COLOR.get(obj.status, '#94a3b8')
        return format_html(
            '<span style="background:{};color:#fff;padding:3px 12px;border-radius:20px;font-size:11px;font-weight:600;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Status'

    def tim_auditor(self, obj):
        from django.utils.html import mark_safe
        parts = []
        if obj.lead_auditor:
            name = obj.lead_auditor.get_full_name() or obj.lead_auditor.username
            parts.append(f'<span style="font-weight:600;">{name}</span> <span style="background:#dbeafe;color:#1d4ed8;font-size:9px;padding:1px 5px;border-radius:8px;font-weight:700;">Lead</span>')
        for u in obj.auditor.all():
            if not obj.lead_auditor or u.pk != obj.lead_auditor.pk:
                parts.append(u.get_full_name() or u.username)
        if not parts:
            return format_html('<span style="color:#94a3b8;">—</span>')
        return mark_safe(' <span style="color:#cbd5e1;margin:0 4px;">|</span> '.join(parts))
    tim_auditor.short_description = 'Tim Auditor'

    def tim_sampel(self, obj):
        if not obj.petugas_sampel:
            return format_html('<span style="color:#94a3b8;">—</span>')
        name = obj.petugas_sampel.get_full_name() or obj.petugas_sampel.username
        return format_html('<div style="white-space:nowrap;">{}</div>', name)
    tim_sampel.short_description = 'Petugas Sampel'

    def tanggal_sampel_display(self, obj):
        if not obj.tanggal_sampel:
            return format_html('<span style="color:#94a3b8;font-size:12px;">—</span>')
        return format_html(
            '<span style="color:#0f766e;font-weight:500;">{}</span>',
            obj.tanggal_sampel.strftime('%d %b %Y')
        )
    tanggal_sampel_display.short_description = 'Tgl Sampel'
    tanggal_sampel_display.admin_order_field = 'tanggal_sampel'

    def petugas_sampel_singkat(self, obj):
        if not obj.petugas_sampel:
            return format_html('<span style="color:#94a3b8;font-size:12px;">—</span>')
        label = obj.petugas_sampel.get_full_name() or obj.petugas_sampel.username
        return format_html(
            '<span style="background:#f0fdf4;color:#166534;padding:2px 8px;border-radius:10px;font-size:11px;white-space:nowrap;">'
            '<span class="mdi mdi-account-outline" style="vertical-align:middle;margin-right:3px;"></span>{}</span>',
            label
        )
    petugas_sampel_singkat.short_description = 'PPC'

    def progress_closing(self, obj):
        from django.utils import timezone
        formulir = getattr(obj, 'formulir', None)
        standar_list = formulir.daftar_standar_efektif if formulir else ['PRODUK_SNI']
        checklists = []
        if 'HACCP' in standar_list:
            try:
                checklists.append(obj.checklist_haccp)
            except Exception:
                pass
        if any(s in standar_list for s in ('PRODUK_SNI', 'ISO9001')):
            try:
                checklists.append(obj.checklist_iso)
            except Exception:
                pass
        if not checklists:
            return format_html('<span style="color:#94a3b8;font-size:11px;">Belum ada checklist</span>')
        # Gabungkan temuan dari semua checklist (ISO & HACCP) yang berlaku untuk formulir ini
        items = []
        for cl in checklists:
            items.extend(cl.items.filter(hasil__in=['MINOR', 'MAJOR', 'OBSERVASI']))
        total = len(items)
        if total == 0:
            return format_html('<span style="color:#94a3b8;font-size:11px;">Tidak ada temuan</span>')
        today = timezone.now().date()
        diterima = 0
        overdue = 0
        for item in items:
            try:
                tp = item.tindakan_perbaikan
                if tp.status == 'DITERIMA':
                    diterima += 1
                elif tp.target_selesai and tp.target_selesai < today:
                    overdue += 1
            except Exception:
                pass
        pct = int(diterima / total * 100) if total > 0 else 0
        color = '#16a34a' if pct == 100 else '#d97706' if overdue else '#1e3a5f'
        overdue_html = (
            f'<div style="margin-top:2px;"><span style="background:#fee2e2;color:#991b1b;'
            f'padding:1px 6px;border-radius:8px;font-size:10px;font-weight:700;">'
            f'<span class="mdi mdi-clock-alert" style="vertical-align:middle;"></span> {overdue} terlambat</span></div>'
            if overdue else ''
        )
        return format_html(
            '<div style="min-width:110px;">'
            '<div style="font-size:12px;font-weight:700;color:{};margin-bottom:3px;">{}/{} ditutup</div>'
            '<div style="background:#e2e8f0;border-radius:4px;height:5px;width:100px;">'
            '<div style="background:{};width:{}%;height:5px;border-radius:4px;transition:width 0.3s;"></div>'
            '</div>{}</div>',
            color, diterima, total, color, pct, overdue_html
        )
    progress_closing.short_description = 'Closing'

    def aksi_checklist(self, obj):
        # Sembunyikan tombol Ceklis untuk PPC
        request = getattr(self, '_current_request', None)
        hide_checklist = request and is_ppc(request.user)

        detail_btn = format_html(
            '<a href="/penugasan/{}/detail/" style="background:#1e3a5f;color:#fff;padding:5px 12px;'
            'border-radius:6px;font-size:11px;text-decoration:none;font-weight:600;white-space:nowrap;display:inline-block;">🔍 Detail</a>',
            obj.pk
        )
        from django.utils.html import mark_safe
        if hide_checklist:
            return mark_safe(f'<div>{detail_btn}</div>')
        checklist_btn = format_html(
            '<a href="/checklist/{}/" style="background:#1d4ed8;color:#fff;padding:5px 12px;'
            'border-radius:6px;font-size:11px;text-decoration:none;font-weight:600;white-space:nowrap;display:inline-block;margin-top:3px;">📋 Ceklis</a>',
            obj.pk
        )
        return mark_safe(f'<div>{detail_btn} {checklist_btn}</div>')
    aksi_checklist.short_description = 'Aksi'

    def changelist_view(self, request, extra_context=None):
        self._current_request = request
        return super().changelist_view(request, extra_context)

    @admin.action(description='▶ Tandai: Sedang Berlangsung')
    def tandai_berlangsung(self, request, queryset):
        updated = queryset.filter(status='DIJADWALKAN').update(status='BERLANGSUNG')
        self.message_user(request, f'{updated} penugasan diubah ke Sedang Berlangsung.')

    @admin.action(description='✅ Tandai: Selesai')
    def tandai_selesai(self, request, queryset):
        updated = queryset.filter(status__in=['DIJADWALKAN', 'BERLANGSUNG']).update(status='SELESAI')
        self.message_user(request, f'{updated} penugasan ditandai Selesai.')

    @admin.action(description='⏸ Tandai: Ditunda')
    def tandai_ditunda(self, request, queryset):
        updated = queryset.exclude(status='SELESAI').update(status='DITUNDA')
        self.message_user(request, f'{updated} penugasan ditandai Ditunda.')

    def save_model(self, request, obj, form, change):
        self._penugasan_is_new = not change
        super().save_model(request, obj, form, change)
        # Kirim WA ke pemohon saat penugasan audit baru dibuat
        if not change:
            from .utils_wa import notif_audit_dijadwalkan
            notif_audit_dijadwalkan(obj)

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        # Kirim WA ke auditor & PPC hanya saat penugasan BARU dibuat
        # (M2M auditor baru tersimpan setelah save_related)
        if getattr(self, '_penugasan_is_new', False):
            try:
                from .utils_wa import notif_penugasan_ke_auditor
                notif_penugasan_ke_auditor(form.instance)
            except Exception:
                pass
            self._penugasan_is_new = False


# ==============================================================================
# 11. CHECKLIST AUDIT ISO 9001
# ==============================================================================

from .models_checklist import ChecklistAuditISO, ItemChecklistISO, ChecklistAuditHACCP, ItemChecklistHACCP, ChecklistAuditISO22000, ItemChecklistISO22000


@admin.register(ChecklistAuditISO)
class ChecklistAuditISOAdmin(UnfoldModelAdmin):
    list_display = ('__str__', 'kesimpulan_badge', 'dibuat_pada', 'aksi_buka')
    list_filter = []
    search_fields = []
    readonly_fields = ('dibuat_pada', 'diperbarui_pada')

    KESIMPULAN_COLOR = {
        'LULUS': '#059669',
        'LULUS_BERSYARAT': '#d97706',
        'TIDAK_LULUS': '#dc2626',
        'DRAFT': '#94a3b8',
    }

    def kesimpulan_badge(self, obj):
        color = self.KESIMPULAN_COLOR.get(obj.kesimpulan, '#94a3b8')
        return format_html(
            '<span style="background:{};color:#fff;padding:3px 12px;border-radius:20px;font-size:11px;font-weight:600;">{}</span>',
            color, obj.get_kesimpulan_display()
        )
    kesimpulan_badge.short_description = 'Kesimpulan'

    def aksi_buka(self, obj):
        return format_html(
            '<a href="/checklist/{}/" style="background:#1d4ed8;color:#fff;padding:4px 12px;border-radius:6px;font-size:12px;text-decoration:none;font-weight:600;">📋 Buka Checklist</a>',
            obj.penugasan.pk
        )
    aksi_buka.short_description = 'Aksi'

    def has_add_permission(self, request):
        return False




@admin.register(ChecklistAuditHACCP)
class ChecklistAuditHACCPAdmin(UnfoldModelAdmin):
    list_display = ('__str__', 'kesimpulan_badge', 'dibuat_pada', 'aksi_buka')
    list_filter = []
    search_fields = []
    readonly_fields = ('dibuat_pada', 'diperbarui_pada')

    KESIMPULAN_COLOR = {
        'LULUS': '#059669',
        'LULUS_MINOR': '#d97706',
        'LULUS_MAJOR': '#dc2626',
        'DRAFT': '#94a3b8',
    }

    def kesimpulan_badge(self, obj):
        color = self.KESIMPULAN_COLOR.get(obj.kesimpulan, '#94a3b8')
        return format_html(
            '<span style="background:{};color:#fff;padding:3px 12px;border-radius:20px;font-size:11px;font-weight:600;">{}</span>',
            color, obj.get_kesimpulan_display()
        )
    kesimpulan_badge.short_description = 'Kesimpulan'

    def aksi_buka(self, obj):
        return format_html(
            '<a href="/checklist/{}/" style="background:#0f766e;color:#fff;padding:4px 12px;border-radius:6px;font-size:12px;text-decoration:none;font-weight:600;">📋 Buka Checklist HACCP</a>',
            obj.penugasan.pk
        )
    aksi_buka.short_description = 'Aksi'

    def has_add_permission(self, request):
        return False



@admin.register(ChecklistAuditISO22000)
class ChecklistAuditISO22000Admin(UnfoldModelAdmin):
    list_display = ('__str__', 'kesimpulan_badge', 'dibuat_pada', 'aksi_buka')
    list_filter = []
    search_fields = []
    readonly_fields = ('dibuat_pada', 'diperbarui_pada')

    KESIMPULAN_COLOR = {
        'LULUS': '#059669',
        'LULUS_MINOR': '#d97706',
        'LULUS_MAJOR': '#dc2626',
        'DRAFT': '#94a3b8',
    }

    def kesimpulan_badge(self, obj):
        color = self.KESIMPULAN_COLOR.get(obj.kesimpulan, '#94a3b8')
        return format_html(
            '<span style="background:{};color:#fff;padding:3px 12px;border-radius:20px;font-size:11px;font-weight:600;">{}</span>',
            color, obj.get_kesimpulan_display()
        )
    kesimpulan_badge.short_description = 'Kesimpulan'

    def aksi_buka(self, obj):
        return format_html(
            '<a href="/checklist/{}/?tipe=iso22000" style="background:#7c3aed;color:#fff;padding:4px 12px;border-radius:6px;font-size:12px;text-decoration:none;font-weight:600;">📋 Buka Checklist ISO 22000</a>',
            obj.penugasan.pk
        )
    aksi_buka.short_description = 'Aksi'

    def has_add_permission(self, request):
        return False


# ==============================================================================
# 12. HASIL AUDIT UPLOAD & TINDAKAN PERBAIKAN
# ==============================================================================

from .models_tindakan import HasilAuditUpload, TindakanPerbaikan
from django.utils import timezone


class HasilAuditInline(UnfoldStackedInline):
    model = HasilAuditUpload
    extra = 0
    max_num = 1
    verbose_name_plural = '📎 Upload Laporan Audit (TTD)'
    fields = ('file_laporan', 'catatan')
    readonly_fields = ('diunggah_pada',)

    def save_model(self, request, obj, form, change):
        if not obj.diunggah_oleh_id:
            obj.diunggah_oleh = request.user
        super().save_model(request, obj, form, change)


@admin.register(HasilAuditUpload)
class HasilAuditUploadAdmin(UnfoldModelAdmin):
    list_display = ('nama_perusahaan', 'diunggah_pada', 'file_link')
    readonly_fields = ('diunggah_pada', 'diunggah_oleh')

    def nama_perusahaan(self, obj):
        return obj.penugasan.formulir.nama_perusahaan
    nama_perusahaan.short_description = 'Perusahaan'

    def file_link(self, obj):
        if obj.file_laporan:
            return format_html('<a href="{}" target="_blank">📄 Lihat Laporan</a>', obj.file_laporan.url)
        return '—'
    file_link.short_description = 'File'

    def save_model(self, request, obj, form, change):
        if not obj.diunggah_oleh_id:
            obj.diunggah_oleh = request.user
        super().save_model(request, obj, form, change)


@admin.register(TindakanPerbaikan)
class TindakanPerbaikanAdmin(AuditorOrAdminMixin, UnfoldModelAdmin):
    list_display = ('perusahaan_info', 'klausul_info', 'status_badge', 'target_selesai', 'bukti_link', 'aksi')
    list_filter = []
    search_fields = []
    list_per_page = 20
    ordering = ('-pk',)
    readonly_fields = ('diajukan_pada', 'diverifikasi_pada', 'diverifikasi_oleh', 'info_temuan')
    actions = ['terima_tindakan', 'tolak_tindakan']

    fieldsets = (
        ('Temuan', {'fields': ('info_temuan',)}),
        ('Tindakan dari Pemohon', {'fields': ('akar_masalah', 'tindakan_perbaikan', 'target_selesai', 'bukti_file')}),
        ('Verifikasi', {'fields': ('status', 'catatan_verifikator', 'diajukan_pada', 'diverifikasi_pada', 'diverifikasi_oleh')}),
    )

    STATUS_COLOR = {
        'DRAFT': '#94a3b8', 'DIAJUKAN': '#1d4ed8',
        'DITERIMA': '#059669', 'DITOLAK': '#dc2626',
    }

    def info_temuan(self, obj):
        item = obj.checklist_item
        return format_html(
            '<div style="background:#f8fafc;border-left:3px solid #1d4ed8;padding:10px 14px;border-radius:4px;">'
            '<div style="font-size:11px;font-weight:700;color:#1d4ed8;margin-bottom:4px;">{} — {}</div>'
            '<div style="font-size:12px;color:#1e293b;">{}</div>'
            '<div style="margin-top:6px;"><span style="background:#fee2e2;color:#991b1b;padding:2px 8px;border-radius:10px;font-size:11px;font-weight:700;">{}</span></div>'
            '</div>',
            item.id_klausul, item.klausul, item.kriteria, item.get_hasil_display()
        )
    info_temuan.short_description = 'Detail Temuan'

    def perusahaan_info(self, obj):
        formulir = obj.checklist_item.checklist.penugasan.formulir
        tanggal = obj.checklist_item.checklist.penugasan.tanggal_audit
        return format_html(
            '<div style="font-weight:700;color:#1e293b;font-size:13px;">{}</div>'
            '<div style="font-size:10px;color:#64748b;margin-top:2px;">📅 Audit: {}</div>',
            formulir.nama_perusahaan,
            tanggal.strftime('%d %b %Y') if tanggal else '—',
        )
    perusahaan_info.short_description = 'Perusahaan'

    def klausul_info(self, obj):
        item = obj.checklist_item
        return format_html(
            '<span style="font-weight:600;color:#1e3a5f;">{}</span><br>'
            '<span style="font-size:11px;color:#64748b;">{}</span><br>'
            '<span style="background:#fee2e2;color:#991b1b;padding:1px 7px;border-radius:8px;font-size:10px;font-weight:700;">{}</span>',
            item.id_klausul,
            item.klausul[:55] + ('…' if len(item.klausul) > 55 else ''),
            item.get_hasil_display(),
        )
    klausul_info.short_description = 'Klausul / Temuan'

    def perusahaan(self, obj):
        return obj.checklist_item.checklist.penugasan.formulir.nama_perusahaan
    perusahaan.short_description = 'Perusahaan'

    def status_badge(self, obj):
        color = self.STATUS_COLOR.get(obj.status, '#94a3b8')
        return format_html(
            '<span style="background:{};color:#fff;padding:3px 12px;border-radius:20px;font-size:11px;font-weight:600;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Status'

    def bukti_link(self, obj):
        if obj.bukti_file:
            return format_html('<a href="{}" target="_blank">📎 Lihat Bukti</a>', obj.bukti_file.url)
        return format_html('<span style="color:#94a3b8;">Belum ada</span>')
    bukti_link.short_description = 'Bukti'

    def aksi(self, obj):
        return format_html(
            '<a href="/admin/core/tindakanperbaikan/{}/change/" style="background:#f1f5f9;color:#475569;padding:3px 10px;border-radius:6px;font-size:12px;text-decoration:none;border:1px solid #e2e8f0;">Detail</a>',
            obj.pk
        )
    aksi.short_description = 'Aksi'

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related(
            'item__checklist__penugasan__formulir', 'item__checklist__penugasan',
            'item_haccp__checklist__penugasan__formulir', 'item_haccp__checklist__penugasan',
            'item_iso22000__checklist__penugasan__formulir', 'item_iso22000__checklist__penugasan',
        )

    @admin.action(description='✅ Terima Tindakan Perbaikan')
    def terima_tindakan(self, request, queryset):
        from .utils_wa import notif_tindakan_diverifikasi
        qs = queryset.filter(status='DIAJUKAN')
        items = list(qs)
        updated = qs.update(status='DITERIMA', diverifikasi_oleh=request.user, diverifikasi_pada=timezone.now())
        for tp in items:
            notif_tindakan_diverifikasi(tp, diterima=True)
        self.message_user(request, f'{updated} tindakan perbaikan diterima.')

    @admin.action(description='❌ Tolak — Perlu Revisi')
    def tolak_tindakan(self, request, queryset):
        from .utils_wa import notif_tindakan_diverifikasi
        qs = queryset.filter(status='DIAJUKAN')
        items = list(qs)
        updated = qs.update(status='DITOLAK', diverifikasi_oleh=request.user, diverifikasi_pada=timezone.now())
        for tp in items:
            notif_tindakan_diverifikasi(tp, diterima=False)
        self.message_user(request, f'{updated} tindakan perbaikan ditolak.')


# ==============================================================================
# 13. EVALUASI AUDIT
# ==============================================================================

from .models_evaluasi import EvaluasiAudit
from .models_ttd import AmandemenSertifikat as _AmandemenModel
AmandemenSertifikat = _AmandemenModel
class AmandemenSertifikatInline(admin.StackedInline):
    model = AmandemenSertifikat
    extra = 0
    fields = ('nomor_amandemen_ro', 'tanggal', 'alasan', 'file_sertifikat', 'catatan', 'teks_preview')
    readonly_fields = ('nomor_amandemen_ro', 'teks_preview')

    def nomor_amandemen_ro(self, obj):
        return f"Amandemen Ke-{obj.nomor_amandemen}" if obj.pk else "Amandemen Baru"
    nomor_amandemen_ro.short_description = 'Nomor'

    def teks_preview(self, obj):
        if not obj.pk:
            return '\u2014 Simpan dulu untuk melihat teks amandemen \u2014'
        teks = obj.teks_sertifikat()
        return format_html(
            '<div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:14px 16px;'
            'font-family:monospace;font-size:12px;white-space:pre-wrap;color:#1e293b;line-height:1.7;">'
            '{}</div>'
            '<p style="font-size:11px;color:#64748b;margin-top:6px;">'
            '<span class=\"mdi mdi-information-outline\" style=\"vertical-align:middle;\"></span> '
            'Salin teks ini ke dokumen sertifikat, letakkan di bawah <strong>Dikeluarkan di / Tanggal</strong>, '
            'lalu cetak dan tandatangani.</p>',
            teks
        )
    teks_preview.short_description = 'Teks Amandemen (untuk sertifikat)'




@admin.register(EvaluasiAudit)
class EvaluasiAuditAdmin(EvaluatorOrAdminMixin, UnfoldModelAdmin):
    list_display = ('nama_perusahaan', 'rekomendasi_badge', 'tanggal_evaluasi', 'dievaluasi_oleh', 'jumlah_amandemen', 'aksi')
    list_filter = []
    search_fields = []
    readonly_fields = ('dibuat_pada', 'diperbarui_pada', 'dievaluasi_oleh')

    WARNA = {
        'PENDING': '#94a3b8',
        'TERBITKAN': '#059669',
        'AUDIT_ULANG': '#dc2626',
    }

    def nama_perusahaan(self, obj):
        return obj.formulir.nama_perusahaan
    nama_perusahaan.short_description = 'Perusahaan'

    def rekomendasi_badge(self, obj):
        color = self.WARNA.get(obj.rekomendasi, '#94a3b8')
        return format_html(
            '<span style="background:{};color:#fff;padding:3px 12px;border-radius:20px;font-size:11px;font-weight:600;">{}</span>',
            color, obj.get_rekomendasi_display()
        )
    rekomendasi_badge.short_description = 'Rekomendasi'

    def jumlah_amandemen(self, obj):
        n = obj.formulir.amandemen_set.count()
        if n == 0:
            return '—'
        return format_html(
            '<span style="background:#fef9c3;color:#854d0e;padding:2px 9px;border-radius:20px;font-size:11px;font-weight:700;">{} amandemen</span>',
            n
        )
    jumlah_amandemen.short_description = 'Amandemen'

    def aksi(self, obj):
        n = obj.formulir.amandemen_set.count()
        amd_badge = (
            f'<a href="/admin/core/amandemensertifikat/?formulir__id__exact={obj.formulir.pk}" '''
            'style="background:#fef9c3;color:#854d0e;padding:4px 10px;border-radius:6px;font-size:11px;font-weight:700;text-decoration:none;margin-left:6px;">'''
            f'<span class="mdi mdi-file-edit-outline" style="vertical-align:middle;"></span> {n} AMD</a>'
        ) if n else ''
        return format_html(
            '<a href="/evaluasi/{}/" style="background:#1e3a5f;color:#fff;padding:4px 12px;border-radius:6px;font-size:12px;text-decoration:none;font-weight:600;">'''
            '<span class="mdi mdi-chart-box-outline" style="vertical-align:middle;"></span> Buka</a>{}',
            obj.formulir.pk, format_html(amd_badge)
        )
    aksi.short_description = 'Aksi'

    def has_add_permission(self, request):
        return False

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        from django.contrib.auth import get_user_model
        from django.db.models import Q as _Q
        _U = get_user_model()

        # Semua user yang bisa jadi auditor (role utama ATAU peran_tambahan)
        qs_auditor = _U.objects.filter(
            is_active=True
        ).filter(
            _Q(role='AUDITOR') | _Q(peran_tambahan__contains=['AUDITOR'])
        )
        # Semua user yang bisa jadi PPC
        qs_ppc = _U.objects.filter(
            is_active=True
        ).filter(
            _Q(role='PPC') | _Q(peran_tambahan__contains=['PPC'])
        )

        if obj and obj.formulir:
            rl_qs = obj.formulir.ruang_lingkup_sni.all()
            if rl_qs.exists():
                from .models import KompetensiAuditor
                kompeten_rl = KompetensiAuditor.objects.filter(
                    _Q(pk__in=rl_qs.values_list('pk', flat=True)) | _Q(kode_standar='SEMUA')
                )
                qs_auditor = qs_auditor.filter(kompetensi__in=kompeten_rl).distinct()
                rl_names = ', '.join(rl_qs.values_list('nama', flat=True))
                help_txt = f'Auditor yang kompeten pada: {rl_names}.'
            else:
                standar_list = obj.formulir.daftar_standar_efektif
                qs_auditor = qs_auditor.filter(
                    kompetensi__kode_standar__in=standar_list + ['SEMUA']
                ).distinct()
                help_txt = 'Pilih lead auditor. Isi ruang lingkup SNI di formulir untuk filter otomatis.'
        else:
            help_txt = 'Menampilkan semua auditor aktif.'

        if form.base_fields.get('lead_auditor'):
            form.base_fields['lead_auditor'].queryset = qs_auditor
            form.base_fields['lead_auditor'].help_text = help_txt
        if form.base_fields.get('auditor'):
            form.base_fields['auditor'].queryset = qs_auditor
        if form.base_fields.get('petugas_sampel'):
            form.base_fields['petugas_sampel'].queryset = qs_ppc
        return form

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        # Validasi pasca-simpan: peringatan jika ada auditor tanpa kompetensi
        if obj.formulir:
            standar_list = obj.formulir.daftar_standar_efektif
            tidak_kompeten = []
            for au in list(obj.auditor.all()) + ([obj.lead_auditor] if obj.lead_auditor else []):
                punya = au.kompetensi.filter(kode_standar__in=standar_list + ['SEMUA']).exists()
                if not punya:
                    tidak_kompeten.append(au.get_full_name() or au.username)
            if tidak_kompeten:
                from django.contrib import messages as _msg
                _msg.warning(request,
                    'Peringatan: auditor berikut belum memiliki kompetensi yang sesuai — ' +
                    ', '.join(tidak_kompeten) + '. Harap perbarui data kompetensi.'
                )


# ==============================================================================
# PENILAIAN KINERJA AUDITOR
# ==============================================================================

from .models_penilaian import PenilaianKinerja


@admin.register(PenilaianKinerja)
class PenilaianKinerjaAdmin(UnfoldModelAdmin):
    list_display = ('nama_perusahaan', 'nama_auditor', 'nama_penilai', 'tanggal_penilaian', 'status_badge', 'aksi_cetak')
    list_filter = []
    search_fields = []
    readonly_fields = ('penugasan', 'sudah_diisi', 'dibuat_pada', 'diperbarui_pada',
                       'nilai_1', 'nilai_2', 'nilai_3', 'nilai_4',
                       'nilai_5', 'nilai_6', 'nilai_7', 'nilai_8',
                       'komentar', 'nama_penilai', 'tanggal_penilaian', 'link_cetak_pdf')

    fieldsets = (
        ('Informasi', {'fields': ('penugasan', 'sudah_diisi', 'tanggal_penilaian', 'nama_penilai', 'link_cetak_pdf')}),
        ('Penilaian', {'fields': ('nilai_1', 'nilai_2', 'nilai_3', 'nilai_4', 'nilai_5', 'nilai_6', 'nilai_7', 'nilai_8')}),
        ('Komentar', {'fields': ('komentar',)}),
        ('Metadata', {'fields': ('dibuat_pada', 'diperbarui_pada'), 'classes': ('collapse',)}),
    )

    def has_add_permission(self, request):
        return False

    def nama_perusahaan(self, obj):
        return obj.penugasan.formulir.nama_perusahaan
    nama_perusahaan.short_description = 'Perusahaan'

    def nama_auditor(self, obj):
        return obj.penugasan.daftar_auditor()
    nama_auditor.short_description = 'Auditor'

    def status_badge(self, obj):
        if obj.sudah_diisi:
            return format_html('<span style="background:#059669;color:#fff;padding:3px 12px;border-radius:20px;font-size:11px;font-weight:600;">✅ Sudah Diisi</span>')
        return format_html('<span style="background:#94a3b8;color:#fff;padding:3px 12px;border-radius:20px;font-size:11px;font-weight:600;">Belum Diisi</span>')
    status_badge.short_description = 'Status'

    def link_cetak_pdf(self, obj):
        if not obj.pk or not obj.sudah_diisi:
            return format_html('<span style="color:#94a3b8;">Belum diisi oleh pemohon</span>')
        return format_html(
            '<a href="/penilaian/{}/cetak/" target="_blank" style="display:inline-flex;align-items:center;gap:6px;'
            'background:#1e3a5f;color:#fff;padding:8px 18px;border-radius:8px;font-size:13px;'
            'text-decoration:none;font-weight:600;">🖨️ Cetak / Simpan PDF</a>',
            obj.penugasan.pk
        )
    link_cetak_pdf.short_description = 'Cetak PDF'

    def aksi_cetak(self, obj):
        if not obj.sudah_diisi:
            return '—'
        return format_html(
            '<a href="/penilaian/{}/cetak/" target="_blank" style="background:#1e3a5f;color:#fff;padding:4px 12px;border-radius:6px;font-size:12px;text-decoration:none;font-weight:600;">🖨️ Cetak PDF</a>',
            obj.penugasan.pk
        )
    aksi_cetak.short_description = 'Cetak'


# ==============================================================================
# HARI LIBUR NASIONAL
# ==============================================================================

from .models_hari_libur import HariLibur


@admin.register(HariLibur)
class HariLiburAdmin(UnfoldModelAdmin):
    list_display = ('tanggal', 'keterangan', 'hari')
    ordering = ('tanggal',)
    list_filter = []
    search_fields = []
    change_list_template = 'admin/core/harilibur/change_list.html'

    def hari(self, obj):
        HARI = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Minggu']
        return HARI[obj.tanggal.weekday()]
    hari.short_description = 'Hari'

    def get_urls(self):
        from django.urls import path as url_path
        urls = super().get_urls()
        custom = [
            url_path('import-libur/', self.admin_site.admin_view(self.import_libur_view), name='core_harilibur_import'),
        ]
        return custom + urls

    def import_libur_view(self, request):
        from django.shortcuts import redirect
        from django.contrib import messages
        from django.utils import timezone
        from .management.commands.import_hari_libur import HARI_LIBUR_DATA
        from .models_hari_libur import HariLibur
        from .utils_spm import invalidate_libur_cache

        tahun = int(request.POST.get('tahun', timezone.now().year))
        replace = request.POST.get('replace') == '1'
        data = HARI_LIBUR_DATA.get(tahun)

        if not data:
            messages.error(request, f'Data tahun {tahun} belum tersedia di sistem.')
            return redirect('admin:core_harilibur_changelist')

        if replace:
            deleted, _ = HariLibur.objects.filter(tanggal__year=tahun).delete()
            messages.info(request, f'{deleted} data lama tahun {tahun} dihapus.')

        dibuat = sum(
            1 for tgl, ket in data
            if HariLibur.objects.get_or_create(tanggal=tgl, defaults={'keterangan': ket})[1]
        )
        invalidate_libur_cache()
        messages.success(request, f'Berhasil import {dibuat} hari libur tahun {tahun}.')
        return redirect('admin:core_harilibur_changelist')


# ==============================================================================
# JEDA SPM
# ==============================================================================

from .models_jeda_spm import JedaSPM


@admin.register(JedaSPM)
class JedaSPMAdmin(UnfoldModelAdmin):
    list_display = ('formulir_nama', 'mulai_jeda', 'selesai_jeda', 'alasan_singkat', 'dijeda_oleh', 'status_jeda')
    list_filter = []
    search_fields = []
    readonly_fields = ('dijeda_oleh', 'dibuat_pada', 'resume_otomatis')

    def formulir_nama(self, obj):
        return obj.formulir.nama_perusahaan
    formulir_nama.short_description = 'Perusahaan'

    def alasan_singkat(self, obj):
        return obj.alasan[:60] + '...' if len(obj.alasan) > 60 else obj.alasan
    alasan_singkat.short_description = 'Alasan'

    def status_jeda(self, obj):
        if obj.aktif:
            return format_html('<span style="background:#f59e0b;color:#fff;padding:2px 10px;border-radius:20px;font-size:11px;font-weight:600;">⏸ Aktif</span>')
        return format_html('<span style="background:#d1fae5;color:#065f46;padding:2px 10px;border-radius:20px;font-size:11px;font-weight:600;">✓ Selesai</span>')
    status_jeda.short_description = 'Status'


# ==============================================================================
# TANDA TANGAN DIGITAL (BSrE)
# ==============================================================================

from .models_ttd import PermohonanTTD


@admin.register(PermohonanTTD)
class PermohonanTTDAdmin(UnfoldModelAdmin):
    list_display = ('__str__', 'status', 'dibuat_pada')

    def get_urls(self):
        from django.urls import path as url_path
        from django.http import HttpResponseRedirect
        urls = super().get_urls()
        custom = [
            url_path('', self.admin_site.admin_view(
                lambda request: HttpResponseRedirect('/ttd/')
            ), name='core_permohonanttd_changelist'),
        ]
        return custom + urls

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# ==============================================================================
# PROFIL PENANDATANGAN (Kepala Balai)
# ==============================================================================

from .models_penandatangan import ProfilPenandatangan


@admin.register(ProfilPenandatangan)
class ProfilPenandatanganAdmin(UnfoldModelAdmin):
    list_display = ('nama', 'nip', 'jabatan', 'nik_bsre', 'aktif')
    fieldsets = (
        ('Data Kepala Balai', {
            'fields': ('nama', 'nip', 'jabatan', 'aktif'),
        }),
        ('Konfigurasi BSrE', {
            'fields': ('nik_bsre', 'keterangan_ttd', 'link_qr'),
            'description': 'NIK harus sudah terdaftar di sistem BSrE. '
                           'Link QR akan di-encode dalam QR Code yang muncul di sertifikat.',
        }),
    )

    def save_model(self, request, obj, form, change):
        # Pastikan hanya satu yang aktif
        if obj.aktif:
            ProfilPenandatangan.objects.exclude(pk=obj.pk).update(aktif=False)
        super().save_model(request, obj, form, change)


# ─────────────────────────────────────────────────────────────────────────────
# KONFIGURASI SERVER SFTP (singleton)
# ─────────────────────────────────────────────────────────────────────────────
from .models_konfigurasi import KonfigurasiSFTP

@admin.register(KonfigurasiSFTP)
class KonfigurasiSFTPAdmin(PICBlockMixin, UnfoldModelAdmin):
    fieldsets = (
        ('Koneksi Server', {
            'fields': ('host', 'port', 'username', 'timeout'),
        }),
        ('Autentikasi', {
            'fields': ('password', 'private_key_path'),
            'description': 'Isi salah satu: Password atau Path Private Key.',
        }),
        ('Direktori Tujuan', {
            'fields': ('remote_dir',),
        }),
    )

    def has_add_permission(self, request):
        return not KonfigurasiSFTP.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        obj, _ = KonfigurasiSFTP.objects.get_or_create(pk=1, defaults={
            'host': '', 'port': 22, 'username': '', 'password': '',
            'remote_dir': '/home/bspji-node/sertifikat/', 'timeout': 15,
        })
        return self.change_view(request, str(obj.pk), extra_context=extra_context)


# ─────────────────────────────────────────────────────────────────────────────
# KONFIGURASI WA GATEWAY (singleton)
# ─────────────────────────────────────────────────────────────────────────────
from .models_wa import KonfigurasiWAGateway

NOTIF_PEMOHON_FIELDS = [
    'notif_permohonan_diterima', 'notif_permohonan_disetujui_ditolak', 'notif_sertifikat_terbit',
    'notif_invoice_tersedia', 'notif_pembayaran_dikonfirmasi', 'notif_pks_tersedia',
    'notif_audit_dijadwalkan', 'notif_tindakan_diverifikasi', 'notif_pengingat_bulanan',
]
NOTIF_PETUGAS_FIELDS = [
    'notif_pendaftaran_baru_pic', 'notif_penugasan_auditor', 'notif_bukti_tindakan_auditor',
]


def _notif_choices(field_names):
    return [(f, KonfigurasiWAGateway._meta.get_field(f).verbose_name) for f in field_names]


class NotifTableWidget(forms.CheckboxSelectMultiple):
    """Render pilihan event notifikasi WA sebagai tabel checklist yang rapi.

    Tabel otomatis meredup & terkunci saat toggle "Aktifkan Notifikasi WA" (id_aktif)
    dimatikan — murni efek visual, checkbox tetap terkirim apa adanya saat disimpan.
    """

    def render(self, name, value, attrs=None, renderer=None):
        value = [str(v) for v in (value or [])]
        rows = []
        for val, label in self.choices:
            cb_id = f'id_{name}_{val}'
            checked = 'checked' if str(val) in value else ''
            rows.append(
                f'<tr style="border-bottom:1px solid #e2e8f0;">'
                f'<td style="padding:10px 14px;font-size:13px;color:#334155;">'
                f'<label for="{cb_id}" style="cursor:pointer;">{label}</label></td>'
                f'<td style="padding:10px 14px;text-align:center;width:90px;">'
                f'<input type="checkbox" name="{name}" value="{val}" id="{cb_id}" {checked} '
                f'class="wa-notif-checkbox" style="width:16px;height:16px;cursor:pointer;">'
                f'</td></tr>'
            )
        html = (
            '<div class="wa-notif-wrap" style="transition:opacity .15s ease;">'
            '<table style="width:100%;max-width:640px;border-collapse:collapse;'
            'border:1px solid #e2e8f0;border-radius:8px;overflow:hidden;">'
            '<thead><tr style="background:#f8fafc;">'
            '<th style="text-align:left;padding:10px 14px;font-size:12px;color:#64748b;'
            'text-transform:uppercase;letter-spacing:.03em;">Event</th>'
            '<th style="text-align:center;padding:10px 14px;font-size:12px;color:#64748b;'
            'text-transform:uppercase;letter-spacing:.03em;width:90px;">Kirim WA</th>'
            '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table></div>'
            '<script>(function(){'
            'if(document.body.dataset.waNotifBound)return;'
            'document.body.dataset.waNotifBound="1";'
            'function apply(){'
            'var m=document.getElementById("id_aktif");if(!m)return;'
            'var on=m.checked;'
            'document.querySelectorAll(".wa-notif-wrap").forEach(function(w){'
            'w.style.opacity=on?"1":"0.4";'
            'w.style.pointerEvents=on?"auto":"none";'
            '});'
            '}'
            'document.addEventListener("DOMContentLoaded",function(){'
            'var m=document.getElementById("id_aktif");'
            'if(m){m.addEventListener("change",apply);apply();}'
            '});'
            '})();</script>'
        )
        return mark_safe(html)


class KonfigurasiWAGatewayForm(forms.ModelForm):
    notif_pemohon = forms.MultipleChoiceField(
        required=False, label='Notifikasi ke Pemohon',
        choices=_notif_choices(NOTIF_PEMOHON_FIELDS),
        widget=NotifTableWidget,
    )
    notif_petugas = forms.MultipleChoiceField(
        required=False, label='Notifikasi ke Auditor / PIC',
        choices=_notif_choices(NOTIF_PETUGAS_FIELDS),
        widget=NotifTableWidget,
    )

    class Meta:
        model = KonfigurasiWAGateway
        exclude = NOTIF_PEMOHON_FIELDS + NOTIF_PETUGAS_FIELDS

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['notif_pemohon'].initial = [f for f in NOTIF_PEMOHON_FIELDS if getattr(self.instance, f)]
            self.fields['notif_petugas'].initial = [f for f in NOTIF_PETUGAS_FIELDS if getattr(self.instance, f)]

    def save(self, commit=True):
        instance = super().save(commit=False)
        dipilih_pemohon = set(self.cleaned_data.get('notif_pemohon') or [])
        dipilih_petugas = set(self.cleaned_data.get('notif_petugas') or [])
        for f in NOTIF_PEMOHON_FIELDS:
            setattr(instance, f, f in dipilih_pemohon)
        for f in NOTIF_PETUGAS_FIELDS:
            setattr(instance, f, f in dipilih_petugas)
        if commit:
            instance.save()
        return instance


@admin.register(KonfigurasiWAGateway)
class KonfigurasiWAGatewayAdmin(PICBlockMixin, UnfoldModelAdmin):
    form = KonfigurasiWAGatewayForm
    fieldsets = (
        ('Koneksi Gateway', {
            'fields': ('api_url', 'api_key', 'token_pengirim'),
            'description': 'Isi API Key dan nomor WA pengirim yang terhubung di gateway.',
        }),
        ('Status', {
            'fields': ('aktif',),
        }),
        ('Notifikasi ke Pemohon', {
            'fields': ('notif_pemohon',),
            'description': 'Centang event yang perlu mengirim notifikasi WA ke pemohon. Hanya berlaku jika "Aktifkan Notifikasi WA" di atas menyala.',
        }),
        ('Notifikasi ke Auditor / PIC', {
            'fields': ('notif_petugas',),
        }),
    )

    def has_add_permission(self, request):
        return not KonfigurasiWAGateway.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        obj, _ = KonfigurasiWAGateway.objects.get_or_create(pk=1, defaults={
            'api_url': 'http://36.91.220.133:3000',
            'token_pengirim': '',
            'aktif': False,
        })
        return self.change_view(request, str(obj.pk), extra_context=extra_context)


# ─────────────────────────────────────────────────────────────────────────────
# KONFIGURASI MENU PER ROLE
# ─────────────────────────────────────────────────────────────────────────────
from .models_menu import KonfigurasiMenuRole

@admin.register(KonfigurasiMenuRole)
class KonfigurasiMenuRoleAdmin(UnfoldModelAdmin):
    list_display = (
        'get_role_display',
        'menu_dashboard', 'menu_formulir', 'menu_kaji_ulang',
        'menu_audit_lapangan', 'menu_tindakan_perbaikan', 'menu_evaluasi_audit',
        'menu_pengguna', 'menu_setting_sftp', 'menu_setting_notifikasi',
    )
    list_display_links = ('get_role_display',)

    fieldsets = (
        ('Role', {
            'fields': ('role',),
        }),
        ('Menu Permohonan', {
            'fields': (
                'menu_dashboard',
                'menu_formulir',
                'menu_kaji_ulang',
                'menu_audit_lapangan',
                'menu_tindakan_perbaikan',
                'menu_evaluasi_audit',
            ),
        }),
        ('Menu Pengaturan Sistem', {
            'fields': (
                'menu_pengguna',
                'menu_setting_sftp',
                'menu_setting_notifikasi',
            ),
        }),
    )

    def get_role_display(self, obj):
        return obj.get_role_display()
    get_role_display.short_description = 'Role'

    def has_delete_permission(self, request, obj=None):
        return False


# ==============================================================================
# AMANDEMEN SERTIFIKAT
# ==============================================================================

from .models_ttd import AmandemenSertifikat



@admin.register(AmandemenSertifikat)
class AmandemenSertifikatAdmin(UnfoldModelAdmin):
    list_display = ('formulir_nama', 'nomor_amandemen', 'tanggal', 'ada_file', 'dibuat_oleh', 'dibuat_pada')
    list_filter = []
    search_fields = []
    readonly_fields = ('nomor_amandemen', 'dibuat_oleh', 'dibuat_pada', 'teks_preview')
    fields = (
        'formulir', 'nomor_amandemen', 'tanggal', 'alasan',
        'file_sertifikat', 'catatan', 'teks_preview',
        'dibuat_oleh', 'dibuat_pada',
    )

    def formulir_nama(self, obj):
        return obj.formulir.nama_perusahaan
    formulir_nama.short_description = 'Perusahaan'

    def ada_file(self, obj):
        if obj.file_sertifikat:
            return format_html(
                '<a href="{}" target="_blank" style="color:#1d4ed8;font-weight:600;">'
                '<span class="mdi mdi-file-pdf-box" style="font-size:16px;vertical-align:middle;"></span> Lihat</a>',
                obj.file_sertifikat.url
            )
        return format_html('<span style="color:#94a3b8;">Belum diupload</span>')
    ada_file.short_description = 'File Amandemen'

    def teks_preview(self, obj):
        if not obj.pk:
            return '— Simpan dulu untuk melihat teks amandemen —'
        teks = obj.teks_sertifikat()
        return format_html(
            '<div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:14px 16px;'
            'font-family:monospace;font-size:12px;white-space:pre-wrap;color:#1e293b;line-height:1.7;">'
            '{}</div>'
            '<p style="font-size:11px;color:#64748b;margin-top:6px;">'
            '<span class="mdi mdi-information-outline" style="vertical-align:middle;"></span> '
            'Salin teks ini ke dalam dokumen sertifikat sebelum dicetak dan ditandatangani.</p>',
            teks
        )
    teks_preview.short_description = 'Teks Amandemen (untuk sertifikat)'

    def save_model(self, request, obj, form, change):
        if not obj.pk:
            obj.dibuat_oleh = request.user
        super().save_model(request, obj, form, change)

    def has_delete_permission(self, request, obj=None):
        return request.user.role in {'ADMIN', 'MO'}
