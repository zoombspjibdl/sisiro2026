"""
Utility notifikasi WhatsApp via CloudLinkd Gateway.
Endpoint: POST <api_url>/send-message
Params  : api_key, sender, number, message
"""
import re
import logging
import requests

logger = logging.getLogger(__name__)


def _normalize_number(nomor: str) -> str:
    """Ubah nomor lokal (08xx) ke format internasional (628xx)."""
    nomor = re.sub(r'\D', '', nomor)
    if nomor.startswith('0'):
        nomor = '62' + nomor[1:]
    elif not nomor.startswith('62'):
        nomor = '62' + nomor
    return nomor


def _event_aktif(event_field: str) -> bool:
    """Cek apakah gateway aktif DAN checkbox event tertentu dicentang."""
    from .models_wa import KonfigurasiWAGateway
    cfg = KonfigurasiWAGateway.load()
    if not cfg.aktif:
        return False
    return bool(getattr(cfg, event_field, True))


def kirim_wa(nomor: str, pesan: str) -> bool:
    """Kirim pesan WA. Return True jika berhasil."""
    if not nomor or not nomor.strip():
        return False
    try:
        from .models_wa import KonfigurasiWAGateway
        cfg = KonfigurasiWAGateway.load()
        if not cfg.aktif or not cfg.token_pengirim or not cfg.api_key:
            return False

        resp = requests.post(
            f"{cfg.api_url.rstrip('/')}/send-message",
            data={
                'api_key': cfg.api_key,
                'sender': cfg.token_pengirim,
                'number': _normalize_number(nomor),
                'message': pesan,
            },
            timeout=10,
        )
        data = resp.json()
        if not data.get('status'):
            logger.warning(f'WA gagal ke {nomor}: {data.get("msg")}')
            return False
        return True
    except Exception as e:
        logger.error(f'WA error ke {nomor}: {e}')
        return False


# ── Template pesan ──────────────────────────────────────────────────────────

def notif_permohonan_diterima(formulir):
    if not _event_aktif('notif_permohonan_diterima'):
        return False
    pesan = (
        f"*[SISIRO - BSPJI Bandar Lampung]*\n\n"
        f"Halo *{formulir.nama_pemohon}*,\n\n"
        f"Permohonan sertifikasi *{formulir.nama_perusahaan}* telah kami terima "
        f"dan sedang dalam proses verifikasi.\n\n"
        f"Kami akan menghubungi Anda kembali setelah verifikasi selesai.\n\n"
        f"Terima kasih."
    )
    return kirim_wa(formulir.telepon_pemohon, pesan)


def notif_permohonan_disetujui(formulir):
    if not _event_aktif('notif_permohonan_disetujui_ditolak'):
        return False
    pesan = (
        f"*[SISIRO - BSPJI Bandar Lampung]*\n\n"
        f"Halo *{formulir.nama_pemohon}*,\n\n"
        f"Permohonan sertifikasi *{formulir.nama_perusahaan}* telah *disetujui*.\n\n"
        f"Silakan upload dokumen pendukung dan tunggu invoice pembayaran dari kami.\n\n"
        f"Info lebih lanjut: http://36.91.220.133:8001"
    )
    return kirim_wa(formulir.telepon_pemohon, pesan)


def notif_permohonan_ditolak(formulir):
    if not _event_aktif('notif_permohonan_disetujui_ditolak'):
        return False
    catatan = formulir.catatan_verifikator or '-'
    pesan = (
        f"*[SISIRO - BSPJI Bandar Lampung]*\n\n"
        f"Halo *{formulir.nama_pemohon}*,\n\n"
        f"Mohon maaf, permohonan sertifikasi *{formulir.nama_perusahaan}* "
        f"tidak dapat kami proses.\n\n"
        f"*Catatan:* {catatan}\n\n"
        f"Silakan hubungi kami untuk informasi lebih lanjut."
    )
    return kirim_wa(formulir.telepon_pemohon, pesan)


def notif_invoice_tersedia(invoice):
    if not _event_aktif('notif_invoice_tersedia'):
        return False
    f = invoice.formulir
    pesan = (
        f"*[SISIRO - BSPJI Bandar Lampung]*\n\n"
        f"Halo *{f.nama_pemohon}*,\n\n"
        f"Invoice pembayaran untuk *{f.nama_perusahaan}* telah tersedia.\n\n"
        f"Silakan login dan lakukan pembayaran sesuai invoice.\n"
        f"http://36.91.220.133:8001"
    )
    return kirim_wa(f.telepon_pemohon, pesan)


def notif_invoice_dikonfirmasi(invoice):
    if not _event_aktif('notif_pembayaran_dikonfirmasi'):
        return False
    f = invoice.formulir
    pesan = (
        f"*[SISIRO - BSPJI Bandar Lampung]*\n\n"
        f"Halo *{f.nama_pemohon}*,\n\n"
        f"Pembayaran untuk *{f.nama_perusahaan}* telah *dikonfirmasi*.\n\n"
        f"Proses sertifikasi akan dilanjutkan ke tahap berikutnya."
    )
    return kirim_wa(f.telepon_pemohon, pesan)


def notif_pks_tersedia(pks):
    if not _event_aktif('notif_pks_tersedia'):
        return False
    f = pks.formulir
    pesan = (
        f"*[SISIRO - BSPJI Bandar Lampung]*\n\n"
        f"Halo *{f.nama_pemohon}*,\n\n"
        f"Dokumen PKS (Perjanjian Kerja Sama) untuk *{f.nama_perusahaan}* "
        f"telah tersedia.\n\n"
        f"Silakan unduh, tandatangani, dan upload kembali melalui:\n"
        f"http://36.91.220.133:8001"
    )
    return kirim_wa(f.telepon_pemohon, pesan)


def notif_audit_dijadwalkan(penugasan):
    if not _event_aktif('notif_audit_dijadwalkan'):
        return False
    f = penugasan.formulir
    tgl = penugasan.tanggal_audit.strftime('%d %B %Y') if penugasan.tanggal_audit else '-'
    pesan = (
        f"*[SISIRO - BSPJI Bandar Lampung]*\n\n"
        f"Halo *{f.nama_pemohon}*,\n\n"
        f"Audit untuk *{f.nama_perusahaan}* telah dijadwalkan pada *{tgl}*.\n\n"
        f"Harap mempersiapkan dokumen dan lokasi audit. Terima kasih."
    )
    return kirim_wa(f.telepon_pemohon, pesan)


def notif_sertifikat_terbit(formulir):
    if not _event_aktif('notif_sertifikat_terbit'):
        return False
    pesan = (
        f"*[SISIRO - BSPJI Bandar Lampung]*\n\n"
        f"Halo *{formulir.nama_pemohon}*,\n\n"
        f"Selamat! Sertifikat SNI untuk *{formulir.nama_perusahaan}* "
        f"telah *diterbitkan*.\n\n"
        f"Silakan login untuk mengunduh sertifikat Anda:\n"
        f"http://36.91.220.133:8001"
    )
    return kirim_wa(formulir.telepon_pemohon, pesan)


def notif_tindakan_diverifikasi(tindakan, diterima: bool):
    if not _event_aktif('notif_tindakan_diverifikasi'):
        return False
    try:
        item = tindakan.checklist_item
        penugasan = item.checklist.penugasan
        f = penugasan.formulir
    except Exception:
        return False
    status_txt = 'diterima' if diterima else 'ditolak — perlu revisi'
    pesan = (
        f"*[SISIRO - BSPJI Bandar Lampung]*\n\n"
        f"Halo *{f.nama_pemohon}*,\n\n"
        f"Tindakan perbaikan Klausul *{item.id_klausul}* "
        f"untuk *{f.nama_perusahaan}* telah *{status_txt}*.\n\n"
        f"Silakan cek detail di: http://36.91.220.133:8001"
    )
    return kirim_wa(f.telepon_pemohon, pesan)


def notif_pendaftaran_baru(user):
    """Kirim notif ke semua PIC Operasional saat ada pendaftar baru."""
    if not _event_aktif('notif_pendaftaran_baru_pic'):
        return 0
    from django.contrib.auth import get_user_model
    User = get_user_model()
    pics = User.objects.filter(role='PIC_OPERASIONAL', is_active=True, no_hp__gt='')
    nama = user.get_full_name() or user.username
    pesan = (
        f"*[SISIRO - BSPJI Bandar Lampung]*\n\n"
        f"Terdapat *pendaftar baru* yang memerlukan perhatian:\n\n"
        f"*Nama:* {nama}\n"
        f"*Username:* {user.username}\n"
        f"*Email:* {user.email or '-'}\n\n"
        f"Silakan pantau di dashboard admin:\n"
        f"http://36.91.220.133:8001/admin/core/formulirpermohonan/"
    )
    sent = 0
    for pic in pics:
        if kirim_wa(pic.no_hp, pesan):
            sent += 1
    return sent


def notif_penugasan_ke_auditor(penugasan):
    """Kirim notif penugasan baru ke tim auditor + semua PPC aktif."""
    if not _event_aktif('notif_penugasan_auditor'):
        return 0
    from django.contrib.auth import get_user_model
    User = get_user_model()

    f = penugasan.formulir
    tgl = penugasan.tanggal_audit.strftime('%d %B %Y') if penugasan.tanggal_audit else '-'
    tgl_sampel = penugasan.tanggal_sampel.strftime('%d %B %Y') if penugasan.tanggal_sampel else '-'
    standar = f.get_jenis_standar_display() if hasattr(f, 'get_jenis_standar_display') else '-'
    pesan = (
        "*[SISIRO - BSPJI Bandar Lampung]*\n\n"
        "Anda mendapat *penugasan audit baru*:\n\n"
        f"*Perusahaan:* {f.nama_perusahaan}\n"
        f"*Standar:* {standar}\n"
        f"*Tanggal Audit:* {tgl}\n"
        f"*Pengambilan Contoh:* {tgl_sampel}\n"
        f"*Lokasi:* {penugasan.lokasi_audit or '-'}\n\n"
        "Silakan cek detail penugasan di:\n"
        f"http://36.91.220.133:8001/penugasan/{penugasan.pk}/detail/"
    )

    penerima = set()
    if penugasan.lead_auditor_id and penugasan.lead_auditor.no_hp:
        penerima.add(penugasan.lead_auditor.no_hp)
    for u in penugasan.auditor.all():
        if u.no_hp:
            penerima.add(u.no_hp)
    for u in User.objects.filter(role='PPC', is_active=True).exclude(no_hp=''):
        penerima.add(u.no_hp)

    sent = 0
    for nomor in penerima:
        if kirim_wa(nomor, pesan):
            sent += 1
    return sent


def notif_bukti_tindakan_ke_auditor(tindakan):
    """Kirim notif ke tim auditor saat pemohon mengajukan bukti tindakan perbaikan."""
    if not _event_aktif('notif_bukti_tindakan_auditor'):
        return 0
    try:
        item = tindakan.checklist_item
        penugasan = item.checklist.penugasan
        f = penugasan.formulir
    except Exception:
        return 0

    klausul = getattr(item, 'id_klausul', '') or str(item)
    hasil = getattr(item, 'hasil_label', '') or getattr(item, 'hasil', '-') or '-'
    pesan = (
        "*[SISIRO - BSPJI Bandar Lampung]*\n\n"
        f"*{f.nama_perusahaan}* telah mengajukan *bukti tindakan perbaikan*:\n\n"
        f"*Klausul:* {klausul}\n"
        f"*Jenis Temuan:* {hasil}\n\n"
        "Silakan verifikasi di:\n"
        "http://36.91.220.133:8001/admin/core/tindakanperbaikan/"
    )

    penerima = set()
    if penugasan.lead_auditor_id and penugasan.lead_auditor.no_hp:
        penerima.add(penugasan.lead_auditor.no_hp)
    for u in penugasan.auditor.all():
        if u.no_hp:
            penerima.add(u.no_hp)

    sent = 0
    for nomor in penerima:
        if kirim_wa(nomor, pesan):
            sent += 1
    return sent


def notif_surveilen_bulanan(formulir, tgl_batas):
    """Pengingat bulanan: ajukan surveilen sebelum batas waktu."""
    if not _event_aktif('notif_pengingat_bulanan'):
        return False
    tgl_terbit = formulir.tanggal_terbit_sertifikat.strftime('%d %B %Y')
    batas = tgl_batas.strftime('%d %B %Y')
    pesan = (
        "*[SISIRO - BSPJI Bandar Lampung]*\n\n"
        f"Yth. *{formulir.nama_pemohon}*,\n\n"
        "Ini adalah *pengingat bulanan* sertifikasi SNI Anda:\n\n"
        f"*Perusahaan:* {formulir.nama_perusahaan}\n"
        f"*Sertifikat terbit:* {tgl_terbit}\n"
        f"*Batas Surveilen:* {batas}\n\n"
        "Segera ajukan permohonan *Surveilen* agar sertifikat SNI Anda tetap berlaku:\n"
        "http://36.91.220.133:8001/formulir/daftar/\n\n"
        "Terima kasih."
    )
    return kirim_wa(formulir.telepon_pemohon, pesan)


def notif_resertifikasi_bulanan(formulir, tgl_kadaluarsa, sisa_bulan):
    """Pengingat bulanan: sertifikat mendekati kadaluarsa."""
    if not _event_aktif('notif_pengingat_bulanan'):
        return False
    kadaluarsa = tgl_kadaluarsa.strftime('%d %B %Y')
    pesan = (
        "*[SISIRO - BSPJI Bandar Lampung]*\n\n"
        f"Yth. *{formulir.nama_pemohon}*,\n\n"
        "Ini adalah *pengingat bulanan* sertifikasi SNI Anda:\n\n"
        f"*Perusahaan:* {formulir.nama_perusahaan}\n"
        f"*Sertifikat berlaku hingga:* {kadaluarsa}\n"
        f"*Sisa waktu:* {sisa_bulan} bulan lagi\n\n"
        "Segera ajukan *Resertifikasi* sebelum sertifikat SNI Anda kadaluarsa:\n"
        "http://36.91.220.133:8001/formulir/daftar/\n\n"
        "Terima kasih."
    )
    return kirim_wa(formulir.telepon_pemohon, pesan)
