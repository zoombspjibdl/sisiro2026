from django.utils import timezone as tz
from datetime import date
from dateutil.relativedelta import relativedelta
from .models_invoice import Invoice
from .models_form import FormulirPermohonan
from .models_pks import PerjanjianKerjaSama
from .models_audit import PenugasanAudit
from .models_tindakan import HasilAuditUpload, TindakanPerbaikan
from .models_evaluasi import EvaluasiAudit
from .models_penilaian import PenilaianKinerja


def notifikasi_user(request):
    if not request.user.is_authenticated or request.user.is_staff:
        return {'notifikasi_list': [], 'notifikasi_count': 0}

    events = []

    # 1. Invoice belum dibayar
    for inv in Invoice.objects.filter(formulir__pemohon=request.user, status_bayar='MENUNGGU').select_related('formulir'):
        events.append({'waktu': inv.diunggah_pada, 'tipe': 'invoice', 'icon': 'mdi-receipt-text-outline', 'warna': '#22c55e',
            'judul': 'Invoice tersedia',
            'pesan': f'{inv.formulir.nama_perusahaan} — unduh dan upload bukti bayar.',
            'url': inv.file_invoice.url if inv.file_invoice else '#', 'pk': inv.formulir.pk})

    # 2. Pembayaran dikonfirmasi
    for inv in Invoice.objects.filter(formulir__pemohon=request.user, status_bayar='DIKONFIRMASI').select_related('formulir'):
        events.append({'waktu': inv.diunggah_pada, 'tipe': 'konfirmasi', 'icon': 'mdi-check-circle-outline', 'warna': '#1d4ed8',
            'judul': 'Pembayaran dikonfirmasi',
            'pesan': f'{inv.formulir.nama_perusahaan} — pembayaran Anda telah diverifikasi.',
            'url': '#', 'pk': inv.formulir.pk})

    # 3. PKS tersedia
    for pks in PerjanjianKerjaSama.objects.filter(formulir__pemohon=request.user, status='MENUNGGU_TTD').select_related('formulir'):
        events.append({'waktu': pks.diunggah_pada, 'tipe': 'pks', 'icon': 'mdi-file-document-outline', 'warna': '#7c3aed',
            'judul': 'Dokumen PKS tersedia',
            'pesan': f'{pks.formulir.nama_perusahaan} — unduh, tandatangani, dan upload kembali.',
            'url': pks.file_pks.url if pks.file_pks else '#', 'pk': pks.formulir.pk})

    # 4. PKS selesai
    for pks in PerjanjianKerjaSama.objects.filter(formulir__pemohon=request.user, status='SELESAI').select_related('formulir'):
        events.append({'waktu': pks.diunggah_pada, 'tipe': 'pks_selesai', 'icon': 'mdi-handshake-outline', 'warna': '#059669',
            'judul': 'PKS dikonfirmasi',
            'pesan': f'{pks.formulir.nama_perusahaan} — perjanjian kerja sama selesai.',
            'url': '#', 'pk': pks.formulir.pk})

    # 5. Audit dijadwalkan / berlangsung
    for audit in PenugasanAudit.objects.filter(formulir__pemohon=request.user, status__in=['DIJADWALKAN', 'BERLANGSUNG']).select_related('formulir'):
        tgl = audit.tanggal_audit.strftime('%d %b %Y') if audit.tanggal_audit else '—'
        events.append({'waktu': audit.dibuat_pada, 'tipe': 'audit',
            'icon': 'mdi-magnify' if audit.status == 'DIJADWALKAN' else '▶', 'warna': '#0891b2',
            'judul': f'{"Audit dijadwalkan" if audit.status == "DIJADWALKAN" else "Audit berlangsung"} — {audit.formulir.nama_perusahaan}',
            'pesan': f'Tanggal: {tgl} | Auditor: {audit.daftar_auditor()}',
            'url': '#', 'pk': audit.formulir.pk})

    # 5b. Tindakan perbaikan diperlukan
    for audit in PenugasanAudit.objects.filter(formulir__pemohon=request.user).select_related('formulir'):
        try:
            hasil = audit.hasil_audit
            try:
                checklist = audit.checklist_iso
                temuan_belum = checklist.items.filter(hasil__in=['MINOR', 'MAJOR', 'OBSERVASI']).exclude(
                    tindakan_perbaikan__status__in=['DIAJUKAN', 'DITERIMA']).count()
                if temuan_belum > 0:
                    events.append({'waktu': hasil.diunggah_pada, 'tipe': 'tindakan', 'icon': 'mdi-clipboard-text-outline', 'warna': '#dc2626',
                        'judul': f'Tindakan perbaikan diperlukan — {audit.formulir.nama_perusahaan}',
                        'pesan': f'{temuan_belum} temuan belum ditindaklanjuti.',
                        'url': f'/tindakan-perbaikan/{audit.pk}/', 'pk': audit.formulir.pk})
            except Exception:
                pass
        except HasilAuditUpload.DoesNotExist:
            pass

    # 5c. Tindakan perbaikan ditolak
    for tp in TindakanPerbaikan.objects.filter(item__checklist__penugasan__formulir__pemohon=request.user, status='DITOLAK').select_related('item__checklist__penugasan__formulir'):
        f = tp.item.checklist.penugasan.formulir
        events.append({'waktu': tp.diverifikasi_pada or tp.item.checklist.penugasan.dibuat_pada,
            'tipe': 'revisi', 'icon': 'mdi-refresh', 'warna': '#dc2626',
            'judul': f'Tindakan perbaikan perlu direvisi — {f.nama_perusahaan}',
            'pesan': f'Klausul {tp.item.id_klausul}: {tp.catatan_verifikator[:60] if tp.catatan_verifikator else "Perlu revisi"}',
            'url': f'/tindakan-perbaikan/{tp.item.checklist.penugasan.pk}/', 'pk': f.pk})

    # 5d. Hasil evaluasi
    for ev in EvaluasiAudit.objects.filter(formulir__pemohon=request.user, rekomendasi__in=['TERBITKAN', 'AUDIT_ULANG']).select_related('formulir'):
        waktu = ev.diperbarui_pada
        if ev.rekomendasi == 'TERBITKAN':
            events.append({'waktu': waktu, 'tipe': 'evaluasi_terbitkan', 'icon': 'mdi-trophy-outline', 'warna': '#059669',
                'judul': f'Sertifikat direkomendasikan — {ev.formulir.nama_perusahaan}',
                'pesan': 'Evaluasi audit selesai. Sertifikat SNI direkomendasikan untuk diterbitkan.',
                'url': '#', 'pk': ev.formulir.pk})
        else:
            events.append({'waktu': waktu, 'tipe': 'evaluasi_ulang', 'icon': 'mdi-refresh', 'warna': '#dc2626',
                'judul': f'Perlu audit ulang — {ev.formulir.nama_perusahaan}',
                'pesan': ev.kesimpulan_evaluasi[:80] if ev.kesimpulan_evaluasi else 'Silakan hubungi admin.',
                'url': '#', 'pk': ev.formulir.pk})

    # 5e. Penilaian kinerja auditor — audit selesai, belum dinilai
    for audit in PenugasanAudit.objects.filter(formulir__pemohon=request.user, status='SELESAI').select_related('formulir'):
        sudah_diisi = False
        try:
            sudah_diisi = audit.penilaian_kinerja.sudah_diisi
        except Exception:
            pass
        if not sudah_diisi:
            events.append({'waktu': audit.diperbarui_pada, 'tipe': 'penilaian', 'icon': 'mdi-star-outline', 'warna': '#7c3aed',
                'judul': 'Isi Penilaian Kinerja Auditor',
                'pesan': f'{audit.formulir.nama_perusahaan} — audit selesai, mohon isi form penilaian kinerja auditor.',
                'url': f'/penilaian/{audit.pk}/', 'pk': audit.formulir.pk})

    # 5f. Notifikasi masa berlaku sertifikat
    hari_ini = tz.now().date()
    for f in FormulirPermohonan.objects.filter(
        pemohon=request.user,
        status='TERBIT',
        tanggal_terbit_sertifikat__isnull=False,
    ).exclude(jenis_permohonan='SURVEILEN'):
        tgl_terbit = f.tanggal_terbit_sertifikat
        tgl_kadaluarsa = tgl_terbit + relativedelta(years=5)
        tgl_notif_resertifikasi = tgl_kadaluarsa - relativedelta(months=6)
        tgl_notif_surveilen = tgl_terbit + relativedelta(months=6)  # 6 bulan setelah terbit = notif surveilen

        sisa_hari_kadaluarsa = (tgl_kadaluarsa - hari_ini).days

        # Notifikasi surveilen — muncul 6 bulan setelah terbit s/d 1 tahun
        if tgl_notif_surveilen <= hari_ini <= tgl_terbit + relativedelta(years=1):
            events.append({
                'waktu': tz.now(),
                'tipe': 'surveilen',
                'icon': 'mdi-refresh',
                'warna': '#0891b2',
                'judul': 'Jadwal Surveilen Pertama',
                'pesan': f'{f.nama_perusahaan} — sertifikat terbit {tgl_terbit.strftime("%d %b %Y")}. Segera ajukan permohonan Surveilen.',
                'url': '/formulir/daftar/',
                'pk': f.pk,
            })

        # Notifikasi resertifikasi — muncul 6 bulan sebelum kadaluarsa
        if tgl_notif_resertifikasi <= hari_ini <= tgl_kadaluarsa:
            events.append({
                'waktu': tz.now(),
                'tipe': 'resertifikasi',
                'icon': 'mdi-alert-outline',
                'warna': '#dc2626' if sisa_hari_kadaluarsa <= 90 else '#f59e0b',
                'judul': f'Sertifikat Kadaluarsa {"dalam " + str(sisa_hari_kadaluarsa) + " hari" if sisa_hari_kadaluarsa > 0 else "HARI INI"}',
                'pesan': f'{f.nama_perusahaan} — berlaku s/d {tgl_kadaluarsa.strftime("%d %b %Y")}. Segera ajukan Resertifikasi.',
                'url': '/formulir/daftar/',
                'pk': f.pk,
            })

    # 6. Catatan verifikator
    for f in FormulirPermohonan.objects.filter(pemohon=request.user, status__in=['DIVERIFIKASI', 'DITOLAK']).exclude(catatan_verifikator=''):
        events.append({'waktu': f.diperbarui_pada, 'tipe': 'catatan', 'icon': 'mdi-comment-text-outline', 'warna': '#f59e0b',
            'judul': 'Catatan dari Verifikator',
            'pesan': f'{f.nama_perusahaan} — {f.catatan_verifikator[:80]}{"..." if len(f.catatan_verifikator) > 80 else ""}',
            'url': '/formulir/daftar/', 'pk': f.pk})

    # Urutkan terbaru dulu
    events.sort(key=lambda x: x['waktu'] or tz.now(), reverse=True)
    notifikasi = [{k: v for k, v in e.items() if k != 'waktu'} for e in events]

    return {
        'notifikasi_list': notifikasi,
        'notifikasi_count': len(notifikasi),
    }

def user_role_context(request):
    """Inject role flags ke semua template termasuk admin/unfold."""
    if not request.user.is_authenticated:
        return {'user_is_auditor': False, 'user_is_ppc': False}
    role = getattr(request.user, 'role', None)
    return {
        'user_is_auditor': role == 'AUDITOR',
        'user_is_ppc': role == 'PPC',
    }
