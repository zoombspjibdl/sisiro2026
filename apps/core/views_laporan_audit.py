from datetime import date
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.contrib import admin as django_admin
from django.contrib import messages
from django.http import HttpResponseForbidden
from django.views.decorators.cache import never_cache

from .models_audit import PenugasanAudit
from .models_laporan_audit import (
    LaporanAuditLengkap, LaporanRingkasan, LaporanAuditKecukupan, TemuanKecukupan,
    LaporanAuditKecukupanISO, ItemAuditKecukupanISO, ISO9001_KECUKUPAN_DATA,
)
from .views_auditor import is_auditor_of


def _is_lead(user, penugasan):
    return bool(penugasan.lead_auditor_id and penugasan.lead_auditor_id == user.pk)


def _is_mo_or_admin(user):
    role = getattr(user, 'role', None)
    return role in ('MO', 'ADMIN') or user.is_superuser


def _check_access(user, penugasan):
    """Return HttpResponseForbidden jika user tidak punya akses, else None.
    Lead auditor penugasan ini SELALU boleh akses, apapun isi field role utamanya
    (ia bisa jadi lead lewat peran_tambahan, bukan cuma role='AUDITOR').
    """
    if _is_lead(user, penugasan) or _is_mo_or_admin(user):
        return None
    role = getattr(user, 'role', None)
    if role == 'AUDITOR' and not is_auditor_of(user, penugasan):
        return HttpResponseForbidden('Anda tidak ditugaskan pada penugasan ini.')
    if role not in ('ADMIN', 'AUDITOR', 'MO', None) and not user.is_superuser:
        return HttpResponseForbidden('Akses ditolak.')
    return None


def _boleh_edit_isi(user, penugasan):
    role = getattr(user, 'role', None)
    return _is_lead(user, penugasan) or role == 'ADMIN' or user.is_superuser


def _get_active_checklist(penugasan):
    """Ambil checklist audit yang SEDANG AKTIF untuk penugasan ini, HANYA
    berdasarkan checklist_dipilih (pilihan MO) -- tidak menebak dari Standar
    Sertifikasi formulir dan tidak jatuh ke checklist tipe lain yang kebetulan
    pernah terbentuk. Jika MO belum memilih, kembalikan None.
    Ketiga tipe (ISO 9001 / HACCP / ISO 22000) punya field item
    (id_klausul, klausul, kriteria, panduan, hasil, temuan_objektif) yang
    sama sehingga bisa dipakai bergantian oleh template laporan."""
    tipe_ke_attr = {'iso': 'checklist_iso', 'haccp': 'checklist_haccp', 'iso22000': 'checklist_iso22000'}

    if not penugasan.checklist_dipilih:
        return None

    for tipe in penugasan.checklist_dipilih:
        attr = tipe_ke_attr.get(tipe)
        if not attr:
            continue
        try:
            checklist = getattr(penugasan, attr)
        except Exception:
            continue
        if checklist is not None:
            return checklist
    return None
    return None


def _checklist_items_for(penugasan):
    checklist = _get_active_checklist(penugasan)
    if checklist is None:
        return []
    return list(checklist.items.exclude(hasil='').order_by('urutan'))


@never_cache
@staff_member_required
def laporan_audit_view(request, penugasan_pk):
    penugasan = get_object_or_404(PenugasanAudit, pk=penugasan_pk)
    err = _check_access(request.user, penugasan)
    if err:
        return err

    laporan, _ = LaporanAuditLengkap.objects.get_or_create(penugasan=penugasan)

    is_mo = _is_mo_or_admin(request.user)
    boleh_edit_isi = _boleh_edit_isi(request.user, penugasan)

    if request.method == 'POST':
        aksi = request.POST.get('aksi')
        if aksi == 'setujui':
            if not is_mo:
                return HttpResponseForbidden('Akses ditolak.')
            laporan.disetujui_oleh = request.user
            laporan.tanggal_disetujui = date.today()
            laporan.save()
            messages.success(request, 'Laporan audit disetujui.')
            return redirect('laporan_audit_cetak', penugasan_pk=penugasan_pk)
        else:
            if not boleh_edit_isi:
                return HttpResponseForbidden('Akses ditolak.')
            laporan.hasil_audit_sebelumnya = request.POST.get('hasil_audit_sebelumnya', '')
            laporan.perubahan_signifikan = request.POST.get('perubahan_signifikan', '')
            laporan.penggunaan_tanda_sertifikasi = request.POST.get('penggunaan_tanda_sertifikasi', '')
            laporan.saran_tim_selanjutnya = request.POST.get('saran_tim_selanjutnya', '')
            laporan.rekomendasi = request.POST.get('rekomendasi', '')
            if not laporan.dibuat_oleh_id:
                laporan.dibuat_oleh = request.user
                laporan.tanggal_dibuat = date.today()
            laporan.save()
            messages.success(request, 'Laporan audit berhasil disimpan.')
            return redirect('laporan_audit_view', penugasan_pk=penugasan_pk)

    nama_lead_auditor = '-'
    if penugasan.lead_auditor:
        nama_lead_auditor = penugasan.lead_auditor.get_full_name() or penugasan.lead_auditor.username

    ctx = django_admin.site.each_context(request)
    return TemplateResponse(request, 'admin/core/laporan_audit_form.html', {
        **ctx,
        'title': f'Laporan Lengkap Hasil Audit — {penugasan.formulir.nama_perusahaan}',
        'penugasan': penugasan,
        'laporan': laporan,
        'checklist_items': _checklist_items_for(penugasan),
        'boleh_edit_isi': boleh_edit_isi,
        'is_mo': is_mo,
        'nama_lead_auditor': nama_lead_auditor,
    })


@never_cache
@staff_member_required
def laporan_audit_cetak(request, penugasan_pk):
    penugasan = get_object_or_404(PenugasanAudit, pk=penugasan_pk)
    err = _check_access(request.user, penugasan)
    if err:
        return err

    laporan = get_object_or_404(LaporanAuditLengkap, penugasan=penugasan)
    formulir = penugasan.formulir

    logo_url = None
    try:
        from .models import ProfilLembaga
        profil = ProfilLembaga.objects.first()
        if profil and profil.logo:
            logo_url = profil.logo.url
    except Exception:
        pass

    ruang_lingkup_list = list(formulir.ruang_lingkup_sni.values_list('nama', flat=True))

    def _nama_user(u):
        if not u:
            return '-'
        return u.get_full_name() or u.username

    anggota_list = [
        _nama_user(a) for a in penugasan.auditor.all()
        if not penugasan.lead_auditor_id or a.pk != penugasan.lead_auditor_id
    ]

    return TemplateResponse(request, 'admin/core/laporan_audit_cetak.html', {
        'penugasan': penugasan,
        'formulir': formulir,
        'laporan': laporan,
        'checklist_items': _checklist_items_for(penugasan),
        'ruang_lingkup_list': ruang_lingkup_list,
        'logo_url': logo_url,
        'nama_lead_auditor': _nama_user(penugasan.lead_auditor),
        'nama_anggota_list': anggota_list,
        'nama_ppc': _nama_user(penugasan.petugas_sampel),
        'nama_dibuat_oleh': _nama_user(laporan.dibuat_oleh) if laporan.dibuat_oleh else _nama_user(penugasan.lead_auditor),
        'nama_disetujui_oleh': _nama_user(laporan.disetujui_oleh),
        'telepon_display': formulir.telepon_kantor or formulir.telepon_pabrik or '-',
        'penanggung_jawab_display': formulir.penanggung_jawab_mutu or formulir.nama_pemohon or '-',
    })


def _checklist_stats_kategori(penugasan):
    checklist = _get_active_checklist(penugasan)
    if checklist is None:
        return {'major': 0, 'minor': 0, 'observasi': 0}
    items = checklist.items.all()
    return {
        'major': items.filter(hasil__icontains='MAJOR').count(),
        'minor': items.filter(hasil__icontains='MINOR').count(),
        'observasi': items.filter(hasil__icontains='OBSERVASI').count(),
    }


def _detail_ketidaksesuaian(penugasan):
    from datetime import timedelta
    checklist = _get_active_checklist(penugasan)
    if checklist is None:
        return []
    items = list(
        checklist.items
        .exclude(hasil='').exclude(hasil='CONFORM').exclude(hasil='NA')
        .order_by('urutan')
    )
    hasil_list = []
    for item in items:
        due = None
        if penugasan.tanggal_audit:
            if 'MAJOR' in item.hasil:
                due = penugasan.tanggal_audit + timedelta(days=90)
            elif 'MINOR' in item.hasil or 'OBSERVASI' in item.hasil:
                due = penugasan.tanggal_audit + timedelta(days=30)
        hasil_list.append({'item': item, 'due': due})
    return hasil_list


@never_cache
@staff_member_required
def laporan_ringkasan_view(request, penugasan_pk):
    penugasan = get_object_or_404(PenugasanAudit, pk=penugasan_pk)
    err = _check_access(request.user, penugasan)
    if err:
        return err

    laporan, _ = LaporanRingkasan.objects.get_or_create(penugasan=penugasan)
    boleh_edit_isi = _boleh_edit_isi(request.user, penugasan)

    if request.method == 'POST':
        if not boleh_edit_isi:
            return HttpResponseForbidden('Akses ditolak.')
        laporan.kekuatan_kelemahan = request.POST.get('kekuatan_kelemahan', '')
        laporan.komitmen_manajemen = request.POST.get('komitmen_manajemen', '')
        laporan.audit_internal_tinjauan = request.POST.get('audit_internal_tinjauan', '')
        laporan.rekomendasi = request.POST.get('rekomendasi', '')
        laporan.nama_wakil_perusahaan = request.POST.get('nama_wakil_perusahaan', '')
        laporan.jabatan_wakil_perusahaan = request.POST.get('jabatan_wakil_perusahaan', '')
        if not laporan.dibuat_oleh_id:
            laporan.dibuat_oleh = request.user
            laporan.tanggal_dibuat = date.today()
        laporan.save()
        messages.success(request, 'Laporan ringkasan berhasil disimpan.')
        return redirect('laporan_ringkasan_view', penugasan_pk=penugasan_pk)

    nama_lead_auditor = '-'
    if penugasan.lead_auditor:
        nama_lead_auditor = penugasan.lead_auditor.get_full_name() or penugasan.lead_auditor.username

    ctx = django_admin.site.each_context(request)
    return TemplateResponse(request, 'admin/core/laporan_ringkasan_form.html', {
        **ctx,
        'title': f'Laporan Ringkasan — {penugasan.formulir.nama_perusahaan}',
        'penugasan': penugasan,
        'laporan': laporan,
        'boleh_edit_isi': boleh_edit_isi,
        'nama_lead_auditor': nama_lead_auditor,
        'stats': _checklist_stats_kategori(penugasan),
    })


@never_cache
@staff_member_required
def laporan_ringkasan_cetak(request, penugasan_pk):
    penugasan = get_object_or_404(PenugasanAudit, pk=penugasan_pk)
    err = _check_access(request.user, penugasan)
    if err:
        return err

    laporan = get_object_or_404(LaporanRingkasan, penugasan=penugasan)
    formulir = penugasan.formulir

    def _nama_user(u):
        if not u:
            return '-'
        return u.get_full_name() or u.username

    anggota_list = [
        _nama_user(a) for a in penugasan.auditor.all()
        if not penugasan.lead_auditor_id or a.pk != penugasan.lead_auditor_id
    ]

    ruang_lingkup_list = list(formulir.ruang_lingkup_sni.values_list('nama', flat=True))
    standar = formulir.daftar_standar_efektif

    return TemplateResponse(request, 'admin/core/laporan_ringkasan_cetak.html', {
        'penugasan': penugasan,
        'formulir': formulir,
        'laporan': laporan,
        'ruang_lingkup_list': ruang_lingkup_list,
        'nama_lead_auditor': _nama_user(penugasan.lead_auditor),
        'nama_anggota_list': anggota_list,
        'nama_ppc': _nama_user(penugasan.petugas_sampel),
        'nama_dibuat_oleh': _nama_user(laporan.dibuat_oleh) if laporan.dibuat_oleh else _nama_user(penugasan.lead_auditor),
        'stats': _checklist_stats_kategori(penugasan),
        'detail_list': _detail_ketidaksesuaian(penugasan),
        'skema_produk': 'PRODUK_SNI' in standar,
        'skema_smm': 'ISO9001' in standar,
        'skema_haccp': 'HACCP' in standar,
    })


def _skema_penugasan(penugasan):
    return list(penugasan.checklist_dipilih or [])


@never_cache
@staff_member_required
def audit_kecukupan_view(request, penugasan_pk):
    """Dispatcher: form Audit Kecukupan berbeda per skema (mirip checklist_view).
    HACCP -> FR.MS-SS.26-2 (naratif 9 poin). ISO 9001 -> FR.MS-SS.26-1 (checklist klausul)."""
    penugasan = get_object_or_404(PenugasanAudit, pk=penugasan_pk)
    err = _check_access(request.user, penugasan)
    if err:
        return err

    skema = _skema_penugasan(penugasan)
    if 'iso' in skema:
        return _audit_kecukupan_iso_view(request, penugasan)
    if 'haccp' in skema:
        return _audit_kecukupan_haccp_view(request, penugasan)

    ctx = django_admin.site.each_context(request)
    return TemplateResponse(request, 'admin/core/audit_kecukupan_belum_didukung.html', {
        **ctx,
        'title': f'Audit Kecukupan — {penugasan.formulir.nama_perusahaan}',
        'penugasan': penugasan,
    })


@never_cache
@staff_member_required
def audit_kecukupan_cetak(request, penugasan_pk):
    penugasan = get_object_or_404(PenugasanAudit, pk=penugasan_pk)
    err = _check_access(request.user, penugasan)
    if err:
        return err

    skema = _skema_penugasan(penugasan)
    if 'iso' in skema:
        return _audit_kecukupan_iso_cetak(request, penugasan)
    return _audit_kecukupan_haccp_cetak(request, penugasan)


def _audit_kecukupan_haccp_view(request, penugasan):
    penugasan_pk = penugasan.pk
    laporan, _ = LaporanAuditKecukupan.objects.get_or_create(penugasan=penugasan)

    is_mo = _is_mo_or_admin(request.user)
    boleh_edit_isi = _boleh_edit_isi(request.user, penugasan)

    if request.method == 'POST':
        aksi = request.POST.get('aksi')
        if aksi == 'setujui':
            if not is_mo:
                return HttpResponseForbidden('Akses ditolak.')
            laporan.disetujui_oleh = request.user
            laporan.tanggal_disetujui = date.today()
            laporan.save()
            messages.success(request, 'Laporan audit kecukupan disetujui.')
            return redirect('audit_kecukupan_cetak', penugasan_pk=penugasan_pk)
        else:
            if not boleh_edit_isi:
                return HttpResponseForbidden('Akses ditolak.')
            laporan.kategori_pangan = request.POST.get('kategori_pangan', '')
            laporan.metode_audit = request.POST.get('metode_audit', '')
            laporan.supervisor = request.POST.get('supervisor', '')
            laporan.dokumentasi = request.POST.get('dokumentasi', '')
            laporan.lokasi_kondisi_spesifik = request.POST.get('lokasi_kondisi_spesifik', '')
            laporan.pemahaman_persyaratan = request.POST.get('pemahaman_persyaratan', '')
            laporan.ruang_lingkup_deskripsi = request.POST.get('ruang_lingkup_deskripsi', '')
            laporan.alokasi_sumber_daya = request.POST.get('alokasi_sumber_daya', '')
            laporan.kesesuaian_analisis_bahaya = request.POST.get('kesesuaian_analisis_bahaya', '')
            laporan.kondisi_tim_keamanan_pangan = request.POST.get('kondisi_tim_keamanan_pangan', '')
            laporan.evaluasi_audit_internal = request.POST.get('evaluasi_audit_internal', '')
            laporan.fokus_audit_tahap2 = request.POST.get('fokus_audit_tahap2', '')
            laporan.kesimpulan = request.POST.get('kesimpulan', '')

            for field in ('jumlah_mayor', 'jumlah_minor', 'jumlah_observasi'):
                try:
                    setattr(laporan, field, max(0, int(request.POST.get(field) or 0)))
                except ValueError:
                    setattr(laporan, field, 0)

            if not laporan.dibuat_oleh_id:
                laporan.dibuat_oleh = request.user
                laporan.tanggal_dibuat = date.today()
            laporan.save()

            # Rincian ketidaksesuaian: baris dikirim sbg 2 array paralel dari tabel dinamis di form
            laporan.temuan_list.all().delete()
            elemen_list = request.POST.getlist('temuan_elemen[]')
            kategori_list = request.POST.getlist('temuan_kategori[]')
            urutan = 0
            for elemen, kategori in zip(elemen_list, kategori_list):
                elemen = elemen.strip()
                if not elemen and not kategori:
                    continue
                urutan += 1
                TemuanKecukupan.objects.create(laporan=laporan, urutan=urutan, elemen_klausul=elemen, kategori=kategori)

            messages.success(request, 'Laporan audit kecukupan berhasil disimpan.')
            return redirect('audit_kecukupan_view', penugasan_pk=penugasan_pk)

    nama_lead_auditor = '-'
    if penugasan.lead_auditor:
        nama_lead_auditor = penugasan.lead_auditor.get_full_name() or penugasan.lead_auditor.username

    ctx = django_admin.site.each_context(request)
    return TemplateResponse(request, 'admin/core/audit_kecukupan_form.html', {
        **ctx,
        'title': f'Audit Kecukupan HACCP — {penugasan.formulir.nama_perusahaan}',
        'penugasan': penugasan,
        'laporan': laporan,
        'temuan_list': laporan.temuan_list.all(),
        'boleh_edit_isi': boleh_edit_isi,
        'is_mo': is_mo,
        'nama_lead_auditor': nama_lead_auditor,
    })


def _audit_kecukupan_haccp_cetak(request, penugasan):
    laporan = get_object_or_404(LaporanAuditKecukupan, penugasan=penugasan)
    formulir = penugasan.formulir

    ruang_lingkup_list = list(formulir.ruang_lingkup_sni.values_list('nama', flat=True))

    def _nama_user(u):
        if not u:
            return '-'
        return u.get_full_name() or u.username

    anggota_list = [
        _nama_user(a) for a in penugasan.auditor.all()
        if not penugasan.lead_auditor_id or a.pk != penugasan.lead_auditor_id
    ]

    return TemplateResponse(request, 'admin/core/audit_kecukupan_cetak.html', {
        'penugasan': penugasan,
        'formulir': formulir,
        'laporan': laporan,
        'temuan_list': laporan.temuan_list.all(),
        'ruang_lingkup_list': ruang_lingkup_list,
        'nama_lead_auditor': _nama_user(penugasan.lead_auditor),
        'nama_anggota_list': anggota_list,
        'nama_dibuat_oleh': _nama_user(laporan.dibuat_oleh) if laporan.dibuat_oleh else _nama_user(penugasan.lead_auditor),
        'nama_disetujui_oleh': _nama_user(laporan.disetujui_oleh),
    })


def _buat_item_iso_default(laporan):
    urutan = 0
    for bagian_data in ISO9001_KECUKUPAN_DATA:
        for nama, wajib in bagian_data['items']:
            urutan += 1
            ItemAuditKecukupanISO.objects.create(
                laporan=laporan, urutan=urutan, bagian=bagian_data['bagian'],
                nama_persyaratan=nama, wajib=wajib,
            )


def _audit_kecukupan_iso_view(request, penugasan):
    penugasan_pk = penugasan.pk
    laporan, created = LaporanAuditKecukupanISO.objects.get_or_create(penugasan=penugasan)
    if created:
        _buat_item_iso_default(laporan)

    is_mo = _is_mo_or_admin(request.user)
    boleh_edit_isi = _boleh_edit_isi(request.user, penugasan)

    if request.method == 'POST':
        aksi = request.POST.get('aksi')
        if aksi == 'setujui':
            if not is_mo:
                return HttpResponseForbidden('Akses ditolak.')
            laporan.disetujui_oleh = request.user
            laporan.tanggal_disetujui = date.today()
            laporan.save()
            messages.success(request, 'Laporan audit kecukupan disetujui.')
            return redirect('audit_kecukupan_cetak', penugasan_pk=penugasan_pk)
        else:
            if not boleh_edit_isi:
                return HttpResponseForbidden('Akses ditolak.')
            laporan.kesimpulan = request.POST.get('kesimpulan', '')
            laporan.catatan = request.POST.get('catatan', '')
            laporan.nama_kepala = request.POST.get('nama_kepala', '')
            tanggal_kepala_raw = request.POST.get('tanggal_kepala', '')
            laporan.tanggal_kepala = tanggal_kepala_raw or None
            if not laporan.dibuat_oleh_id:
                laporan.dibuat_oleh = request.user
                laporan.tanggal_dibuat = date.today()
            laporan.save()

            for item in laporan.item_list.all():
                item.status_pemeriksaan = request.POST.get(f'status_{item.pk}', '')
                item.keterangan = request.POST.get(f'keterangan_{item.pk}', '')
                item.save(update_fields=['status_pemeriksaan', 'keterangan'])

            messages.success(request, 'Laporan audit kecukupan berhasil disimpan.')
            return redirect('audit_kecukupan_view', penugasan_pk=penugasan_pk)

    nama_lead_auditor = '-'
    if penugasan.lead_auditor:
        nama_lead_auditor = penugasan.lead_auditor.get_full_name() or penugasan.lead_auditor.username

    # Kelompokkan item per bagian utk render tabel
    bagian_map = {}
    for item in laporan.item_list.all():
        bagian_map.setdefault(item.bagian, []).append(item)

    ctx = django_admin.site.each_context(request)
    return TemplateResponse(request, 'admin/core/audit_kecukupan_iso_form.html', {
        **ctx,
        'title': f'Kecukupan Dokumen ISO 9001 — {penugasan.formulir.nama_perusahaan}',
        'penugasan': penugasan,
        'laporan': laporan,
        'bagian_map': bagian_map,
        'boleh_edit_isi': boleh_edit_isi,
        'is_mo': is_mo,
        'nama_lead_auditor': nama_lead_auditor,
    })


def _audit_kecukupan_iso_cetak(request, penugasan):
    laporan = get_object_or_404(LaporanAuditKecukupanISO, penugasan=penugasan)
    formulir = penugasan.formulir

    ruang_lingkup_list = list(formulir.ruang_lingkup_sni.values_list('nama', flat=True))

    def _nama_user(u):
        if not u:
            return '-'
        return u.get_full_name() or u.username

    bagian_map = {}
    for item in laporan.item_list.all():
        bagian_map.setdefault(item.bagian, []).append(item)

    return TemplateResponse(request, 'admin/core/audit_kecukupan_iso_cetak.html', {
        'penugasan': penugasan,
        'formulir': formulir,
        'laporan': laporan,
        'bagian_map': bagian_map,
        'ruang_lingkup_list': ruang_lingkup_list,
        'nama_lead_auditor': _nama_user(penugasan.lead_auditor),
        'nama_dibuat_oleh': _nama_user(laporan.dibuat_oleh) if laporan.dibuat_oleh else _nama_user(penugasan.lead_auditor),
        'nama_disetujui_oleh': _nama_user(laporan.disetujui_oleh),
    })


@never_cache
@staff_member_required
def audit_kecukupan_list(request):
    """Daftar semua Penugasan Audit beserta status Audit Kecukupan (Tahap 1)-nya.
    Ditempatkan di menu sidebar, sejajar/di bawah Kaji Ulang Permohonan, supaya admin/MO/PIC
    bisa langsung lompat ke form kecukupan perusahaan manapun tanpa harus buka Detail Penugasan dulu."""
    qs = PenugasanAudit.objects.select_related('formulir').order_by('-dibuat_pada')

    haccp_map = {l.penugasan_id: l for l in LaporanAuditKecukupan.objects.all()}
    iso_map = {l.penugasan_id: l for l in LaporanAuditKecukupanISO.objects.all()}

    rows = []
    for p in qs:
        skema = list(p.checklist_dipilih or [])
        laporan = None
        if 'iso' in skema:
            skema_label = 'ISO 9001'
            laporan = iso_map.get(p.pk)
            didukung = True
        elif 'haccp' in skema:
            skema_label = 'HACCP'
            laporan = haccp_map.get(p.pk)
            didukung = True
        else:
            skema_label = 'Belum ditentukan'
            didukung = False

        if not didukung:
            status = 'Skema Belum Ditentukan'
        elif laporan is None or not laporan.dibuat_oleh_id:
            status = 'Belum Diisi'
        elif laporan.disetujui_oleh_id:
            status = 'Disetujui'
        else:
            status = 'Sudah Diisi'

        rows.append({
            'penugasan': p,
            'formulir': p.formulir,
            'skema_label': skema_label,
            'status': status,
            'bisa_dibuka': didukung,
        })

    from django.core.paginator import Paginator
    paginator = Paginator(rows, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    ctx = django_admin.site.each_context(request)
    return TemplateResponse(request, 'admin/core/audit_kecukupan_list.html', {
        **ctx,
        'title': 'Audit Kecukupan',
        'page_obj': page_obj,
    })
