"""
Utilitas integrasi BSrE via subprocess curl.
Menggunakan --interface ppp0 agar traffic lewat VPN.
"""
import subprocess
import json
import logging
import os
import tempfile

logger = logging.getLogger(__name__)

BSRE_BASE_URL = 'http://10.1.0.243'
BSRE_USERNAME = 'BSPJIBL'
BSRE_PASSWORD = '@bSpJ1-L@mPuN9'

DEFAULT_NIK     = '1234567890123452'
DEFAULT_LINK_QR = 'https://bspjibandarlampung.kemenperin.go.id'

TTD_HALAMAN = 'pertama'
TTD_X       = '390'
TTD_Y       = '20'
TTD_WIDTH   = '110'
TTD_HEIGHT  = '110'


def _get_profil():
    try:
        from apps.core.models_penandatangan import ProfilPenandatangan
        return ProfilPenandatangan.get_aktif()
    except Exception:
        return None


def _curl_base():
    """Base curl command dengan auth dan interface ppp0."""
    return [
        'curl', '--silent', '--interface', 'ppp0',
        '--max-time', '30',
        '--connect-timeout', '10',
        '-u', f'{BSRE_USERNAME}:{BSRE_PASSWORD}',
    ]


def sign_pdf(file_path: str, passphrase: str) -> tuple[bool, bytes | str]:
    """
    Kirim PDF ke BSrE untuk ditandatangani digital.
    Returns: (True, bytes_pdf_signed) atau (False, pesan_error)
    """
    profil  = _get_profil()
    nik     = profil.nik_bsre if profil else DEFAULT_NIK
    link_qr = (profil.link_qr or DEFAULT_LINK_QR) if profil else DEFAULT_LINK_QR
    ttd_x   = str(profil.ttd_x) if profil else TTD_X
    ttd_y   = str(profil.ttd_y) if profil else TTD_Y
    ttd_w   = str(profil.ttd_w) if profil else TTD_WIDTH
    ttd_h   = str(profil.ttd_h) if profil else TTD_HEIGHT

    # Simpan output PDF ke file temp
    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp_out:
        tmp_out_path = tmp_out.name

    # File header untuk ambil id_dokumen jika response bukan PDF langsung
    with tempfile.NamedTemporaryFile(suffix='.txt', delete=False, mode='w') as tmp_hdr:
        tmp_hdr_path = tmp_hdr.name

    try:
        cmd = _curl_base() + [
            '-X', 'POST',
            '-F', f'file=@{file_path};type=application/pdf',
            '-F', f'nik={nik}',
            '-F', f'passphrase={passphrase}',
            '-F', 'tampilan=visible',
            '-F', 'image=false',
            '-F', f'linkQR={link_qr}',
            '-F', f'halaman={TTD_HALAMAN}',
            '-F', f'xAxis={ttd_x}',
            '-F', f'yAxis={ttd_y}',
            '-F', f'width={ttd_w}',
            '-F', f'height={ttd_h}',
            '-D', tmp_hdr_path,   # dump response headers
            '-o', tmp_out_path,   # output ke file
            '-w', '%{http_code}',
            f'{BSRE_BASE_URL}/api/sign/pdf',
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=35)
        http_code = result.stdout.strip()

        if http_code == '200':
            # Cek apakah output adalah PDF
            with open(tmp_out_path, 'rb') as f:
                content = f.read()

            if content[:4] == b'%PDF':
                return True, content

            # Bukan PDF — cek header id_dokumen
            id_dok = _parse_header(tmp_hdr_path, 'id_dokumen')
            if id_dok:
                return _download_signed(id_dok)

            # Coba parse sebagai JSON error
            try:
                msg = json.loads(content.decode('utf-8', errors='replace'))
                status_bsre = msg.get('status', '')
                message = msg.get('message', str(msg))
                if status_bsre == 'ISSUE':
                    return False, (
                        'Sertifikat BSrE Anda berstatus ISSUE (belum aktif). '
                        'Hubungi admin BSrE/BSSN untuk mengaktifkan sertifikat sebelum dapat digunakan TTD.'
                    )
                return False, message
            except Exception:
                return False, f'Response tidak dikenali: {content[:200]}'

        elif http_code == '400':
            try:
                with open(tmp_out_path, 'rb') as f:
                    msg = json.loads(f.read())
                return False, msg.get('message', 'Passphrase salah atau NIK tidak valid.')
            except Exception:
                return False, 'Passphrase salah atau NIK tidak valid.'

        elif http_code == '401':
            return False, 'Autentikasi API BSrE gagal. Cek username/password API.'

        elif http_code == '':
            stderr = result.stderr[:300] if result.stderr else 'Tidak ada output'
            return False, f'Tidak dapat terhubung ke server BSrE. Pastikan VPN aktif. ({stderr})'

        else:
            with open(tmp_out_path, 'rb') as f:
                body = f.read(300).decode('utf-8', errors='replace')
            return False, f'HTTP {http_code}: {body}'

    except subprocess.TimeoutExpired:
        return False, 'Koneksi ke BSrE timeout (>60 detik).'
    except FileNotFoundError:
        return False, 'File sertifikat tidak ditemukan di server.'
    except Exception as e:
        logger.exception('BSrE sign_pdf error')
        return False, str(e)
    finally:
        for p in [tmp_out_path, tmp_hdr_path]:
            try:
                os.unlink(p)
            except Exception:
                pass


def _download_signed(id_dokumen: str) -> tuple[bool, bytes | str]:
    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp:
        tmp_path = tmp.name
    try:
        cmd = _curl_base() + [
            '-o', tmp_path,
            '-w', '%{http_code}',
            f'{BSRE_BASE_URL}/api/sign/download/{id_dokumen}',
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.stdout.strip() == '200':
            with open(tmp_path, 'rb') as f:
                return True, f.read()
        return False, f'Download gagal HTTP {result.stdout.strip()}'
    except Exception as e:
        return False, str(e)
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


def _parse_header(header_file: str, key: str) -> str | None:
    """Cari nilai header dari file dump curl -D."""
    try:
        with open(header_file, 'r', errors='replace') as f:
            for line in f:
                if line.lower().startswith(key.lower() + ':'):
                    return line.split(':', 1)[1].strip()
    except Exception:
        pass
    return None


def cek_status_user(nik: str) -> dict:
    with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as tmp:
        tmp_path = tmp.name
    try:
        cmd = _curl_base() + [
            '-o', tmp_path,
            '-w', '%{http_code}',
            f'{BSRE_BASE_URL}/api/user/status/{nik}',
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        with open(tmp_path, 'r', errors='replace') as f:
            body = f.read()
        data = json.loads(body)
        data['_http_code'] = result.stdout.strip()
        return data
    except Exception as e:
        return {'error': str(e)}
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass
