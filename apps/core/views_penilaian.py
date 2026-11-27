from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from django.contrib import messages
from django.http import HttpResponse
from django.template.loader import render_to_string

from .models_audit import PenugasanAudit
from .models_penilaian import PenilaianKinerja, PenilaianPerAuditor, ASPEK_LABELS


@never_cache
@login_required
def penilaian_kinerja_view(request, penugasan_pk):
    penugasan = get_object_or_404(PenugasanAudit, pk=penugasan_pk)
    formulir = penugasan.formulir

    if formulir.pemohon != request.user:
        messages.error(request, 'Akses ditolak.')
        return redirect('formulir_daftar')

    if penugasan.status != 'SELESAI':
        messages.error(request, 'Penilaian hanya dapat diisi setelah audit selesai.')
        return redirect('formulir_daftar')

    # Kumpulkan semua auditor (lead + anggota, unik)
    auditor_list = list(penugasan.auditor.all())
    if penugasan.lead_auditor and penugasan.lead_auditor not in auditor_list:
        auditor_list.insert(0, penugasan.lead_auditor)

    # Ambil/buat PenilaianKinerja (untuk nama_penilai, tanggal, komentar, sudah_diisi)
    penilaian, _ = PenilaianKinerja.objects.get_or_create(penugasan=penugasan)

    # Ambil penilaian per auditor yang sudah ada
    existing = {p.auditor_id: p for p in PenilaianPerAuditor.objects.filter(penugasan=penugasan)}

    if request.method == 'POST' and not penilaian.sudah_diisi:
        # Simpan nilai per auditor
        for auditor in auditor_list:
            vals = {}
            for i in range(1, 9):
                v = request.POST.get(f'nilai_{auditor.pk}_{i}')
                vals[f'nilai_{i}'] = int(v) if v in ('1', '2', '3', '4') else None
            obj, _ = PenilaianPerAuditor.objects.get_or_create(penugasan=penugasan, auditor=auditor)
            for k, v in vals.items():
                setattr(obj, k, v)
            obj.save()

        penilaian.komentar = request.POST.get('komentar', '')
        penilaian.nama_penilai = request.POST.get('nama_penilai', '')
        tgl = request.POST.get('tanggal_penilaian', '')
        penilaian.tanggal_penilaian = tgl if tgl else None
        penilaian.sudah_diisi = True
        penilaian.save()
        messages.success(request, 'Penilaian kinerja berhasil disimpan. Terima kasih.')
        return redirect('penilaian_kinerja', penugasan_pk=penugasan_pk)

    # Siapkan data untuk template: list of (auditor, ppa_obj_or_None)
    auditor_data = []
    for auditor in auditor_list:
        ppa = existing.get(auditor.pk)
        auditor_data.append({
            'auditor': auditor,
            'is_lead': auditor == penugasan.lead_auditor,
            'ppa': ppa,
            'nilai': {i: getattr(ppa, f'nilai_{i}', None) for i in range(1, 9)} if ppa else {},
        })

    # Baris tabel: [(no, label, [(auditor_pk, nilai_or_None)])]
    rows = []
    for i, label in enumerate(ASPEK_LABELS, 1):
        cols = [(ad['auditor'].pk, ad['nilai'].get(i)) for ad in auditor_data]
        rows.append({'no': i, 'label': label, 'cols': cols})

    return render(request, 'core/penilaian_kinerja.html', {
        'penugasan': penugasan,
        'formulir': formulir,
        'penilaian': penilaian,
        'auditor_data': auditor_data,
        'rows': rows,
    })


@login_required
def penilaian_kinerja_pdf(request, penugasan_pk):
    """Hanya admin yang bisa cetak PDF."""
    penugasan = get_object_or_404(PenugasanAudit, pk=penugasan_pk)

    if not request.user.is_staff:
        messages.error(request, 'Akses ditolak.')
        return redirect('formulir_daftar')

    try:
        penilaian = penugasan.penilaian_kinerja
    except PenilaianKinerja.DoesNotExist:
        messages.error(request, 'Penilaian belum diisi oleh pemohon.')
        return redirect('auditor_penugasan_detail', penugasan_pk=penugasan_pk)

    auditor_list = list(penugasan.auditor.all())
    if penugasan.lead_auditor and penugasan.lead_auditor not in auditor_list:
        auditor_list.insert(0, penugasan.lead_auditor)

    existing = {p.auditor_id: p for p in PenilaianPerAuditor.objects.filter(penugasan=penugasan)}
    auditor_data = []
    for auditor in auditor_list:
        ppa = existing.get(auditor.pk)
        auditor_data.append({
            'auditor': auditor,
            'is_lead': auditor == penugasan.lead_auditor,
            'nilai': {i: getattr(ppa, f'nilai_{i}', None) for i in range(1, 9)} if ppa else {},
        })

    rows = []
    for i, label in enumerate(ASPEK_LABELS, 1):
        cols = [(ad['auditor'].pk, ad['nilai'].get(i)) for ad in auditor_data]
        rows.append({'no': i, 'label': label, 'cols': cols})

    html = render_to_string('core/penilaian_kinerja_pdf.html', {
        'penugasan': penugasan,
        'formulir': penugasan.formulir,
        'penilaian': penilaian,
        'auditor_data': auditor_data,
        'rows': rows,
        'total_cols': 2 + len(auditor_data) * 4,
    }, request=request)
    return HttpResponse(html)
