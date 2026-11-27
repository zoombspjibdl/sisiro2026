from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from .models_invoice import Invoice
from .models_form import FormulirPermohonan
from .models_pks import PerjanjianKerjaSama
from .models_tindakan import TindakanPerbaikan
from .models_audit import PenugasanAudit
from .models_penilaian import PenilaianKinerja


@login_required
def notif_admin_json(request):
    if not request.user.is_staff:
        return JsonResponse({'notifikasi': [], 'count': 0})

    events = []

    # 1. Formulir baru diajukan
    for f in FormulirPermohonan.objects.filter(status='DIAJUKAN').order_by('-dibuat_pada')[:20]:
        events.append({
            'waktu': f.diperbarui_pada,
            'tipe': 'formulir_baru',
            'icon': 'mdi-clipboard-text-outline',
            'warna': '#059669',
            'judul': 'Permohonan baru diajukan',
            'pesan': f'{f.nama_perusahaan} — {f.get_jenis_industri_display()}',
            'url': f'/admin/core/formulirpermohonan/{f.pk}/change/',
            'label_waktu': f.diperbarui_pada.strftime('%d %b %Y, %H:%M'),
        })

    # 2. Bukti bayar diunggah (belum dikonfirmasi)
    for inv in Invoice.objects.filter(status_bayar='DIBAYAR').select_related('formulir'):
        waktu = inv.bukti_diunggah_pada or inv.diunggah_pada
        events.append({
            'waktu': waktu,
            'tipe': 'bukti_bayar',
            'icon': 'mdi-credit-card-outline',
            'warna': '#1d4ed8',
            'judul': 'Bukti bayar diterima',
            'pesan': f'{inv.formulir.nama_perusahaan} — menunggu konfirmasi pembayaran.',
            'url': f'/admin/core/invoice/{inv.pk}/change/',
            'label_waktu': waktu.strftime('%d %b %Y, %H:%M'),
        })

    # 3. PKS sudah ditandatangani pemohon
    for pks in PerjanjianKerjaSama.objects.filter(status='DITANDATANGANI').select_related('formulir'):
        waktu = pks.ttd_diunggah_pada or pks.diunggah_pada
        events.append({
            'waktu': waktu,
            'tipe': 'pks_ttd',
            'icon': 'mdi-file-document-outline',
            'warna': '#7c3aed',
            'judul': 'PKS sudah ditandatangani',
            'pesan': f'{pks.formulir.nama_perusahaan} — dokumen TTD telah dikirim pemohon.',
            'url': f'/admin/core/perjanjiankerjasama/{pks.pk}/change/',
            'label_waktu': waktu.strftime('%d %b %Y, %H:%M'),
        })

    # 4. Tindakan perbaikan diajukan pemohon
    for tp in TindakanPerbaikan.objects.filter(status='DIAJUKAN').select_related('item__checklist__penugasan__formulir'):
        waktu = tp.diajukan_pada or tp.item.checklist.penugasan.dibuat_pada
        nama = tp.item.checklist.penugasan.formulir.nama_perusahaan
        events.append({
            'waktu': waktu,
            'tipe': 'tindakan',
            'icon': 'mdi-wrench-outline',
            'warna': '#dc2626',
            'judul': 'Tindakan perbaikan diajukan',
            'pesan': f'{nama} — Klausul {tp.item.id_klausul} menunggu verifikasi.',
            'url': f'/admin/core/tindakanperbaikan/{tp.pk}/change/',
            'label_waktu': waktu.strftime('%d %b %Y, %H:%M'),
        })

    # 5. BA sudah diupload PPC (ditandatangani)
    from .models_berita_acara import BeritaAcaraPenerimaanContoh
    for ba in BeritaAcaraPenerimaanContoh.objects.filter(
        file_ba_ttd__isnull=False, file_ba_ttd_diunggah__isnull=False
    ).select_related('penugasan__formulir').exclude(file_ba_ttd=''):
        waktu = ba.file_ba_ttd_diunggah
        events.append({
            'waktu': waktu,
            'tipe': 'ba_ttd',
            'icon': 'mdi-paperclip',
            'warna': '#059669',
            'judul': 'BA ditandatangani telah diupload PPC',
            'pesan': f'{ba.penugasan.formulir.nama_perusahaan} — file BA siap diarsipkan.',
            'url': f'/penugasan/{ba.penugasan.pk}/detail/',
            'label_waktu': waktu.strftime('%d %b %Y, %H:%M'),
        })

    # 6. Penilaian kinerja baru dari pemohon
    for penilaian in PenilaianKinerja.objects.filter(sudah_diisi=True).select_related('penugasan__formulir'):
        waktu = penilaian.diperbarui_pada
        nama = penilaian.penugasan.formulir.nama_perusahaan
        events.append({
            'waktu': waktu,
            'tipe': 'penilaian_baru',
            'icon': 'mdi-star-outline',
            'warna': '#7c3aed',
            'judul': 'Penilaian kinerja auditor diterima',
            'pesan': f'{nama} — {penilaian.nama_penilai or "Pemohon"} telah mengisi form penilaian.',
            'url': f'/penilaian/{penilaian.penugasan.pk}/cetak/',
            'label_waktu': waktu.strftime('%d %b %Y, %H:%M'),
        })

    events.sort(key=lambda x: x['waktu'], reverse=True)
    notifikasi = [{k: v for k, v in e.items() if k != 'waktu'} for e in events]
    return JsonResponse({'notifikasi': notifikasi, 'count': len(notifikasi)})


@login_required
def notif_auditor_json(request):
    from django.db import models as db_models
    user = request.user
    if not (user.is_authenticated and getattr(user, 'role', None) == 'AUDITOR'):
        return JsonResponse({'notifikasi': [], 'count': 0})

    events = []

    # 1. Penugasan baru (DIJADWALKAN) yang belum pernah dibuka
    penugasan_qs = PenugasanAudit.objects.filter(
        db_models.Q(lead_auditor=user) | db_models.Q(auditor=user)
    ).distinct().select_related('formulir')

    for p in penugasan_qs.filter(status='DIJADWALKAN'):
        tgl = p.tanggal_audit.strftime('%d %b %Y') if p.tanggal_audit else '—'
        events.append({
            'waktu': p.dibuat_pada,
            'tipe': 'penugasan_baru',
            'icon': 'mdi-clipboard-text-outline',
            'warna': '#1d4ed8',
            'judul': 'Penugasan audit baru',
            'pesan': f'{p.formulir.nama_perusahaan} — Jadwal: {tgl}',
            'url': f'/penugasan/{p.pk}/detail/',
            'label_waktu': p.dibuat_pada.strftime('%d %b %Y, %H:%M'),
        })

    # 2. Penugasan sedang berlangsung
    for p in penugasan_qs.filter(status='BERLANGSUNG'):
        events.append({
            'waktu': p.diperbarui_pada,
            'tipe': 'audit_berlangsung',
            'icon': 'mdi-play-circle-outline',
            'warna': '#0891b2',
            'judul': 'Audit sedang berlangsung',
            'pesan': f'{p.formulir.nama_perusahaan} — segera isi checklist.',
            'url': f'/checklist/{p.pk}/',
            'label_waktu': p.diperbarui_pada.strftime('%d %b %Y, %H:%M'),
        })

    # 3. Checklist masih DRAFT (belum dikunci)
    for p in penugasan_qs:
        try:
            checklist = p.checklist_iso
            if checklist.kesimpulan == 'DRAFT':
                events.append({
                    'waktu': checklist.diperbarui_pada,
                    'tipe': 'checklist_draft',
                    'icon': 'mdi-pencil-outline',
                    'warna': '#f59e0b',
                    'judul': 'Checklist belum selesai',
                    'pesan': f'{p.formulir.nama_perusahaan} — checklist masih dalam status draft.',
                    'url': f'/checklist/{p.pk}/',
                    'label_waktu': checklist.diperbarui_pada.strftime('%d %b %Y, %H:%M'),
                })
        except Exception:
            pass

    # 4. Tindakan perbaikan diajukan pemohon — perlu diverifikasi auditor
    for tp in TindakanPerbaikan.objects.filter(
        status='DIAJUKAN',
        item__checklist__penugasan__in=penugasan_qs,
    ).select_related('item__checklist__penugasan__formulir'):
        p = tp.item.checklist.penugasan
        waktu = tp.diajukan_pada or p.dibuat_pada
        events.append({
            'waktu': waktu,
            'tipe': 'tindakan_diajukan',
            'icon': 'mdi-wrench-outline',
            'warna': '#dc2626',
            'judul': 'Tindakan perbaikan perlu diverifikasi',
            'pesan': f'{p.formulir.nama_perusahaan} — Klausul {tp.item.id_klausul}',
            'url': f'/tindakan-perbaikan/{p.pk}/',
            'label_waktu': waktu.strftime('%d %b %Y, %H:%M'),
        })

    events.sort(key=lambda x: x['waktu'], reverse=True)
    notifikasi = [{k: v for k, v in e.items() if k != 'waktu'} for e in events]
    return JsonResponse({'notifikasi': notifikasi, 'count': len(notifikasi)})


@login_required
def notif_ppc_json(request):
    user = request.user
    if not (user.is_authenticated and getattr(user, 'role', None) == 'PPC'):
        return JsonResponse({'notifikasi': [], 'count': 0})

    events = []
    penugasan_qs = PenugasanAudit.objects.all().select_related('formulir')

    # 1. Penugasan dijadwalkan — perlu isi berita acara
    for p in penugasan_qs.filter(status='DIJADWALKAN'):
        tgl = p.tanggal_sampel.strftime('%d %b %Y') if p.tanggal_sampel else (
              p.tanggal_audit.strftime('%d %b %Y') if p.tanggal_audit else '—')
        try:
            ba_ada = bool(p.berita_acara_contoh.nomor_a)
        except Exception:
            ba_ada = False
        events.append({
            'waktu': p.dibuat_pada,
            'tipe': 'penugasan_baru',
            'icon': 'mdi-clipboard-text-outline' if not ba_ada else 'mdi-check-circle-outline',
            'warna': '#1d4ed8' if not ba_ada else '#059669',
            'judul': 'Penugasan baru — isi Berita Acara' if not ba_ada else 'Berita Acara sudah diisi',
            'pesan': f'{p.formulir.nama_perusahaan} — Tgl Sampel: {tgl}',
            'url': f'/penugasan/{p.pk}/berita-acara/',
            'label_waktu': p.dibuat_pada.strftime('%d %b %Y, %H:%M'),
        })

    # 2. Penugasan berlangsung — siapkan label contoh
    for p in penugasan_qs.filter(status='BERLANGSUNG'):
        tgl = p.tanggal_sampel.strftime('%d %b %Y') if p.tanggal_sampel else '—'
        events.append({
            'waktu': p.diperbarui_pada,
            'tipe': 'audit_berlangsung',
            'icon': 'mdi-tag-outline',
            'warna': '#0891b2',
            'judul': 'Audit berlangsung — siapkan label contoh',
            'pesan': f'{p.formulir.nama_perusahaan} — Tgl Sampel: {tgl}',
            'url': f'/penugasan/{p.pk}/label-contoh/cetak/',
            'label_waktu': p.diperbarui_pada.strftime('%d %b %Y, %H:%M'),
        })

    events.sort(key=lambda x: x['waktu'], reverse=True)
    notifikasi = [{k: v for k, v in e.items() if k != 'waktu'} for e in events]
    return JsonResponse({'notifikasi': notifikasi, 'count': len(notifikasi)})
