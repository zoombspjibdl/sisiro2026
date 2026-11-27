from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.contrib import messages
from django.utils import timezone

from .models_form import FormulirPermohonan
from .models_evaluasi import EvaluasiAudit


@staff_member_required
def cetak_sertifikat(request, formulir_pk):
    formulir = get_object_or_404(FormulirPermohonan, pk=formulir_pk)
    evaluasi = get_object_or_404(EvaluasiAudit, formulir=formulir)

    tanggal_terbit = formulir.tanggal_terbit_sertifikat or evaluasi.tanggal_evaluasi
    tanggal_berakhir = evaluasi.tanggal_berlaku_sampai
    if not tanggal_berakhir and tanggal_terbit:
        try:
            tanggal_berakhir = tanggal_terbit.replace(year=tanggal_terbit.year + 5)
        except ValueError:
            tanggal_berakhir = tanggal_terbit.replace(year=tanggal_terbit.year + 5, day=28)

    from .models_penandatangan import ProfilPenandatangan
    from .models_ttd import AmandemenSertifikat
    profil = ProfilPenandatangan.get_aktif()
    volume_produksi = formulir.volume_produksi.all()
    amandemen_list = list(formulir.amandemen_set.order_by('nomor_amandemen'))
    amandemen_terbaru = amandemen_list[-1] if amandemen_list else None

    return TemplateResponse(request, 'admin/core/sertifikat_produk.html', {
        'formulir': formulir,
        'evaluasi': evaluasi,
        'tanggal_terbit': tanggal_terbit,
        'tanggal_berakhir': tanggal_berakhir,
        'volume_produksi': volume_produksi,
        'profil': profil,
        'amandemen_list': amandemen_list,
        'amandemen_terbaru': amandemen_terbaru,
    })


@staff_member_required
def cetak_sertifikat_siinas(request, formulir_pk):
    formulir = get_object_or_404(FormulirPermohonan, pk=formulir_pk)
    evaluasi = get_object_or_404(EvaluasiAudit, formulir=formulir)

    tanggal_terbit = formulir.tanggal_terbit_sertifikat or evaluasi.tanggal_evaluasi
    tanggal_berakhir = evaluasi.tanggal_berlaku_sampai
    if not tanggal_berakhir and tanggal_terbit:
        try:
            tanggal_berakhir = tanggal_terbit.replace(year=tanggal_terbit.year + 5)
        except ValueError:
            tanggal_berakhir = tanggal_terbit.replace(year=tanggal_terbit.year + 5, day=28)

    from .models_penandatangan import ProfilPenandatangan
    profil = ProfilPenandatangan.get_aktif()
    volume_produksi = formulir.volume_produksi.all()

    return TemplateResponse(request, 'admin/core/sertifikat_siinas.html', {
        'formulir': formulir,
        'evaluasi': evaluasi,
        'tanggal_terbit': tanggal_terbit,
        'tanggal_berakhir': tanggal_berakhir,
        'volume_produksi': volume_produksi,
        'profil': profil,
    })


@staff_member_required
def evaluasi_list(request):
    """Daftar semua permohonan yang siap dievaluasi (status AUDIT atau TERBIT)."""
    formulir_list = FormulirPermohonan.objects.filter(
        status__in=['AUDIT', 'TERBIT', 'DISETUJUI']
    ).select_related('pemohon').prefetch_related(
        'penugasan_audit', 'evaluasi_audit'
    ).order_by('-dibuat_pada')

    from django.contrib import admin as django_admin
    ctx = django_admin.site.each_context(request)
    return TemplateResponse(request, 'admin/core/evaluasi_list.html', {
        **ctx,
        'title': 'Evaluasi Audit',
        'formulir_list': formulir_list,
        'opts': EvaluasiAudit._meta,
    })


@staff_member_required
def evaluasi_detail(request, formulir_pk):
    formulir = get_object_or_404(FormulirPermohonan, pk=formulir_pk)
    evaluasi, _ = EvaluasiAudit.objects.get_or_create(formulir=formulir)

    if request.method == 'POST':
        evaluasi.kesimpulan_evaluasi = request.POST.get('kesimpulan_evaluasi', '')
        evaluasi.rekomendasi = request.POST.get('rekomendasi', 'PENDING')
        evaluasi.nomor_sertifikat = request.POST.get('nomor_sertifikat', '')
        tgl = request.POST.get('tanggal_evaluasi', '')
        evaluasi.tanggal_evaluasi = tgl if tgl else None
        tgl_berakhir = request.POST.get('tanggal_berlaku_sampai', '')
        evaluasi.tanggal_berlaku_sampai = tgl_berakhir if tgl_berakhir else None
        evaluasi.dievaluasi_oleh = request.user
        evaluasi.nomor_rekomendasi = request.POST.get('nomor_rekomendasi', '')
        for i in range(1, 8):
            setattr(evaluasi, f'penilaian_{i}', request.POST.get(f'penilaian_{i}', ''))
        evaluasi.save()

        # Jika rekomendasi terbitkan, update status formulir
        if evaluasi.rekomendasi == 'TERBITKAN':
            formulir.status = FormulirPermohonan.StatusFormulir.TERBIT
            formulir.save()
            messages.success(request, f'Evaluasi disimpan. Status permohonan diubah ke Terbit Sertifikat.')
        else:
            messages.success(request, 'Evaluasi berhasil disimpan.')
        return redirect('evaluasi_detail', formulir_pk=formulir_pk)

    # Kumpulkan data timeline
    timeline = _build_timeline(formulir)

    # Ambil sertifikat uji produk jika ada
    sertifikat_uji = None
    try:
        sertifikat_uji = formulir.penugasan_audit.sertifikat_uji_produk or None
    except Exception:
        pass

    from django.contrib import admin as django_admin
    ctx = django_admin.site.each_context(request)
    return TemplateResponse(request, 'admin/core/evaluasi_detail.html', {
        **ctx,
        'title': f'Evaluasi — {formulir.nama_perusahaan}',
        'formulir': formulir,
        'evaluasi': evaluasi,
        'timeline': timeline,
        'sertifikat_uji': sertifikat_uji,
        'opts': EvaluasiAudit._meta,
    })


def _build_timeline(formulir):
    timeline = []

    # 1. Formulir diajukan
    timeline.append({
        'label': 'Formulir Diajukan',
        'icon': 'mdi-pencil-outline',
        'status': 'ok',
        'detail': formulir.dibuat_pada.strftime('%d %b %Y'),
    })

    # 2. Verifikasi dokumen
    if formulir.status not in ['DRAFT', 'DIAJUKAN']:
        timeline.append({
            'label': 'Verifikasi Dokumen',
            'icon': 'mdi-magnify',
            'status': 'ok',
            'detail': f'Status: {formulir.get_status_display()}',
        })
    else:
        timeline.append({'label': 'Verifikasi Dokumen', 'icon': 'mdi-magnify', 'status': 'pending', 'detail': 'Belum diverifikasi'})

    # 3. Pembayaran
    try:
        inv = formulir.invoice
        status_map = {'MENUNGGU': ('warning', 'Menunggu pembayaran'), 'DIBAYAR': ('warning', 'Menunggu konfirmasi'), 'DIKONFIRMASI': ('ok', 'Dikonfirmasi')}
        s, d = status_map.get(inv.status_bayar, ('pending', '—'))
        timeline.append({'label': 'Pembayaran Invoice', 'icon': 'mdi-credit-card-outline', 'status': s, 'detail': d})
    except Exception:
        timeline.append({'label': 'Pembayaran Invoice', 'icon': 'mdi-credit-card-outline', 'status': 'pending', 'detail': 'Invoice belum diterbitkan'})

    # 4. PKS
    try:
        pks = formulir.pks
        status_map = {'MENUNGGU_TTD': ('warning', 'Menunggu TTD pemohon'), 'DITANDATANGANI': ('warning', 'Menunggu konfirmasi'), 'SELESAI': ('ok', 'Selesai')}
        s, d = status_map.get(pks.status, ('pending', '—'))
        timeline.append({'label': 'Perjanjian Kerja Sama', 'icon': 'mdi-file-document-outline', 'status': s, 'detail': d})
    except Exception:
        timeline.append({'label': 'Perjanjian Kerja Sama', 'icon': 'mdi-file-document-outline', 'status': 'pending', 'detail': 'PKS belum diterbitkan'})

    # 5. Penugasan Audit
    try:
        audit = formulir.penugasan_audit
        status_map = {'DIJADWALKAN': ('warning', f'Dijadwalkan {audit.tanggal_audit.strftime("%d %b %Y")}'), 'BERLANGSUNG': ('warning', 'Sedang berlangsung'), 'SELESAI': ('ok', f'Selesai {audit.tanggal_audit.strftime("%d %b %Y")}'), 'DITUNDA': ('error', 'Ditunda')}
        s, d = status_map.get(audit.status, ('pending', '—'))
        timeline.append({'label': 'Penugasan Audit', 'icon': '🔎', 'status': s, 'detail': d})
    except Exception:
        timeline.append({'label': 'Penugasan Audit', 'icon': '🔎', 'status': 'pending', 'detail': 'Belum dijadwalkan'})

    # 6. Checklist Audit
    try:
        checklist = formulir.penugasan_audit.checklist_iso
        stats = checklist.hitung_statistik()
        temuan = stats['minor'] + stats['major'] + stats['observasi']
        s = 'ok' if temuan == 0 else 'warning'
        timeline.append({
            'label': 'Checklist Audit ISO 9001',
            'icon': 'mdi-clipboard-text-outline',
            'status': s,
            'detail': f'{stats["major"]} Major, {stats["minor"]} Minor, {stats["observasi"]} Observasi — {checklist.get_kesimpulan_display()}',
        })
    except Exception:
        timeline.append({'label': 'Checklist Audit ISO 9001', 'icon': 'mdi-clipboard-text-outline', 'status': 'pending', 'detail': 'Belum ada checklist'})

    # 7. Tindakan Perbaikan
    try:
        checklist = formulir.penugasan_audit.checklist_iso
        from .models_tindakan import TindakanPerbaikan
        temuan_items = checklist.items.filter(hasil__in=['MINOR', 'MAJOR', 'OBSERVASI'])
        total_temuan = temuan_items.count()
        if total_temuan == 0:
            timeline.append({'label': 'Tindakan Perbaikan', 'icon': 'mdi-wrench-outline', 'status': 'ok', 'detail': 'Tidak ada temuan'})
        else:
            diterima = TindakanPerbaikan.objects.filter(item__in=temuan_items, status='DITERIMA').count()
            diajukan = TindakanPerbaikan.objects.filter(item__in=temuan_items, status='DIAJUKAN').count()
            s = 'ok' if diterima == total_temuan else ('warning' if diajukan > 0 else 'error')
            timeline.append({
                'label': 'Tindakan Perbaikan',
                'icon': 'mdi-wrench-outline',
                'status': s,
                'detail': f'{diterima}/{total_temuan} temuan diterima, {diajukan} menunggu verifikasi',
            })
    except Exception:
        timeline.append({'label': 'Tindakan Perbaikan', 'icon': 'mdi-wrench-outline', 'status': 'pending', 'detail': 'Belum ada data'})

    # 8. Sertifikat Hasil Uji Produk
    try:
        audit = formulir.penugasan_audit
        if audit.sertifikat_uji_produk:
            timeline.append({
                'label': 'Sertifikat Hasil Uji Produk',
                'icon': 'mdi-trophy-outline',
                'status': 'ok',
                'detail': 'Sertifikat sudah diupload',
            })
        else:
            timeline.append({
                'label': 'Sertifikat Hasil Uji Produk',
                'icon': 'mdi-trophy-outline',
                'status': 'pending',
                'detail': 'Belum diupload',
            })
    except Exception:
        timeline.append({'label': 'Sertifikat Hasil Uji Produk', 'icon': 'mdi-trophy-outline', 'status': 'pending', 'detail': 'Belum ada data'})

    return timeline


@staff_member_required
def cetak_rekomendasi(request, formulir_pk):
    formulir = get_object_or_404(FormulirPermohonan, pk=formulir_pk)
    evaluasi = get_object_or_404(EvaluasiAudit, formulir=formulir)
    from .models_penandatangan import ProfilPenandatangan
    from .models_audit import PenugasanAudit
    profil = ProfilPenandatangan.get_aktif()
    penugasan = PenugasanAudit.objects.filter(formulir=formulir).order_by('-dibuat_pada').first()
    return TemplateResponse(request, 'admin/core/rekomendasi_cetak.html', {
        'formulir': formulir,
        'evaluasi': evaluasi,
        'profil': profil,
        'penugasan': penugasan,
    })
