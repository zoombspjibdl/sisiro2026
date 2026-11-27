import io
import os
import re
import logging
from datetime import date

from django.conf import settings
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.template.loader import render_to_string

from .models_form import FormulirPermohonan
from .models_evaluasi import EvaluasiAudit

logger = logging.getLogger(__name__)


def _generate_sertifikat_pdf(formulir, evaluasi):
    """Render template sertifikat ke bytes PDF menggunakan WeasyPrint."""
    from weasyprint import HTML, CSS
    from weasyprint.text.fonts import FontConfiguration

    tanggal_terbit = formulir.tanggal_terbit_sertifikat or evaluasi.tanggal_evaluasi
    tanggal_berakhir = None
    if tanggal_terbit:
        try:
            tanggal_berakhir = tanggal_terbit.replace(year=tanggal_terbit.year + 5)
        except ValueError:
            tanggal_berakhir = tanggal_terbit.replace(year=tanggal_terbit.year + 5, day=28)

    from .models_penandatangan import ProfilPenandatangan
    profil = ProfilPenandatangan.get_aktif()
    volume_produksi = formulir.volume_produksi.all()

    html_str = render_to_string('admin/core/sertifikat_produk.html', {
        'formulir': formulir,
        'evaluasi': evaluasi,
        'tanggal_terbit': tanggal_terbit,
        'tanggal_berakhir': tanggal_berakhir,
        'volume_produksi': volume_produksi,
        'profil': profil,
        'for_pdf': True,
    })

    font_config = FontConfiguration()
    base_url = f"http://localhost:{getattr(settings, 'PORT', 8001)}"
    html = HTML(string=html_str, base_url=settings.BASE_DIR)
    pdf_bytes = html.write_pdf(font_config=font_config)
    return pdf_bytes


def _nama_file_sertifikat(formulir, evaluasi):
    """Buat nama file PDF yang bersih dan terstandar."""
    nama = re.sub(r'[^\w\s-]', '', formulir.nama_perusahaan).strip()
    nama = re.sub(r'\s+', '_', nama)
    nomor = re.sub(r'[^\w-]', '_', evaluasi.nomor_sertifikat or 'NO_NOMOR')
    tahun = date.today().year
    return f"SERTIFIKAT_{nomor}_{nama}_{tahun}.pdf"


def _kirim_via_sftp(pdf_bytes, nama_file):
    """Kirim bytes PDF ke server SFTP. Return (True, pesan) atau (False, pesan_error)."""
    import paramiko
    from .models_konfigurasi import KonfigurasiSFTP

    cfg = KonfigurasiSFTP.load()
    host = cfg.host
    port = cfg.port
    username = cfg.username
    password = cfg.password
    key_path = cfg.private_key_path
    remote_dir = cfg.remote_dir.rstrip('/') + '/'
    timeout = cfg.timeout

    if not host:
        return False, 'Konfigurasi SFTP belum diisi. Isi melalui menu Konfigurasi Server SFTP di admin.'

    try:
        transport = paramiko.Transport((host, port))
        transport.connect_timeout = timeout

        if key_path and os.path.exists(key_path):
            pkey = paramiko.RSAKey.from_private_key_file(key_path)
            transport.connect(username=username, pkey=pkey)
        elif password:
            transport.connect(username=username, password=password)
        else:
            return False, 'Kredensial SFTP tidak lengkap (tidak ada password atau private key).'

        sftp = paramiko.SFTPClient.from_transport(transport)

        # Pastikan direktori tujuan ada
        try:
            sftp.stat(remote_dir)
        except FileNotFoundError:
            sftp.mkdir(remote_dir)

        remote_path = remote_dir + nama_file
        with io.BytesIO(pdf_bytes) as f:
            sftp.putfo(f, remote_path)

        sftp.close()
        transport.close()

        return True, f'File berhasil dikirim ke {host}:{remote_path}'

    except paramiko.AuthenticationException:
        return False, 'Autentikasi SFTP gagal. Periksa username/password/key.'
    except paramiko.SSHException as e:
        return False, f'Kesalahan koneksi SSH: {e}'
    except OSError as e:
        return False, f'Tidak dapat terhubung ke server {host}:{port} — {e}'
    except Exception as e:
        logger.exception('SFTP error')
        return False, f'Error tidak terduga: {e}'


@require_POST
@staff_member_required
def kirim_sertifikat_sftp(request, formulir_pk):
    """Generate PDF sertifikat dan kirim ke server SFTP."""
    formulir = get_object_or_404(FormulirPermohonan, pk=formulir_pk)
    evaluasi = get_object_or_404(EvaluasiAudit, formulir=formulir)

    if evaluasi.rekomendasi != EvaluasiAudit.Rekomendasi.TERBITKAN:
        return JsonResponse({'ok': False, 'pesan': 'Sertifikat hanya bisa dikirim jika rekomendasi sudah Terbitkan.'})

    try:
        pdf_bytes = _generate_sertifikat_pdf(formulir, evaluasi)
    except Exception as e:
        logger.exception('Gagal generate PDF sertifikat')
        return JsonResponse({'ok': False, 'pesan': f'Gagal membuat PDF: {e}'})

    nama_file = _nama_file_sertifikat(formulir, evaluasi)
    ok, pesan = _kirim_via_sftp(pdf_bytes, nama_file)

    now = timezone.now()
    if ok:
        evaluasi.sftp_terkirim_pada = now
        evaluasi.sftp_terkirim_oleh = request.user
        evaluasi.sftp_nama_file = nama_file
        evaluasi.sftp_status_terakhir = f'[{now.strftime("%d/%m/%Y %H:%M")}] BERHASIL — {pesan}'
        evaluasi.save(update_fields=[
            'sftp_terkirim_pada', 'sftp_terkirim_oleh',
            'sftp_nama_file', 'sftp_status_terakhir',
        ])
    else:
        evaluasi.sftp_status_terakhir = f'[{now.strftime("%d/%m/%Y %H:%M")}] GAGAL — {pesan}'
        evaluasi.save(update_fields=['sftp_status_terakhir'])

    return JsonResponse({
        'ok': ok,
        'pesan': pesan,
        'nama_file': nama_file if ok else '',
        'waktu': now.strftime('%d %b %Y %H:%M') if ok else '',
    })
