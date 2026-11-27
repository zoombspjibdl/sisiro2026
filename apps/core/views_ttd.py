import os
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models_ttd import PermohonanTTD
from .models_form import FormulirPermohonan


@staff_member_required
def ttd_list(request):
    """Daftar semua permohonan TTD."""
    from django.contrib.admin import site as admin_site
    from .models_penandatangan import ProfilPenandatangan

    items = PermohonanTTD.objects.select_related('formulir', 'diajukan_oleh').all()

    # Formulir TERBIT yang belum punya permohonan TTD
    sudah_diajukan_ids = PermohonanTTD.objects.values_list('formulir_id', flat=True)
    formulir_belum = FormulirPermohonan.objects.filter(
        status='TERBIT'
    ).exclude(pk__in=sudah_diajukan_ids).order_by('-dibuat_pada')

    profil = ProfilPenandatangan.get_aktif()

    # Handle save profil dari form inline
    if request.method == 'POST' and request.POST.get('_save_profil'):
        data = request.POST
        files = request.FILES
        if profil:
            profil.nama = data.get('nama', profil.nama)
            profil.nip = data.get('nip', profil.nip)
            profil.jabatan = data.get('jabatan', profil.jabatan)
            profil.nik_bsre = data.get('nik_bsre', profil.nik_bsre)
            profil.keterangan_ttd = data.get('keterangan_ttd', profil.keterangan_ttd)
            profil.link_qr = data.get('link_qr', profil.link_qr)
            if 'logo_lembaga' in files:
                profil.logo_lembaga = files['logo_lembaga']
            if 'logo_kan' in files:
                profil.logo_kan = files['logo_kan']
            profil.save()
        else:
            profil = ProfilPenandatangan.objects.create(
                nama=data.get('nama', ''),
                nip=data.get('nip', ''),
                jabatan=data.get('jabatan', 'Kepala Balai Standardisasi dan Pelayanan Jasa Industri Bandar Lampung'),
                nik_bsre=data.get('nik_bsre', ''),
                keterangan_ttd=data.get('keterangan_ttd', 'Ditandatangani secara elektronik'),
                link_qr=data.get('link_qr', ''),
                aktif=True,
            )
            if 'logo_lembaga' in files:
                profil.logo_lembaga = files['logo_lembaga']
            if 'logo_kan' in files:
                profil.logo_kan = files['logo_kan']
            profil.save()
        messages.success(request, 'Profil penandatangan berhasil disimpan.')
        return redirect('ttd_list')

    from .utils_bsre import TTD_X, TTD_Y, TTD_WIDTH, TTD_HEIGHT
    ctx = {
        **admin_site.each_context(request),
        'title': 'Permohonan Tanda Tangan Digital',
        'items': items,
        'formulir_belum': formulir_belum,
        'profil': profil,
        'opts': PermohonanTTD._meta,
        'ttd_x': profil.ttd_x if profil else int(TTD_X),
        'ttd_y': profil.ttd_y if profil else int(TTD_Y),
        'ttd_w': profil.ttd_w if profil else int(TTD_WIDTH),
        'ttd_h': profil.ttd_h if profil else int(TTD_HEIGHT),
    }
    return TemplateResponse(request, 'admin/core/ttd/ttd_list.html', ctx)


@staff_member_required
def ttd_ajukan(request, formulir_pk):
    """Admin upload sertifikat PDF untuk diajukan TTD."""
    from django.contrib.admin import site as admin_site
    formulir = get_object_or_404(FormulirPermohonan, pk=formulir_pk, status='TERBIT')

    if request.method == 'POST':
        file = request.FILES.get('file_sertifikat')
        if not file:
            messages.error(request, 'File sertifikat wajib diupload.')
        elif not file.name.lower().endswith('.pdf'):
            messages.error(request, 'Hanya file PDF yang diizinkan.')
        elif file.size > 10 * 1024 * 1024:
            messages.error(request, 'Ukuran file maksimal 10MB.')
        else:
            obj, created = PermohonanTTD.objects.get_or_create(
                formulir=formulir,
                defaults={'diajukan_oleh': request.user, 'status': PermohonanTTD.Status.MENUNGGU},
            )
            if not created:
                # Reset jika sebelumnya gagal atau ingin upload ulang
                obj.status = PermohonanTTD.Status.MENUNGGU
                obj.catatan = ''
                obj.file_sertifikat_signed = None
            obj.file_sertifikat = file
            obj.diajukan_oleh = request.user
            obj.save()
            messages.success(request, f'Sertifikat {formulir.nama_perusahaan} berhasil diajukan untuk TTD.')
            return redirect('ttd_list')

    ctx = {
        **admin_site.each_context(request),
        'title': f'Ajukan TTD — {formulir.nama_perusahaan}',
        'formulir': formulir,
        'opts': PermohonanTTD._meta,
    }
    return TemplateResponse(request, 'admin/core/ttd/ttd_ajukan.html', ctx)


@staff_member_required
def ttd_sign(request, pk):
    """Kepala Balai TTD satuan — input passphrase lalu kirim ke BSrE."""
    from django.contrib.admin import site as admin_site
    item = get_object_or_404(PermohonanTTD, pk=pk)

    if request.method == 'POST':
        passphrase = request.POST.get('passphrase', '').strip()
        if not passphrase:
            messages.error(request, 'Passphrase wajib diisi.')
            return redirect('ttd_list')
        _proses_ttd(request, item, passphrase)
        return redirect('ttd_list')

    from .utils_bsre import TTD_X, TTD_Y, TTD_WIDTH, TTD_HEIGHT
    from .models_penandatangan import ProfilPenandatangan
    profil_ttd = ProfilPenandatangan.get_aktif()
    ctx = {
        **admin_site.each_context(request),
        'title': f'Tanda Tangan — {item.formulir.nama_perusahaan}',
        'item': item,
        'opts': PermohonanTTD._meta,
        'ttd_x': profil_ttd.ttd_x if profil_ttd else int(TTD_X),
        'ttd_y': profil_ttd.ttd_y if profil_ttd else int(TTD_Y),
        'ttd_w': profil_ttd.ttd_w if profil_ttd else int(TTD_WIDTH),
        'ttd_h': profil_ttd.ttd_h if profil_ttd else int(TTD_HEIGHT),
    }
    return TemplateResponse(request, 'admin/core/ttd/ttd_sign.html', ctx)


@staff_member_required
@require_POST
def ttd_sign_massal(request):
    """Kepala Balai TTD massal — satu passphrase untuk semua yang dipilih."""
    from django.contrib.admin import site as admin_site
    ids = request.POST.getlist('selected_ids')
    passphrase = request.POST.get('passphrase', '').strip()

    if not passphrase:
        messages.error(request, 'Passphrase wajib diisi.')
        return redirect('ttd_list')
    if not ids:
        messages.error(request, 'Pilih minimal satu permohonan.')
        return redirect('ttd_list')

    items = PermohonanTTD.objects.filter(pk__in=ids, status=PermohonanTTD.Status.MENUNGGU)
    sukses, gagal = 0, 0
    for item in items:
        ok = _proses_ttd(request, item, passphrase, silent=True)
        if ok:
            sukses += 1
        else:
            gagal += 1

    if sukses:
        messages.success(request, f'{sukses} sertifikat berhasil ditandatangani.')
    if gagal:
        messages.error(request, f'{gagal} sertifikat gagal. Cek detail masing-masing.')
    return redirect('ttd_list')


@staff_member_required
@require_POST
def ttd_simpan_koordinat(request):
    """Simpan koordinat QR ke profil penandatangan via AJAX."""
    from .models_penandatangan import ProfilPenandatangan
    profil = ProfilPenandatangan.get_aktif()
    if not profil:
        return JsonResponse({'ok': False, 'error': 'Profil penandatangan belum dikonfigurasi.'})
    try:
        profil.ttd_x = int(request.POST.get('x', profil.ttd_x))
        profil.ttd_y = int(request.POST.get('y', profil.ttd_y))
        profil.ttd_w = int(request.POST.get('w', profil.ttd_w))
        profil.ttd_h = int(request.POST.get('h', profil.ttd_h))
        profil.save(update_fields=['ttd_x', 'ttd_y', 'ttd_w', 'ttd_h'])
        return JsonResponse({'ok': True})
    except Exception as e:
        return JsonResponse({'ok': False, 'error': str(e)})


@staff_member_required
def ttd_download(request, pk):
    """Download sertifikat yang sudah ter-TTD."""
    item = get_object_or_404(PermohonanTTD, pk=pk, status=PermohonanTTD.Status.SELESAI)
    if not item.file_sertifikat_signed:
        messages.error(request, 'File belum tersedia.')
        return redirect('ttd_list')
    response = HttpResponse(item.file_sertifikat_signed.read(), content_type='application/pdf')
    nama = f"sertifikat_ttd_{item.formulir.nama_perusahaan.replace(' ', '_')}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{nama}"'
    return response


# ── Helper ──────────────────────────────────────────────────────────────────

def _proses_ttd(request, item: PermohonanTTD, passphrase: str, silent=False) -> bool:
    """Kirim ke BSrE, simpan hasilnya. Return True jika sukses."""
    from .utils_bsre import sign_pdf
    from django.core.files.base import ContentFile

    item.status = PermohonanTTD.Status.DIPROSES
    item.save(update_fields=['status'])

    file_path = item.file_sertifikat.path
    ok, result = sign_pdf(file_path, passphrase)

    if ok:
        nama_file = f"signed_{os.path.basename(file_path)}"
        item.file_sertifikat_signed.save(nama_file, ContentFile(result), save=False)
        item.status = PermohonanTTD.Status.SELESAI
        item.ditandatangani_oleh = request.user
        item.ditandatangani_pada = timezone.now()
        item.catatan = ''
        item.save()
        if not silent:
            messages.success(request, f'Sertifikat {item.formulir.nama_perusahaan} berhasil ditandatangani.')
        return True
    else:
        item.status = PermohonanTTD.Status.GAGAL
        item.catatan = str(result)
        item.save(update_fields=['status', 'catatan'])
        if not silent:
            messages.error(request, f'Gagal TTD {item.formulir.nama_perusahaan}: {result}')
        return False


@staff_member_required
def ttd_test(request):
    """Halaman test koneksi dan status BSrE."""
    from django.contrib.admin import site as admin_site
    from .utils_bsre import cek_status_user, _curl_base
    from .models_penandatangan import ProfilPenandatangan
    import subprocess, tempfile, os

    profil = ProfilPenandatangan.get_aktif()
    nik = profil.nik_bsre if profil else None

    hasil = {}

    # 1. Cek VPN (ppp0 aktif?)
    try:
        r = subprocess.run(['ip', 'addr', 'show', 'ppp0'], capture_output=True, text=True, timeout=3)
        if 'inet ' in r.stdout:
            ip_ppp0 = [l.strip().split()[1].split('/')[0] for l in r.stdout.splitlines() if 'inet ' in l][0]
            hasil['vpn'] = {'ok': True, 'pesan': f'VPN aktif — IP ppp0: {ip_ppp0}'}
        else:
            hasil['vpn'] = {'ok': False, 'pesan': 'Interface ppp0 tidak ditemukan. VPN tidak aktif.'}
    except Exception as e:
        hasil['vpn'] = {'ok': False, 'pesan': str(e)}

    # 2. Ping ke server BSrE
    try:
        r = subprocess.run(
            ['ping', '-c', '3', '-W', '2', '-I', 'ppp0', '10.1.0.243'],
            capture_output=True, text=True, timeout=10
        )
        if r.returncode == 0:
            # Ambil rata-rata RTT dari output ping
            rtt = ''
            for line in r.stdout.splitlines():
                if 'rtt' in line or 'round-trip' in line:
                    rtt = line.split('=')[-1].strip() if '=' in line else ''
            hasil['ping'] = {'ok': True, 'pesan': f'Ping 10.1.0.243 berhasil — {rtt}'}
        else:
            loss_line = [l for l in r.stdout.splitlines() if 'packet loss' in l]
            detail = loss_line[0].strip() if loss_line else 'Tidak ada respons'
            hasil['ping'] = {'ok': False, 'pesan': f'Ping gagal — {detail}'}
    except subprocess.TimeoutExpired:
        hasil['ping'] = {'ok': False, 'pesan': 'Ping timeout'}
    except Exception as e:
        hasil['ping'] = {'ok': False, 'pesan': str(e)}

    # 3. Cek koneksi ke server BSrE (HTTP)
    try:
        r = subprocess.run(
            ['curl', '--silent', '--interface', 'ppp0', '--max-time', '8',
             '--connect-timeout', '5',
             '-o', '/dev/null', '-w', '%{http_code}', 'http://10.1.0.243/'],
            capture_output=True, text=True, timeout=12
        )
        code = r.stdout.strip()
        if code in ('200', '302', '401'):
            hasil['server'] = {'ok': True, 'pesan': f'Server BSrE dapat diakses (HTTP {code})'}
        else:
            hasil['server'] = {'ok': False, 'pesan': f'Server tidak merespons (HTTP {code or "timeout"})'}
    except Exception as e:
        hasil['server'] = {'ok': False, 'pesan': str(e)}

    # 3. Cek status NIK
    if nik and hasil.get('server', {}).get('ok'):
        data = cek_status_user(nik)
        status_nik = data.get('status', '')
        # Hanya ACTIVE yang benar-benar siap TTD
        ok = status_nik == 'ACTIVE' and 'error' not in data
        if status_nik == 'ISSUE':
            pesan = 'Sertifikat berstatus ISSUE — belum aktif. Hubungi admin BSrE/BSSN untuk aktivasi sertifikat.'
        elif status_nik == 'ACTIVE':
            pesan = data.get('message', 'Sertifikat aktif dan siap digunakan.')
        elif 'error' in data:
            pesan = data['error']
        else:
            pesan = data.get('message', str(data))
        hasil['nik'] = {
            'ok': ok,
            'pesan': pesan,
            'detail': data,
        }
    elif not nik:
        hasil['nik'] = {'ok': False, 'pesan': 'Profil penandatangan belum dikonfigurasi.'}

    # 4. Test sign PDF dummy (hanya jika POST dan semua cek sebelumnya OK termasuk NIK ACTIVE)
    if request.method == 'POST' and all(v.get('ok') for v in [hasil.get('vpn',{}), hasil.get('server',{}), hasil.get('nik',{})]):
        passphrase = request.POST.get('passphrase', '').strip()
        if passphrase and nik:
            # Buat PDF dummy minimal
            pdf_dummy = (
                b'%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n'
                b'2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n'
                b'3 0 obj<</Type/Page/MediaBox[0 0 595 842]/Parent 2 0 R'
                b'/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj\n'
                b'4 0 obj<</Length 44>>stream\nBT /F1 12 Tf 100 700 Td (Test BSrE) Tj ET\nendstream\nendobj\n'
                b'5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj\n'
                b'xref\n0 6\n0000000000 65535 f\n'
                b'trailer<</Size 6/Root 1 0 R>>\nstartxref\n0\n%%EOF'
            )
            with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp:
                tmp.write(pdf_dummy)
                tmp_path = tmp.name
            try:
                from .utils_bsre import sign_pdf
                ok, result = sign_pdf(tmp_path, passphrase)
                if ok:
                    hasil['sign_test'] = {'ok': True, 'pesan': f'TTD berhasil! PDF ter-TTD: {len(result)} bytes'}
                else:
                    hasil['sign_test'] = {'ok': False, 'pesan': str(result)}
            finally:
                os.unlink(tmp_path)
        else:
            hasil['sign_test'] = {'ok': False, 'pesan': 'Passphrase atau NIK kosong.'}

    ctx = {
        **admin_site.each_context(request),
        'title': 'Test Koneksi BSrE',
        'hasil': hasil,
        'profil': profil,
        'opts': PermohonanTTD._meta,
    }
    return TemplateResponse(request, 'admin/core/ttd/ttd_test.html', ctx)
