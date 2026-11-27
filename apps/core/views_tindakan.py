from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone

from .models_audit import PenugasanAudit
from .models_checklist import ItemChecklistISO, ItemChecklistHACCP, ItemChecklistISO22000
from .models_tindakan import TindakanPerbaikan, HasilAuditUpload, RiwayatTindakanPerbaikan
from .models_form import FormulirPermohonan

_TIPE_KE_ATTR = {'iso': 'checklist_iso', 'haccp': 'checklist_haccp', 'iso22000': 'checklist_iso22000'}
_TIPE_KE_ITEM_FIELD = {'iso': 'item', 'haccp': 'item_haccp', 'iso22000': 'item_iso22000'}
_ITEM_MODEL_KE_TIPE = {ItemChecklistISO: 'iso', ItemChecklistHACCP: 'haccp', ItemChecklistISO22000: 'iso22000'}


def _get_active_checklist_and_tipe(penugasan):
    """Ambil checklist yang sedang aktif (sesuai checklist_dipilih oleh MO) beserta
    tipenya ('iso'/'haccp'/'iso22000'). Mengembalikan (None, None) jika belum dipilih."""
    for tipe in (penugasan.checklist_dipilih or []):
        attr = _TIPE_KE_ATTR.get(tipe)
        if not attr:
            continue
        try:
            checklist = getattr(penugasan, attr)
        except Exception:
            continue
        if checklist is not None:
            return checklist, tipe
    return None, None


@never_cache
@login_required
def tindakan_perbaikan_view(request, penugasan_pk):
    penugasan = get_object_or_404(PenugasanAudit, pk=penugasan_pk)
    formulir = penugasan.formulir

    # Pastikan hanya pemohon yang bersangkutan
    if formulir.pemohon != request.user:
        messages.error(request, 'Akses ditolak.')
        return redirect('formulir_daftar')

    # Ambil laporan audit yang sudah diupload
    try:
        hasil_audit = penugasan.hasil_audit
    except HasilAuditUpload.DoesNotExist:
        messages.error(request, 'Laporan audit belum tersedia.')
        return redirect('formulir_daftar')

    # Ambil semua temuan (Minor/Major/Observasi), checklist tipe apapun yang aktif
    checklist, tipe_checklist = _get_active_checklist_and_tipe(penugasan)
    if checklist is None:
        messages.error(request, 'Checklist audit belum tersedia.')
        return redirect('formulir_daftar')
    item_field = _TIPE_KE_ITEM_FIELD[tipe_checklist]

    temuan_items = checklist.items.filter(
        hasil__in=['MINOR', 'MAJOR', 'OBSERVASI']
    ).order_by('urutan')

    # Auto-create TindakanPerbaikan untuk setiap temuan
    for item in temuan_items:
        TindakanPerbaikan.objects.get_or_create(**{item_field: item})

    if request.method == 'POST':
        item_pk = request.POST.get('item_pk')
        action = request.POST.get('action')

        try:
            item = temuan_items.get(pk=item_pk)
            tp = item.tindakan_perbaikan
        except (ItemChecklistISO.DoesNotExist, ItemChecklistHACCP.DoesNotExist,
                ItemChecklistISO22000.DoesNotExist, TindakanPerbaikan.DoesNotExist):
            messages.error(request, 'Item tidak ditemukan.')
            return redirect('tindakan_perbaikan', penugasan_pk=penugasan_pk)

        # Update fields
        tp.akar_masalah = request.POST.get('akar_masalah', '')
        tp.tindakan_perbaikan = request.POST.get('tindakan_perbaikan', '')
        target = request.POST.get('target_selesai', '')
        tp.target_selesai = target if target else None

        if 'bukti_file' in request.FILES:
            f = request.FILES['bukti_file']
            if f.size > 5 * 1024 * 1024:
                messages.error(request, 'File terlalu besar. Maksimal 5MB.')
                return redirect('tindakan_perbaikan', penugasan_pk=penugasan_pk)
            tp.bukti_file = f

        if action == 'ajukan':
            if not tp.akar_masalah or not tp.tindakan_perbaikan:
                messages.error(request, 'Akar masalah dan tindakan perbaikan wajib diisi sebelum mengajukan.')
                tp.save()
                return redirect('tindakan_perbaikan', penugasan_pk=penugasan_pk)
            tp.status = TindakanPerbaikan.Status.DIAJUKAN
            tp.diajukan_pada = timezone.now()
            tp.save()

            # Buat snapshot riwayat iterasi baru
            iterasi_baru = tp.riwayat.count() + 1
            riwayat = RiwayatTindakanPerbaikan(
                tindakan=tp,
                iterasi=iterasi_baru,
                akar_masalah=tp.akar_masalah,
                tindakan_perbaikan=tp.tindakan_perbaikan,
                target_selesai=tp.target_selesai,
                diajukan_oleh=request.user,
            )
            # Salin bukti file jika ada
            if tp.bukti_file:
                riwayat.bukti_file = tp.bukti_file
            riwayat.save()

            # Notifikasi WA ke tim auditor
            try:
                from .utils_wa import notif_bukti_tindakan_ke_auditor
                notif_bukti_tindakan_ke_auditor(tp)
            except Exception:
                pass

            messages.success(request, f'Tindakan perbaikan untuk {item.id_klausul} berhasil diajukan (Pengajuan ke-{iterasi_baru}).')

            # Resume otomatis jeda SPM jika semua temuan sudah diajukan
            semua_diajukan = not temuan_items.exclude(
                tindakan_perbaikan__status__in=['DIAJUKAN', 'DITERIMA']
            ).exists()
            if semua_diajukan:
                from .models_jeda_spm import JedaSPM
                jeda = JedaSPM.objects.filter(formulir=formulir, selesai_jeda__isnull=True).first()
                if jeda:
                    jeda.selesai_jeda = timezone.now().date()
                    jeda.resume_otomatis = True
                    jeda.save()
                    from .utils_spm import invalidate_libur_cache
                    invalidate_libur_cache()
            return redirect('tindakan_perbaikan', penugasan_pk=penugasan_pk)
        else:
            messages.success(request, f'Draft tindakan perbaikan untuk {item.id_klausul} disimpan.')

        tp.save()
        return redirect('tindakan_perbaikan', penugasan_pk=penugasan_pk)

    # Kelompokkan temuan dengan tindakan perbaikannya
    temuan_list = []
    for item in temuan_items:
        tp = item.tindakan_perbaikan
        temuan_list.append({'item': item, 'tp': tp})

    total = len(temuan_list)
    selesai = sum(1 for t in temuan_list if t['tp'].status in ['DITERIMA'])
    diajukan = sum(1 for t in temuan_list if t['tp'].status == 'DIAJUKAN')

    return render(request, 'core/tindakan_perbaikan.html', {
        'penugasan': penugasan,
        'formulir': formulir,
        'hasil_audit': hasil_audit,
        'temuan_list': temuan_list,
        'total': total,
        'selesai': selesai,
        'diajukan': diajukan,
    })


from django.contrib.admin.views.decorators import staff_member_required
from django.template.response import TemplateResponse
from django.contrib import admin as django_admin
from django.db.models import Count, Q


@staff_member_required
def tindakan_perbaikan_admin_list(request):
    """View accordion per perusahaan untuk admin."""
    from .models_tindakan import TindakanPerbaikan

    search = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()

    qs = TindakanPerbaikan.objects.select_related(
        'item__checklist__penugasan__formulir', 'item__checklist__penugasan',
        'item_haccp__checklist__penugasan__formulir', 'item_haccp__checklist__penugasan',
        'item_iso22000__checklist__penugasan__formulir', 'item_iso22000__checklist__penugasan',
    )

    if search:
        qs = qs.filter(
            Q(item__checklist__penugasan__formulir__nama_perusahaan__icontains=search) |
            Q(item_haccp__checklist__penugasan__formulir__nama_perusahaan__icontains=search) |
            Q(item_iso22000__checklist__penugasan__formulir__nama_perusahaan__icontains=search)
        )
    if status_filter:
        qs = qs.filter(status=status_filter)

    qs = sorted(qs, key=lambda tp: (tp.checklist_item.checklist.penugasan.formulir.nama_perusahaan, tp.checklist_item.id_klausul))

    # Kelompokkan per perusahaan
    perusahaan_map = {}
    for tp in qs:
        formulir = tp.checklist_item.checklist.penugasan.formulir
        key = formulir.pk
        if key not in perusahaan_map:
            penugasan_obj = tp.checklist_item.checklist.penugasan
            perusahaan_map[key] = {
                'formulir': formulir,
                'penugasan': penugasan_obj,
                'tanggal_audit': penugasan_obj.tanggal_audit,
                'items': [],
                'total': 0,
                'draft': 0,
                'diajukan': 0,
                'diterima': 0,
                'ditolak': 0,
            }
        perusahaan_map[key]['items'].append(tp)
        perusahaan_map[key]['total'] += 1
        perusahaan_map[key][tp.status.lower()] += 1

    perusahaan_list = list(perusahaan_map.values())

    # Hitung overdue per perusahaan
    for p in perusahaan_list:
        p['overdue'] = sum(1 for tp in p['items'] if tp.is_overdue)

    # Tentukan hak akses tutup temuan
    role = getattr(request.user, 'role', None)
    can_close_globally = request.user.is_superuser or role in ('ADMIN', 'VERIFIKATOR', 'PIC_OPERASIONAL')
    lead_penugasan_ids = set()
    if not can_close_globally and role == 'AUDITOR':
        from .models_audit import PenugasanAudit
        lead_penugasan_ids = set(
            PenugasanAudit.objects.filter(lead_auditor=request.user).values_list('pk', flat=True)
        )

    ctx = django_admin.site.each_context(request)
    return TemplateResponse(request, 'admin/core/tindakan_perbaikan_list.html', {
        **ctx,
        'title': 'Tindakan Perbaikan',
        'perusahaan_list': perusahaan_list,
        'search': search,
        'status_filter': status_filter,
        'status_choices': TindakanPerbaikan.Status.choices,
        'total_perusahaan': len(perusahaan_list),
        'total_item': sum(p['total'] for p in perusahaan_list),
        'total_overdue': sum(p['overdue'] for p in perusahaan_list),
        'can_close_globally': can_close_globally,
        'lead_penugasan_ids': lead_penugasan_ids,
    })


@require_POST
@staff_member_required
def tutup_temuan(request, tp_pk):
    """Lead auditor atau admin/verifikator terima/tolak tindakan perbaikan per item."""
    from .models_tindakan import TindakanPerbaikan
    tp = get_object_or_404(TindakanPerbaikan, pk=tp_pk)

    penugasan = tp.checklist_item.checklist.penugasan
    role = getattr(request.user, 'role', None)
    is_lead = penugasan.lead_auditor_id == request.user.pk
    can_close = request.user.is_superuser or role in ('ADMIN', 'VERIFIKATOR', 'PIC_OPERASIONAL') or is_lead

    if not can_close:
        return JsonResponse({'ok': False, 'pesan': 'Akses ditolak.'}, status=403)

    if tp.status != TindakanPerbaikan.Status.DIAJUKAN:
        return JsonResponse({'ok': False, 'pesan': 'Hanya item berstatus Diajukan yang dapat diproses.'})

    action = request.POST.get('action')
    catatan = request.POST.get('catatan', '').strip()

    now = timezone.now()
    # Ambil riwayat iterasi terakhir yang belum diulas
    riwayat_terakhir = tp.riwayat.filter(hasil_review__isnull=True).order_by('-iterasi').first()

    if action == 'terima':
        tp.status = TindakanPerbaikan.Status.DITERIMA
        tp.catatan_verifikator = catatan
        tp.diverifikasi_pada = now
        tp.diverifikasi_oleh = request.user
        tp.save()
        if riwayat_terakhir:
            riwayat_terakhir.hasil_review    = RiwayatTindakanPerbaikan.HasilReview.DITERIMA
            riwayat_terakhir.catatan_reviewer = catatan
            riwayat_terakhir.diulas_oleh     = request.user
            riwayat_terakhir.diulas_pada     = now
            riwayat_terakhir.save()
        return JsonResponse({'ok': True, 'pesan': 'Temuan berhasil ditutup.', 'new_status': 'DITERIMA', 'new_label': 'Diterima'})

    elif action == 'tolak':
        if not catatan:
            return JsonResponse({'ok': False, 'pesan': 'Catatan wajib diisi saat meminta revisi.'})
        tp.status = TindakanPerbaikan.Status.DITOLAK
        tp.catatan_verifikator = catatan
        tp.diverifikasi_pada = now
        tp.diverifikasi_oleh = request.user
        tp.save()
        if riwayat_terakhir:
            riwayat_terakhir.hasil_review    = RiwayatTindakanPerbaikan.HasilReview.DITOLAK
            riwayat_terakhir.catatan_reviewer = catatan
            riwayat_terakhir.diulas_oleh     = request.user
            riwayat_terakhir.diulas_pada     = now
            riwayat_terakhir.save()
        return JsonResponse({'ok': True, 'pesan': 'Tindakan perbaikan dikembalikan untuk revisi.', 'new_status': 'DITOLAK', 'new_label': 'Perlu Revisi'})

    return JsonResponse({'ok': False, 'pesan': 'Aksi tidak dikenal.'})
