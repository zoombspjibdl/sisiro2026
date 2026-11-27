from django.contrib.admin.views.decorators import staff_member_required
from django.http import HttpResponseForbidden
from django.template.response import TemplateResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.contrib import admin as django_admin
from django.db.models import Q, Count
from django.utils import timezone
import datetime


def _require_auditor(request):
    return getattr(request.user, 'role', None) == 'AUDITOR'


def _get_periode(tahun, triwulan):
    """Return (tgl_mulai, tgl_selesai, label) untuk triwulan atau tahunan."""
    if triwulan == 0:
        return datetime.date(tahun, 1, 1), datetime.date(tahun, 12, 31), f'Tahun {tahun}'
    batas = {1: (1, 3), 2: (4, 6), 3: (7, 9), 4: (10, 12)}
    bln_mulai, bln_selesai = batas[triwulan]
    tgl_mulai = datetime.date(tahun, bln_mulai, 1)
    import calendar
    tgl_selesai = datetime.date(tahun, bln_selesai, calendar.monthrange(tahun, bln_selesai)[1])
    label_map = {1: 'Triwulan I', 2: 'Triwulan II', 3: 'Triwulan III', 4: 'Triwulan IV'}
    return tgl_mulai, tgl_selesai, f'{label_map[triwulan]} {tahun}'


def _build_data(user, tgl_mulai, tgl_selesai):
    from .models_audit import PenugasanAudit
    from .models_tindakan import TindakanPerbaikan

    # Penugasan dalam periode (berdasarkan tanggal_audit)
    qs_penugasan = PenugasanAudit.objects.filter(
        Q(lead_auditor=user) | Q(auditor=user),
        tanggal_audit__range=(tgl_mulai, tgl_selesai),
    ).distinct().select_related('formulir', 'lead_auditor').prefetch_related('auditor')

    # Statistik ringkasan
    total = qs_penugasan.count()
    selesai = qs_penugasan.filter(status='SELESAI').count()
    ditunda = qs_penugasan.filter(status='DITUNDA').count()
    dijadwalkan = qs_penugasan.filter(status='DIJADWALKAN').count()

    # Temuan per penugasan
    penugasan_list = []
    total_conform = total_minor = total_major = total_obs = 0
    for p in qs_penugasan.order_by('tanggal_audit'):
        checklist = None
        stats = None
        kesimpulan = '-'
        try:
            checklist = p.checklist_iso
            stats = checklist.hitung_statistik()
            kesimpulan = checklist.get_kesimpulan_display()
            total_conform += stats['conform']
            total_minor   += stats['minor']
            total_major   += stats['major']
            total_obs     += stats['observasi']
        except Exception:
            pass

        # Tindakan perbaikan untuk penugasan ini
        tp_qs = TindakanPerbaikan.objects.filter(
            item__checklist__penugasan=p
        ).exclude(status='DRAFT')
        tp_diterima = tp_qs.filter(status='DITERIMA').count()
        tp_ditolak  = tp_qs.filter(status='DITOLAK').count()
        tp_pending  = tp_qs.filter(status='DIAJUKAN').count()

        tim = []
        if p.lead_auditor:
            tim.append(p.lead_auditor.get_full_name() or p.lead_auditor.username)
        for a in p.auditor.all():
            if not p.lead_auditor or a.pk != p.lead_auditor.pk:
                tim.append(a.get_full_name() or a.username)

        penugasan_list.append({
            'penugasan': p,
            'formulir': p.formulir,
            'tim': ', '.join(tim) if tim else '-',
            'kesimpulan': kesimpulan,
            'stats': stats,
            'tp_diterima': tp_diterima,
            'tp_ditolak': tp_ditolak,
            'tp_pending': tp_pending,
        })

    return {
        'penugasan_list': penugasan_list,
        'total': total,
        'selesai': selesai,
        'ditunda': ditunda,
        'dijadwalkan': dijadwalkan,
        'total_conform': total_conform,
        'total_minor': total_minor,
        'total_major': total_major,
        'total_obs': total_obs,
    }


@never_cache
@staff_member_required
def laporan_auditor(request):
    if not _require_auditor(request):
        return HttpResponseForbidden()

    tahun_sekarang = timezone.now().year
    tahun_list = list(range(2025, tahun_sekarang + 1))

    tahun    = int(request.GET.get('tahun', tahun_sekarang))
    triwulan = int(request.GET.get('triwulan', 0))  # 0 = tahunan

    tgl_mulai, tgl_selesai, label_periode = _get_periode(tahun, triwulan)
    data = _build_data(request.user, tgl_mulai, tgl_selesai)

    ctx = django_admin.site.each_context(request)
    return TemplateResponse(request, 'admin/core/laporan_auditor.html', {
        **ctx,
        'title': f'Laporan Kegiatan Audit — {label_periode}',
        'tahun': tahun,
        'triwulan': triwulan,
        'tahun_list': tahun_list,
        'label_periode': label_periode,
        'tgl_mulai': tgl_mulai,
        'tgl_selesai': tgl_selesai,
        **data,
    })


@never_cache
@staff_member_required
def laporan_auditor_pdf(request):
    if not _require_auditor(request):
        return HttpResponseForbidden()

    tahun    = int(request.GET.get('tahun', timezone.now().year))
    triwulan = int(request.GET.get('triwulan', 0))

    tgl_mulai, tgl_selesai, label_periode = _get_periode(tahun, triwulan)
    data = _build_data(request.user, tgl_mulai, tgl_selesai)

    nama_auditor = request.user.get_full_name() or request.user.username
    tgl_cetak = timezone.now().strftime('%d %B %Y')

    return render(request, 'admin/core/laporan_auditor_pdf.html', {
        'label_periode': label_periode,
        'tgl_mulai': tgl_mulai,
        'tgl_selesai': tgl_selesai,
        'nama_auditor': nama_auditor,
        'tgl_cetak': tgl_cetak,
        **data,
    })
