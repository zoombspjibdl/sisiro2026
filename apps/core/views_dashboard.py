from datetime import timedelta

from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.template.response import TemplateResponse
from django.contrib import admin as django_admin
from django.utils import timezone

from .models_form import FormulirPermohonan
from .models_invoice import Invoice
from .models_pks import PerjanjianKerjaSama
from .models_tindakan import TindakanPerbaikan
from .models_evaluasi import EvaluasiAudit
from .models_audit import PenugasanAudit
from .utils_spm import hitung_sla, SPM_HARI, invalidate_libur_cache


@staff_member_required
def dashboard(request):
    # === STAT CARDS ===
    total = FormulirPermohonan.objects.count()
    stats = {
        'total': total,
        'diajukan': FormulirPermohonan.objects.filter(status='DIAJUKAN').count(),
        'diverifikasi': FormulirPermohonan.objects.filter(status='DIVERIFIKASI').count(),
        'disetujui': FormulirPermohonan.objects.filter(status='DISETUJUI').count(),
        'penjadwalan_audit': FormulirPermohonan.objects.filter(status='PENJADWALAN_AUDIT').count(),
        'audit': FormulirPermohonan.objects.filter(status='AUDIT').count(),
        'tindakan_perbaikan': FormulirPermohonan.objects.filter(status='TINDAKAN_PERBAIKAN').count(),
        'evaluasi': FormulirPermohonan.objects.filter(status='EVALUASI').count(),
        'terbit': FormulirPermohonan.objects.filter(status='TERBIT').count(),
        'ditolak': FormulirPermohonan.objects.filter(status='DITOLAK').count(),
    }

    # === AKSI PERLU DITINDAK ===
    urgent = {
        'bukti_bayar': Invoice.objects.filter(status_bayar='DIBAYAR').count(),
        'pks_ttd': PerjanjianKerjaSama.objects.filter(status='DITANDATANGANI').count(),
        'tindakan': TindakanPerbaikan.objects.filter(status='DIAJUKAN').count(),
        'evaluasi_pending': EvaluasiAudit.objects.filter(rekomendasi='PENDING').count(),
    }
    urgent['total'] = sum(urgent.values())

    # === PERMOHONAN TERBARU (dgn pagination) ===
    q_terbaru = request.GET.get('q', '').strip()
    terbaru_qs = FormulirPermohonan.objects.select_related('pemohon').order_by('-dibuat_pada')
    if q_terbaru:
        terbaru_qs = terbaru_qs.filter(
            Q(nama_perusahaan__icontains=q_terbaru) | Q(nama_pemohon__icontains=q_terbaru)
        )
    terbaru_paginator = Paginator(terbaru_qs, 10)
    terbaru = terbaru_paginator.get_page(request.GET.get('page'))

    # === PIPELINE DATA ===
    pipeline = [
        {'label': 'Diajukan',        'status': 'DIAJUKAN',    'count': stats['diajukan'],    'color': '#1d4ed8'},
        {'label': 'Verifikasi',      'status': 'DIVERIFIKASI','count': stats['diverifikasi'],'color': '#d97706'},
        {'label': 'Disetujui',       'status': 'DISETUJUI',   'count': stats['disetujui'],   'color': '#059669'},
        {'label': 'Penjadwalan Audit','status': 'PENJADWALAN_AUDIT', 'count': stats['penjadwalan_audit'], 'color': '#0284c7'},
        {'label': 'Dalam Audit',     'status': 'AUDIT',       'count': stats['audit'],       'color': '#7c3aed'},
        {'label': 'Tindakan Perbaikan','status': 'TINDAKAN_PERBAIKAN', 'count': stats['tindakan_perbaikan'], 'color': '#ea580c'},
        {'label': 'Evaluasi',        'status': 'EVALUASI',    'count': stats['evaluasi'],    'color': '#4f46e5'},
        {'label': 'Terbit Sertifikat','status': 'TERBIT',     'count': stats['terbit'],      'color': '#0e7490'},
    ]
    max_count = max((p['count'] for p in pipeline), default=1) or 1

    # === MONITORING PENUGASAN AUDIT ===
    today = timezone.now().date()
    dua_minggu = today + timedelta(days=14)
    minggu_ini_akhir = today + timedelta(days=7)

    penugasan_stats = {
        'dijadwalkan': PenugasanAudit.objects.filter(status='DIJADWALKAN').count(),
        'berlangsung': PenugasanAudit.objects.filter(status='BERLANGSUNG').count(),
        'ditunda': PenugasanAudit.objects.filter(status='DITUNDA').count(),
        'sampel_minggu_ini': PenugasanAudit.objects.filter(
            tanggal_sampel__range=[today, minggu_ini_akhir]
        ).exclude(status='SELESAI').count(),
    }

    jadwal_mendatang = list(
        PenugasanAudit.objects.filter(
            tanggal_audit__range=[today, dua_minggu],
            status__in=['DIJADWALKAN', 'BERLANGSUNG'],
        ).select_related('lead_auditor', 'formulir').prefetch_related('auditor').order_by('tanggal_audit')
    )
    for p in jadwal_mendatang:
        delta = (p.tanggal_audit - today).days
        p.hari_lagi = delta
        p.warna_baris = 'merah' if delta <= 2 else ('kuning' if delta <= 5 else 'normal')

    # === SERTIFIKAT PERLU SURVEILEN / RESERTIFIKASI (semua perusahaan) ===
    # Logika identik dgn banner countdown di halaman Daftar Formulir milik pemohon
    # (views.py: formulir_daftar), hanya saja di sini dihitung utk SEMUA pemohon,
    # bukan cuma satu pemohon yg sedang login.
    from dateutil.relativedelta import relativedelta

    def _hitung_bulan(tgl_target, dari_tanggal):
        rd = relativedelta(tgl_target, dari_tanggal)
        return max(0, rd.years * 12 + rd.months)

    sertifikat_alerts = []
    for f in FormulirPermohonan.objects.filter(
        status='TERBIT',
        tanggal_terbit_sertifikat__isnull=False,
    ).select_related('pemohon'):
        tgl_terbit = f.tanggal_terbit_sertifikat
        tgl_kadaluarsa = tgl_terbit + relativedelta(years=5)
        sisa_kadaluarsa = (tgl_kadaluarsa - today).days

        if f.jenis_permohonan != 'SURVEILEN' and f.perlu_surveilen_dan_dokumen_lengkap:
            tgl_surveilen = tgl_terbit + relativedelta(years=1)
            tgl_notif_surveilen = tgl_terbit + relativedelta(months=6)
            sisa_surveilen = (tgl_surveilen - today).days
            if tgl_notif_surveilen <= today:
                sertifikat_alerts.append({
                    'formulir': f,
                    'tipe': 'Surveilen',
                    'tgl_target': tgl_surveilen,
                    'sisa_hari': sisa_surveilen,
                    'sisa_bulan': _hitung_bulan(tgl_surveilen, today),
                    'warna': 'merah' if sisa_surveilen <= 30 else 'kuning',
                })

        tgl_notif_resert = tgl_kadaluarsa - relativedelta(months=6)
        if tgl_notif_resert <= today:
            sertifikat_alerts.append({
                'formulir': f,
                'tipe': 'Resertifikasi',
                'tgl_target': tgl_kadaluarsa,
                'sisa_hari': sisa_kadaluarsa,
                'sisa_bulan': _hitung_bulan(tgl_kadaluarsa, today),
                'warna': 'merah' if sisa_kadaluarsa <= 90 else 'kuning',
            })

    sertifikat_alerts.sort(key=lambda a: (0 if a['warna'] == 'merah' else 1, a['sisa_hari']))

    # === AKTIVITAS TERBARU (panel bawah dashboard) ===
    def _hari_lalu(tgl):
        n = (today - tgl).days
        if n <= 0:
            return 'Hari ini'
        if n == 1:
            return 'Kemarin'
        return f'{n} hari lalu'

    aktivitas_terbit = [
        {
            'perusahaan': f.nama_perusahaan,
            'sub': f.get_jenis_permohonan_display(),
            'waktu_label': _hari_lalu(f.tanggal_terbit_sertifikat),
            'link': f'/admin/core/formulirpermohonan/{f.pk}/change/',
        }
        for f in FormulirPermohonan.objects.filter(
            status='TERBIT', tanggal_terbit_sertifikat__isnull=False,
        ).select_related('pemohon').order_by('-tanggal_terbit_sertifikat')[:5]
    ]

    aktivitas_alert = [
        {
            'perusahaan': a['formulir'].nama_perusahaan,
            'sub': a['tipe'],
            'waktu_label': ('Terlambat ' + str(abs(a['sisa_hari'])) + ' hari') if a['sisa_hari'] < 0 else f"{a['sisa_hari']} hari lagi",
            'warna': a['warna'],
            'link': f"/admin/core/formulirpermohonan/{a['formulir'].pk}/change/",
        }
        for a in sertifikat_alerts[:5]
    ]

    aktivitas_baru = [
        {
            'perusahaan': f.nama_perusahaan,
            'sub': f.nama_pemohon,
            'waktu_label': _hari_lalu(f.dibuat_pada.date()),
            'link': f'/admin/core/formulirpermohonan/{f.pk}/change/',
        }
        for f in FormulirPermohonan.objects.select_related('pemohon').order_by('-dibuat_pada')[:5]
    ]

    from django.contrib.auth import get_user_model
    User = get_user_model()
    beban_auditor = []
    for auditor in User.objects.filter(role='AUDITOR', is_active=True).order_by('first_name', 'last_name'):
        q = Q(lead_auditor=auditor) | Q(auditor=auditor)
        berlangsung = PenugasanAudit.objects.filter(q, status='BERLANGSUNG').distinct().count()
        dijadwalkan = PenugasanAudit.objects.filter(q, status='DIJADWALKAN').distinct().count()
        if berlangsung + dijadwalkan > 0:
            beban_auditor.append({
                'auditor': auditor,
                'berlangsung': berlangsung,
                'dijadwalkan': dijadwalkan,
                'total_aktif': berlangsung + dijadwalkan,
            })
    beban_auditor.sort(key=lambda x: -x['total_aktif'])

    # === SLA TRACKING ===
    invalidate_libur_cache()  # pastikan data libur selalu fresh
    q_sla = request.GET.get('sla_q', '').strip()
    aktif_qs = FormulirPermohonan.objects.exclude(
        status__in=['DITOLAK']
    ).select_related('pemohon').order_by('dibuat_pada')
    if q_sla:
        aktif_qs = aktif_qs.filter(
            Q(nama_perusahaan__icontains=q_sla) | Q(nama_pemohon__icontains=q_sla)
        )

    sla_list = []
    sla_kritis = 0
    sla_waspada = 0
    for f in aktif_qs:
        sla = hitung_sla(f)
        if sla:
            sla_list.append({'formulir': f, 'sla': sla})
            if not sla['selesai']:
                if sla['warna'] == 'merah':
                    sla_kritis += 1
                elif sla['warna'] == 'kuning':
                    sla_waspada += 1

    # Urutkan: aktif kritis dulu, lalu waspada, lalu hijau, lalu selesai
    def urutan_sla(item):
        s = item['sla']
        if s['selesai']:
            return (3, 0)
        return ({'merah': 0, 'kuning': 1, 'biru': 2, 'hijau': 3}.get(s['warna'], 2), s['sisa'])
    sla_list.sort(key=urutan_sla)

    sla_paginator = Paginator(sla_list, 10)
    sla_page = sla_paginator.get_page(request.GET.get('sla_page'))

    # === BEBAN PIC OPERASIONAL ===
    from django.contrib.auth import get_user_model as _gum
    _User = _gum()
    pic_users = list(
        _User.objects.filter(role='PIC_OPERASIONAL', is_active=True)
        .order_by('first_name', 'last_name', 'username')
    )
    STAGE_DEFS = [
        ('diajukan',     'Diajukan',    '#1d4ed8'),
        ('diverifikasi', 'Verifikasi',  '#d97706'),
        ('disetujui',    'Disetujui',   '#059669'),
        ('penjadwalan',  'Penjadwalan', '#0284c7'),
        ('audit',        'Audit',       '#7c3aed'),
        ('tindakan',     'Tindakan Perbaikan', '#ea580c'),
        ('evaluasi',     'Evaluasi',    '#4f46e5'),
    ]
    beban_pic = []
    unassigned_pic = 0
    if pic_users:
        # Hitung kritis per PIC dari sla_list yang sudah dihitung
        pic_kritis = {p.pk: 0 for p in pic_users}
        for _item in sla_list:
            _f = _item['formulir']
            _s = _item['sla']
            _pid = _f.pic_operasional_id
            if _pid and _pid in pic_kritis and not _s['selesai'] and _s['warna'] == 'merah':
                pic_kritis[_pid] += 1

        for pic in pic_users:
            _qs = FormulirPermohonan.objects.filter(pic_operasional=pic)
            row = {
                'pic':         pic,
                'diajukan':    _qs.filter(status='DIAJUKAN').count(),
                'diverifikasi':_qs.filter(status='DIVERIFIKASI').count(),
                'disetujui':   _qs.filter(status='DISETUJUI').count(),
                'penjadwalan': _qs.filter(status='PENJADWALAN_AUDIT').count(),
                'audit':       _qs.filter(status='AUDIT').count(),
                'tindakan':    _qs.filter(status='TINDAKAN_PERBAIKAN').count(),
                'evaluasi':    _qs.filter(status='EVALUASI').count(),
                # Permohonan yang sudah selesai (terbit sertifikat/ditolak) - riwayat penanganan,
                # tidak lagi dianggap "beban aktif" tapi tetap dihitung sbg bagian distribusi kerja PIC.
                'selesai':     _qs.filter(status__in=['TERBIT', 'DITOLAK']).count(),
                'kritis':      pic_kritis.get(pic.pk, 0),
            }
            row['total_aktif'] = (row['diajukan'] + row['diverifikasi'] + row['disetujui']
                                   + row['penjadwalan'] + row['audit'] + row['tindakan'] + row['evaluasi'])
            row['total_keseluruhan'] = row['total_aktif'] + row['selesai']
            row['stage_segments'] = [
                {
                    'label': label, 'count': row[key], 'color': color,
                    'pct': round(row[key] / row['total_aktif'] * 100, 1) if row['total_aktif'] else 0,
                }
                for key, label, color in STAGE_DEFS
            ]
            beban_pic.append(row)

        beban_pic.sort(key=lambda x: -x['total_keseluruhan'])

        unassigned_pic = FormulirPermohonan.objects.filter(
            pic_operasional__isnull=True
        ).exclude(status__in=['TERBIT', 'DITOLAK', 'DRAFT']).count()

    # === KPI TREND (vs bulan lalu) ===
    bulan_ini_awal = today.replace(day=1)
    bulan_lalu_awal = (bulan_ini_awal - timedelta(days=1)).replace(day=1)
    masuk_ini  = FormulirPermohonan.objects.filter(dibuat_pada__date__gte=bulan_ini_awal).count()
    masuk_lalu = FormulirPermohonan.objects.filter(
        dibuat_pada__date__gte=bulan_lalu_awal,
        dibuat_pada__date__lt=bulan_ini_awal,
    ).count()
    aktif_count = (stats['diajukan'] + stats['diverifikasi'] + stats['disetujui']
                   + stats['penjadwalan_audit'] + stats['audit'] + stats['tindakan_perbaikan']
                   + stats['evaluasi'])
    spm_pct = round((aktif_count - sla_kritis) / aktif_count * 100) if aktif_count > 0 else 100

    def _tren(a, b):
        return round((a - b) / b * 100) if b else None

    kpi_trend = {
        'masuk_ini':   masuk_ini,
        'masuk_lalu':  masuk_lalu,
        'masuk_tren':  _tren(masuk_ini, masuk_lalu),
        'aktif':       aktif_count,
        'spm_pct':     spm_pct,
    }

    # === CHART DATA ===
    from django.db.models import Count
    from django.db.models.functions import TruncMonth
    from dateutil.relativedelta import relativedelta

    BNAME = ['Jan','Feb','Mar','Apr','Mei','Jun','Jul','Agu','Sep','Okt','Nov','Des']
    tren_qs = (
        FormulirPermohonan.objects
        .annotate(bln=TruncMonth('dibuat_pada'))
        .values('bln').annotate(n=Count('id')).order_by('bln')
    )
    tren_map = {(r['bln'].year, r['bln'].month): r['n'] for r in tren_qs if r['bln']}

    # Deret 12 bulan berurutan (termasuk bulan tanpa permohonan sama sekali = 0),
    # supaya sumbu tanggal tidak bolong/loncat seperti saat hanya mengambil bulan yg ada datanya.
    bulan_awal = today.replace(day=1) - relativedelta(months=11)
    chart_tren = {'labels': [], 'data': []}
    for i in range(12):
        bln = bulan_awal + relativedelta(months=i)
        chart_tren['labels'].append(f"{BNAME[bln.month-1]} '{str(bln.year)[2:]}")
        chart_tren['data'].append(tren_map.get((bln.year, bln.month), 0))
    chart_tren['max'] = max(chart_tren['data']) if chart_tren['data'] else 1

    def _warna_batang(count, max_val):
        # Skala warna dari biru muda (nilai rendah) ke biru tua (nilai tertinggi).
        rasio = (count / max_val) if max_val else 0
        lo, hi = (219, 234, 254), (29, 78, 216)
        rgb = tuple(round(lo[i] + (hi[i] - lo[i]) * rasio) for i in range(3))
        return f'rgb({rgb[0]},{rgb[1]},{rgb[2]})'

    chart_tren['points'] = [
        (label, count, _warna_batang(count, chart_tren['max']))
        for label, count in zip(chart_tren['labels'], chart_tren['data'])
    ]

    jenis_qs = (
        FormulirPermohonan.objects
        .values('jenis_industri').annotate(n=Count('id')).order_by('-n')[:6]
    )
    try:
        jenis_map = dict(FormulirPermohonan._meta.get_field('jenis_industri').choices)
    except Exception:
        jenis_map = {}
    chart_jenis = {
        'labels': [jenis_map.get(r['jenis_industri'], r['jenis_industri'] or 'Lainnya') for r in jenis_qs],
        'data':   [r['n'] for r in jenis_qs],
    }

    ctx = django_admin.site.each_context(request)
    return TemplateResponse(request, 'admin/core/dashboard.html', {
        **ctx,
        'title': 'Dashboard Monitoring',
        'stats': stats,
        'urgent': urgent,
        'terbaru': terbaru,
        'q_terbaru': q_terbaru,
        'pipeline': pipeline,
        'max_count': max_count,
        'sla_list': sla_list,
        'sla_page': sla_page,
        'q_sla': q_sla,
        'sla_kritis': sla_kritis,
        'sla_waspada': sla_waspada,
        'spm_hari': SPM_HARI,
        'penugasan_stats': penugasan_stats,
        'jadwal_mendatang': jadwal_mendatang,
        'sertifikat_alerts': sertifikat_alerts,
        'aktivitas_terbit': aktivitas_terbit,
        'aktivitas_alert': aktivitas_alert,
        'aktivitas_baru': aktivitas_baru,
        'beban_auditor': beban_auditor,
        'today': today,
        'beban_pic': beban_pic,
        'unassigned_pic': unassigned_pic,
        'kpi_trend': kpi_trend,
        'chart_tren': chart_tren,
        'chart_jenis': chart_jenis,
    })


@staff_member_required
def masa_berlaku_sertifikat_list(request):
    """Daftar lengkap SEMUA sertifikat terbit beserta timeline masa berlakunya (progress bar
    5 tahun sejak terbit). Beda dari section 'Sertifikat Perlu Surveilen/Resertifikasi' di
    dashboard (yang cuma tampilkan yg sudah masuk jendela peringatan) — di sini semua
    sertifikat aktif ditampilkan, termasuk yang masih jauh dari kadaluarsa."""
    from dateutil.relativedelta import relativedelta

    today = timezone.now().date()

    qs = FormulirPermohonan.objects.filter(
        status='TERBIT',
        tanggal_terbit_sertifikat__isnull=False,
    ).select_related('pemohon').order_by('tanggal_terbit_sertifikat')

    def _hitung_bulan(tgl_target, dari_tanggal):
        rd = relativedelta(tgl_target, dari_tanggal)
        return max(0, rd.years * 12 + rd.months)

    rows = []
    for f in qs:
        tgl_terbit = f.tanggal_terbit_sertifikat
        tgl_kadaluarsa = tgl_terbit + relativedelta(years=5)
        total_hari = (tgl_kadaluarsa - tgl_terbit).days or 1
        terlewati_hari = (today - tgl_terbit).days
        persen = max(0, min(100, round(terlewati_hari / total_hari * 100)))
        sisa_hari = (tgl_kadaluarsa - today).days

        if sisa_hari <= 90:
            warna = 'merah'
        elif sisa_hari <= 180:
            warna = 'kuning'
        else:
            warna = 'hijau'

        tgl_surveilen = None
        if f.jenis_permohonan != 'SURVEILEN' and f.perlu_surveilen_dan_dokumen_lengkap:
            tgl_surveilen = tgl_terbit + relativedelta(years=1)

        rows.append({
            'formulir': f,
            'tgl_terbit': tgl_terbit,
            'tgl_kadaluarsa': tgl_kadaluarsa,
            'tgl_surveilen': tgl_surveilen,
            'persen': persen,
            'sisa_hari': sisa_hari,
            'sisa_bulan': _hitung_bulan(tgl_kadaluarsa, today),
            'warna': warna,
        })

    ctx = django_admin.site.each_context(request)
    from django.core.paginator import Paginator
    paginator = Paginator(rows, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    return TemplateResponse(request, 'admin/core/masa_berlaku_sertifikat.html', {
        **ctx,
        'title': 'Masa Berlaku Sertifikat',
        'page_obj': page_obj,
    })
