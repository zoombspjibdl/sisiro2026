from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.contrib import admin as django_admin
from django.contrib import messages
from django.http import HttpResponseForbidden
from django.views.decorators.cache import never_cache

from .models_audit import PenugasanAudit
from .models_upload import DokumenPendukung
from .models_kaji_ulang import DAFTAR_DOKUMEN


def is_auditor_of(user, penugasan):
    """Cek apakah user adalah lead atau anggota dari penugasan ini."""
    if penugasan.lead_auditor == user:
        return True
    return penugasan.auditor.filter(pk=user.pk).exists()


@never_cache
@staff_member_required
def auditor_penugasan_detail(request, penugasan_pk):
    penugasan = get_object_or_404(PenugasanAudit, pk=penugasan_pk)

    # Hanya auditor yang ditugaskan, PPC, atau admin
    role = getattr(request.user, 'role', None)
    if role == 'AUDITOR':
        if not is_auditor_of(request.user, penugasan):
            return HttpResponseForbidden('Anda tidak ditugaskan pada penugasan ini.')

    # Handle upload sertifikat uji produk
    if request.method == 'POST':
        print(f"DEBUG: POST received, FILES: {request.FILES.keys()}")
        if 'sertifikat_uji_produk' in request.FILES:
            print(f"DEBUG: File found, status: {penugasan.status}")
            if penugasan.status == PenugasanAudit.Status.SELESAI:
                penugasan.sertifikat_uji_produk = request.FILES['sertifikat_uji_produk']
                penugasan.save()
                print(f"DEBUG: File saved: {penugasan.sertifikat_uji_produk}")
                messages.success(request, 'Sertifikat hasil uji produk berhasil diupload.')
            else:
                messages.error(request, 'Upload sertifikat hanya bisa dilakukan setelah audit selesai.')
            return redirect('auditor_penugasan_detail', penugasan_pk=penugasan_pk)
        else:
            print(f"DEBUG: No file in POST")

    formulir = penugasan.formulir
    is_lead = (penugasan.lead_auditor_id is not None and penugasan.lead_auditor_id == request.user.pk)

    # Dokumen yang sudah diupload pemohon
    uploaded = {d.nomor_dokumen: d for d in DokumenPendukung.objects.filter(formulir=formulir)}
    dokumen_list = []
    for nomor, nama, wajib in DAFTAR_DOKUMEN:
        dok = uploaded.get(str(nomor))
        dokumen_list.append({
            'nomor': nomor,
            'nama': nama,
            'wajib': wajib,
            'uploaded': dok is not None,
            'file_url': dok.file.url if dok and dok.file else None,
        })

    jumlah_upload = len(uploaded)
    total_wajib = sum(1 for d in DAFTAR_DOKUMEN if d[2])
    jumlah_wajib_upload = sum(1 for d in DAFTAR_DOKUMEN if d[2] and str(d[0]) in uploaded)

    # Checklist status
    checklist = None
    checklist_stats = None
    try:
        checklist = penugasan.checklist_iso
        checklist_stats = checklist.hitung_statistik()
    except Exception:
        pass

    ctx = django_admin.site.each_context(request)
    return TemplateResponse(request, 'admin/core/auditor_penugasan.html', {
        **ctx,
        'title': f'Detail Penugasan — {formulir.nama_perusahaan}',
        'penugasan': penugasan,
        'formulir': formulir,
        'is_lead': is_lead,
        'dokumen_list': dokumen_list,
        'jumlah_upload': jumlah_upload,
        'total_dokumen': len(DAFTAR_DOKUMEN),
        'jumlah_wajib_upload': jumlah_wajib_upload,
        'total_wajib': total_wajib,
        'checklist': checklist,
        'checklist_stats': checklist_stats,
    })
