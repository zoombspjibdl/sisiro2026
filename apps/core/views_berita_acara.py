import json
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.contrib import admin as django_admin
from django.contrib import messages
from django.http import HttpResponseForbidden
from django.views.decorators.cache import never_cache

from .models_audit import PenugasanAudit
from .models_berita_acara import BeritaAcaraPenerimaanContoh, ItemContohBA
from .views_auditor import is_auditor_of


def is_ppc_of(user, penugasan):
    """Cek apakah user PPC adalah petugas sampel di penugasan ini."""
    if not penugasan.petugas_sampel:
        return False
    # PPC bisa akses semua penugasan yang ada BA-nya (tidak dibatasi per nama)
    return True


def _check_access(user, penugasan):
    """Return HttpResponseForbidden jika user tidak punya akses, else None."""
    role = getattr(user, 'role', None)
    if role == 'AUDITOR' and not is_auditor_of(user, penugasan):
        return HttpResponseForbidden('Anda tidak ditugaskan pada penugasan ini.')
    if role not in ('ADMIN', 'AUDITOR', 'PPC', 'MO', None) and not user.is_superuser:
        return HttpResponseForbidden('Akses ditolak.')
    return None


@never_cache
@staff_member_required
def berita_acara_view(request, penugasan_pk):
    penugasan = get_object_or_404(PenugasanAudit, pk=penugasan_pk)

    err = _check_access(request.user, penugasan)
    if err:
        return err

    ba, _ = BeritaAcaraPenerimaanContoh.objects.get_or_create(penugasan=penugasan)

    if request.method == 'POST':
        # Header fields
        # Parse nomor BA dari 1 field: 001/BA-PPC/BSPJI-BL/IV/2026
        nomor_ba_full = request.POST.get('nomor_ba_full', '').strip()
        parts = nomor_ba_full.split('/')
        # Format: [0]=urutan, [1..n-2]=surat (bisa mengandung /), [-2]=bulan, [-1]=tahun
        if len(parts) >= 4:
            ba.nomor_a = parts[0].strip()
            ba.nomor_bulan = parts[-2].strip()
            ba.nomor_b = parts[-1].strip()
            ba.nomor_surat = '/'.join(parts[1:-2]).strip()
        elif nomor_ba_full:
            ba.nomor_a = nomor_ba_full
            ba.nomor_surat = ''
            ba.nomor_bulan = ''
            ba.nomor_b = ''
        ba.hari = request.POST.get('hari', '')
        tanggal_str = request.POST.get('tanggal_pengambilan', '')
        if tanggal_str:
            from datetime import date
            try:
                ba.tanggal_pengambilan = date.fromisoformat(tanggal_str)
            except ValueError:
                ba.tanggal_pengambilan = None
        else:
            ba.tanggal_pengambilan = None
        ba.nama_penyiap = request.POST.get('nama_penyiap', '')
        ba.jabatan_penyiap = request.POST.get('jabatan_penyiap', '')
        ba.alamat_pabrik = request.POST.get('alamat_pabrik', '')
        ba.jml_paket_masing = request.POST.get('jml_paket_masing', '')
        ba.jml_paket_total = request.POST.get('jml_paket_total', '')
        ba.jml_pengujian = request.POST.get('jml_pengujian', '')
        ba.jml_arsip = request.POST.get('jml_arsip', '')
        ba.catatan_produk_1 = request.POST.get('catatan_produk_1', '')
        ba.catatan_produk_2 = request.POST.get('catatan_produk_2', '')
        ba.catatan_lain = request.POST.get('catatan_lain', '')
        ba.save()

        # Items — dikirim sebagai JSON string
        items_json = request.POST.get('items_json', '[]')
        try:
            items_data = json.loads(items_json)
        except (ValueError, TypeError):
            items_data = []

        ba.item_contoh.all().delete()
        for i, item in enumerate(items_data, start=1):
            ItemContohBA.objects.create(
                berita_acara=ba,
                urutan=i,
                merk=item.get('merk', ''),
                jenis_volume=item.get('jenis_volume', ''),
                jumlah_kemasan=item.get('jumlah_kemasan', ''),
                titik_sampling=item.get('titik_sampling', ''),
                kode_contoh=item.get('kode_contoh', ''),
                kapasitas=item.get('kapasitas', ''),
            )

        messages.success(request, 'Berita Acara berhasil disimpan.')
        return redirect('berita_acara_cetak', penugasan_pk=penugasan_pk)

    ctx = django_admin.site.each_context(request)
    return TemplateResponse(request, 'admin/core/berita_acara_form.html', {
        **ctx,
        'title': f'Berita Acara Pengambilan Contoh — {penugasan.formulir.nama_perusahaan}',
        'penugasan': penugasan,
        'ba': ba,
        'items': list(ba.item_contoh.all()),
    })


@never_cache
@staff_member_required
def label_contoh_cetak(request, penugasan_pk):
    penugasan = get_object_or_404(PenugasanAudit, pk=penugasan_pk)

    err = _check_access(request.user, penugasan)
    if err:
        return err

    ba = get_object_or_404(BeritaAcaraPenerimaanContoh, penugasan=penugasan)
    formulir = penugasan.formulir

    BULAN_ID = ['', 'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
                'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember']

    tanggal_str = ''
    if ba.tanggal_pengambilan:
        tgl = ba.tanggal_pengambilan
        tanggal_str = f"{tgl.day} {BULAN_ID[tgl.month]} {tgl.year}"

    nomor_ba = f"{ba.nomor_a}/{ba.nomor_surat.strip('/')}/{ba.nomor_bulan}/{ba.nomor_b}"
    items = list(ba.item_contoh.filter(kode_contoh__gt='').order_by('urutan'))
    if not items:
        items = list(ba.item_contoh.all().order_by('urutan'))

    return TemplateResponse(request, 'admin/core/label_contoh_cetak.html', {
        'penugasan': penugasan,
        'formulir': formulir,
        'ba': ba,
        'items': items,
        'tanggal_str': tanggal_str,
        'nomor_ba': nomor_ba,
        'petugas': penugasan.daftar_petugas_sampel(),
    })


@never_cache
@staff_member_required
def berita_acara_cetak(request, penugasan_pk):
    penugasan = get_object_or_404(PenugasanAudit, pk=penugasan_pk)

    err = _check_access(request.user, penugasan)
    if err:
        return err

    ba = get_object_or_404(BeritaAcaraPenerimaanContoh, penugasan=penugasan)
    formulir = penugasan.formulir

    # Format tanggal Indonesia
    HARI_ID = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Minggu']
    BULAN_ID = ['', 'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
                'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember']

    tanggal_str = ''
    hari_str = ba.hari
    if ba.tanggal_pengambilan:
        tgl = ba.tanggal_pengambilan
        tanggal_str = f"{tgl.day} {BULAN_ID[tgl.month]} {tgl.year}"
        if not hari_str:
            hari_str = HARI_ID[tgl.weekday()]

    # Pastikan minimal 5 baris di tabel
    items = list(ba.item_contoh.all())
    while len(items) < 5:
        items.append(None)

    # Alamat pabrik: pakai override BA jika ada, fallback ke formulir
    alamat_pabrik = ba.alamat_pabrik or formulir.alamat_pabrik or ''

    # Logo
    logo_url = None
    try:
        from .models import ProfilLembaga
        profil = ProfilLembaga.objects.first()
        if profil and profil.logo:
            logo_url = profil.logo.url
    except Exception:
        pass

    return TemplateResponse(request, 'admin/core/berita_acara_cetak.html', {
        'penugasan': penugasan,
        'formulir': formulir,
        'ba': ba,
        'nomor_surat_clean': ba.nomor_surat.strip('/'),
        'items': items,
        'tanggal_str': tanggal_str,
        'hari_str': hari_str,
        'alamat_pabrik': alamat_pabrik,
        'logo_url': logo_url,
    })


@never_cache
@staff_member_required
def upload_ba_ttd(request, penugasan_pk):
    penugasan = get_object_or_404(PenugasanAudit, pk=penugasan_pk)

    err = _check_access(request.user, penugasan)
    if err:
        return err

    ba = get_object_or_404(BeritaAcaraPenerimaanContoh, penugasan=penugasan)

    if request.method == 'POST':
        file = request.FILES.get('file_ba_ttd')
        if file:
            from django.utils import timezone
            ba.file_ba_ttd = file
            ba.file_ba_ttd_diunggah = timezone.now()
            ba.save()
            from django.contrib import messages
            messages.success(request, 'Berita Acara yang telah ditandatangani berhasil diupload.')
        return redirect('auditor_penugasan_detail', penugasan_pk=penugasan_pk)

    return redirect('auditor_penugasan_detail', penugasan_pk=penugasan_pk)
