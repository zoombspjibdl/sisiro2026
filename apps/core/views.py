from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from .models_form import FormulirPermohonan
from .forms import (
    FormulirSeksi1Form, FormulirSeksi2Form,
    FormulirSeksi3Form, FormulirSeksi4Form,
    FormulirTandaTanganForm,
    SertifikasiSebelumnyaFormSet, VolumeProduksiFormSet, MerekProdukFormSet,
    DokumenMutuFormSet,
    SignupForm, LoginForm,
)

SEKSI_FORMS = [
    ('seksi1', FormulirSeksi1Form),
    ('seksi2', FormulirSeksi2Form),
    ('seksi3', FormulirSeksi3Form),
    ('seksi4', FormulirSeksi4Form),
    ('ttd', FormulirTandaTanganForm),
]

SEKSI_LABELS = [
    'I. Keterangan Umum',
    'II. Lingkup Sertifikasi',
    'III. Tenaga Kerja',
    'IV. Pemasaran & Lain-lain',
    'Tanda Tangan',
]


# ===== AUTH =====

def signup_view(request):
    if request.user.is_authenticated:
        return redirect('formulir_daftar')
    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            try:
                from .utils_wa import notif_pendaftaran_baru
                notif_pendaftaran_baru(user)
            except Exception:
                pass
            messages.success(request, f'Akun berhasil dibuat. Selamat datang, {user.get_full_name() or user.username}!')
            return redirect('formulir_baru')
    else:
        form = SignupForm()
    return render(request, 'core/auth/signup.html', {'form': form})


def _staff_redirect(user):
    """Tentukan redirect URL berdasarkan role staff."""
    role = getattr(user, 'role', None)
    if role in ('AUDITOR', 'PPC'):
        return '/admin/core/penugasanaudit/'
    return '/admin/core/formulirpermohonan/'


def login_view(request):
    if request.user.is_authenticated:
        return redirect('formulir_daftar')
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        user_type = request.POST.get('user_type', 'pemohon')  # 'pemohon' atau 'admin'
        if form.is_valid():
            user = form.get_user()
            # Validasi kesesuaian tab dengan role user
            is_pemohon = (user.role == user.Role.PEMOHON and not user.is_staff)
            if user_type == 'pemohon' and not is_pemohon:
                messages.error(request, 'Akun ini bukan akun pemohon. Gunakan tab Admin / Petugas.')
                return render(request, 'core/auth/login.html', {'form': form, 'active_tab': user_type})
            if user_type == 'admin' and is_pemohon:
                messages.error(request, 'Akun ini bukan akun admin atau petugas. Gunakan tab Pemohon.')
                return render(request, 'core/auth/login.html', {'form': form, 'active_tab': user_type})
            login(request, user)
            next_url = request.GET.get('next', '')
            if next_url and 'formulirpermohonan' not in next_url:
                return redirect(next_url)
            if user.is_staff:
                return redirect(_staff_redirect(user))
            return redirect('formulir_daftar')
        else:
            messages.error(request, 'Username atau password salah.')
    else:
        user_type = 'pemohon'
        form = LoginForm()
    return render(request, 'core/auth/login.html', {'form': form, 'active_tab': user_type})


def logout_view(request):
    logout(request)
    return redirect('login')


# ===== FORMULIR MULTI-STEP =====

@login_required
def formulir_view(request, pk=None, step=0):
    if pk:
        instance = get_object_or_404(FormulirPermohonan, pk=pk)
        # Blokir akses jika bukan milik user ini dan bukan staff
        if not request.user.is_staff and instance.pemohon != request.user:
            messages.error(request, 'Anda tidak memiliki akses ke permohonan ini.')
            return redirect('formulir_daftar')
    else:
        instance = None

    step = int(step)
    step_key, FormClass = SEKSI_FORMS[step]
    is_last = step == len(SEKSI_FORMS) - 1

    formset = None
    formset2 = None
    formset3 = None
    formset4 = None

    if request.method == 'POST':
        form = FormClass(request.POST, request.FILES, instance=instance)
        if step == 0 and instance:
            formset = SertifikasiSebelumnyaFormSet(request.POST, instance=instance)
        if step == 1 and instance:
            formset3 = MerekProdukFormSet(request.POST, instance=instance)
            formset4 = DokumenMutuFormSet(request.POST, request.FILES, instance=instance)
        if step == 3 and instance:
            formset2 = VolumeProduksiFormSet(request.POST, instance=instance)

        form_valid = form.is_valid()
        fs_valid = (formset.is_valid() if formset else True)
        fs2_valid = (formset2.is_valid() if formset2 else True)
        fs3_valid = (formset3.is_valid() if formset3 else True)
        fs4_valid = (formset4.is_valid() if formset4 else True)

        if form_valid and fs_valid and fs2_valid and fs3_valid and fs4_valid:
            instance = form.save(commit=False)
            # Set pemohon saat pertama kali dibuat
            if not instance.pk:
                instance.pemohon = request.user
            instance.save()
            if hasattr(form, 'save_m2m'):
                form.save_m2m()
            if formset:
                formset.instance = instance
                formset.save()
            if formset2:
                formset2.instance = instance
                formset2.save()
            if formset3:
                formset3.instance = instance
                formset3.save()
            if formset4:
                formset4.instance = instance
                formset4.save()

            if is_last:
                instance.status = FormulirPermohonan.StatusFormulir.DIAJUKAN
                instance.save()
                from .utils_wa import notif_permohonan_diterima
                notif_permohonan_diterima(instance)
                messages.success(request, 'Formulir berhasil diajukan.')
                return redirect('formulir_sukses', pk=instance.pk)

            return redirect('formulir_step', pk=instance.pk, step=step + 1)
    else:
        form = FormClass(instance=instance)
        if step == 0 and instance:
            formset = SertifikasiSebelumnyaFormSet(instance=instance)
        if step == 1 and instance:
            formset3 = MerekProdukFormSet(instance=instance)
            formset4 = DokumenMutuFormSet(instance=instance)
        if step == 3 and instance:
            formset2 = VolumeProduksiFormSet(instance=instance)

    return render(request, 'core/formulir.html', {
        'form': form,
        'formset': formset,
        'formset2': formset2,
        'formset3': formset3,
        'formset4': formset4,
        'step': step,
        'step_labels': SEKSI_LABELS,
        'is_last': is_last,
        'instance': instance,
        'prev_step': step - 1 if step > 0 else None,
        'pk': instance.pk if instance else None,
    })


@login_required
def formulir_sukses(request, pk):
    formulir = get_object_or_404(FormulirPermohonan, pk=pk)
    if not request.user.is_staff and formulir.pemohon != request.user:
        return redirect('formulir_daftar')
    return render(request, 'core/formulir_sukses.html', {
        'pk': pk,
        'tracking_token': formulir.tracking_token,
    })


@login_required
def formulir_cetak(request, pk):
    f = get_object_or_404(FormulirPermohonan, pk=pk)
    if not request.user.is_staff and f.pemohon != request.user:
        messages.error(request, 'Anda tidak memiliki akses.')
        return redirect('formulir_daftar')
    return render(request, 'core/formulir_pdf.html', {'f': f})


@login_required
def surat_permohonan_cetak(request, pk):
    f = get_object_or_404(FormulirPermohonan, pk=pk)
    if not request.user.is_staff and f.pemohon != request.user:
        messages.error(request, 'Anda tidak memiliki akses.')
        return redirect('formulir_daftar')

    if f.jenis_permohonan == FormulirPermohonan.JenisPermohonan.RESERTIFIKASI:
        jenis_pilihan = 'resertifikasi'
    elif f.perluasan_ruang_lingkup or f.jenis_permohonan == FormulirPermohonan.JenisPermohonan.SURVEILEN_PERLUASAN:
        jenis_pilihan = 'penambahan'
    elif f.jenis_permohonan == FormulirPermohonan.JenisPermohonan.SERTIFIKASI_AWAL:
        jenis_pilihan = 'sertifikasi'
    else:
        jenis_pilihan = ''

    daftar_skema = [
        {'label': 'Produk (SNI)', 'checked': 'PRODUK_SNI' in f.daftar_standar_efektif},
        {'label': 'Sistem Manajemen Mutu ISO 9001:2015', 'checked': 'ISO9001' in f.daftar_standar_efektif},
        {'label': 'HACCP / Sistem Manajemen Keamanan Pangan ISO 22000:2018', 'checked': 'HACCP' in f.daftar_standar_efektif},
    ]

    context = {
        'f': f,
        'jenis_pilihan': jenis_pilihan,
        'daftar_skema': daftar_skema,
        'jumlah_lampiran': f.dokumen_pendukung.count(),
    }
    return render(request, 'core/surat_permohonan_pdf.html', context)


@login_required
def data_perusahaan_cetak(request, pk):
    f = get_object_or_404(FormulirPermohonan, pk=pk)
    if not request.user.is_staff and f.pemohon != request.user:
        messages.error(request, 'Anda tidak memiliki akses.')
        return redirect('formulir_daftar')

    efektif = f.daftar_standar_efektif

    jenis_sertifikasi_lengkap = [
        {'label': 'Sertifikasi Sistem Manajemen Mutu ISO 9001:2015', 'checked': 'ISO9001' in efektif},
        {'label': 'Sertifikasi Produk (SNI)', 'checked': 'PRODUK_SNI' in efektif},
        {'label': 'Sertifikasi HACCP', 'checked': 'HACCP' in efektif},
        {'label': 'Sertifikasi Sistem Manajemen Keamanan Pangan 22000:2018', 'checked': False},
        {'label': 'Sertifikasi Sistem Manajemen Mutu Lingkungan 14000:2018', 'checked': False},
    ]

    rl_names = list(f.ruang_lingkup_sni.values_list('nama', flat=True))
    standar_produk = ', '.join(rl_names) if rl_names else ('SNI' if 'PRODUK_SNI' in efektif else '-')
    sistem_manajemen_labels = [
        label for kode, label in [('ISO9001', 'ISO 9001:2015'), ('HACCP', 'HACCP')]
        if kode in efektif
    ]

    context = {
        'f': f,
        'jenis_sertifikasi_lengkap': jenis_sertifikasi_lengkap,
        'standar_produk': standar_produk,
        'sistem_manajemen': ', '.join(sistem_manajemen_labels) or '-',
        'jumlah_lampiran': f.dokumen_pendukung.count(),
    }
    return render(request, 'core/data_perusahaan_pdf.html', context)


@login_required
def formulir_daftar(request):
    if request.user.is_staff:
        return redirect(_staff_redirect(request.user))
    formulir_list = FormulirPermohonan.objects.filter(pemohon=request.user).select_related('pemohon').prefetch_related('invoice', 'pks', 'penugasan_audit', 'penugasan_audit__hasil_audit', 'evaluasi_audit').order_by('-dibuat_pada')

    # Hitung info sertifikat aktif untuk banner countdown — query terpisah
    from django.utils import timezone
    from dateutil.relativedelta import relativedelta
    hari_ini = timezone.now().date()
    sertifikat_alerts = []
    for f in FormulirPermohonan.objects.filter(
        pemohon=request.user,
        status='TERBIT',
        tanggal_terbit_sertifikat__isnull=False,
    ):
        tgl_terbit = f.tanggal_terbit_sertifikat
        tgl_kadaluarsa = tgl_terbit + relativedelta(years=5)
        sisa_kadaluarsa = (tgl_kadaluarsa - hari_ini).days

        def hitung_bulan_tahun(tgl_target):
            rd = relativedelta(tgl_target, hari_ini)
            total_bulan = max(0, rd.years * 12 + rd.months)
            sisa_tahun = round(total_bulan / 12, 1)
            return total_bulan, sisa_tahun

        if f.jenis_permohonan != 'SURVEILEN' and f.perlu_surveilen_dan_dokumen_lengkap:
            tgl_surveilen = tgl_terbit + relativedelta(years=1)
            tgl_notif_surveilen = tgl_terbit + relativedelta(months=6)
            sisa_surveilen = (tgl_surveilen - hari_ini).days
            if tgl_notif_surveilen <= hari_ini:
                bulan, tahun = hitung_bulan_tahun(tgl_surveilen)
                sertifikat_alerts.append({
                    'formulir': f,
                    'tipe': 'surveilen',
                    'tgl_target': tgl_surveilen,
                    'sisa_bulan': bulan,
                    'sisa_tahun': tahun,
                    'warna': 'merah' if sisa_surveilen <= 30 else 'kuning',
                })

        # Masa berlaku sertifikat — selalu tampil
        tgl_notif_resert = tgl_kadaluarsa - relativedelta(months=6)
        bulan_kad, tahun_kad = hitung_bulan_tahun(tgl_kadaluarsa)
        if tgl_notif_resert <= hari_ini:
            sertifikat_alerts.append({
                'formulir': f,
                'tipe': 'resertifikasi',
                'tgl_target': tgl_kadaluarsa,
                'sisa_bulan': bulan_kad,
                'sisa_tahun': tahun_kad,
                'warna': 'merah' if sisa_kadaluarsa <= 90 else 'kuning',
            })
        else:
            sertifikat_alerts.append({
                'formulir': f,
                'tipe': 'masa_berlaku',
                'tgl_target': tgl_kadaluarsa,
                'sisa_bulan': bulan_kad,
                'sisa_tahun': tahun_kad,
                'warna': 'hijau',
            })

    # Ringkasan status untuk page header
    from collections import Counter
    status_counts = Counter()
    for f in formulir_list:
        status_counts[f.status] += 1
    # Hitung permohonan yang BUTUH AKSI dari user (untuk "Tindakan Diperlukan")
    # Aksi user: lengkapi formulir (DRAFT), upload dokumen (DISETUJUI/AUDIT), tindak lanjut catatan verifikator
    perlu_tindakan = 0
    for f in formulir_list:
        if f.status in ('DRAFT', 'DISETUJUI'):
            perlu_tindakan += 1
        elif f.status in ('AUDIT', 'TINDAKAN_PERBAIKAN'):
            perlu_tindakan += 1
        elif f.status in ('DIAJUKAN', 'DIVERIFIKASI') and getattr(f, 'catatan_verifikator', None):
            perlu_tindakan += 1
    # Tambah alert sertifikat warna merah (urgent) ke hitungan
    perlu_tindakan += sum(1 for a in sertifikat_alerts if a.get('warna') == 'merah')
    ringkasan = {
        'total': len(formulir_list),
        'aktif': sum(c for s, c in status_counts.items() if s not in ('TERBIT','DITOLAK','DRAFT')),
        'terbit': status_counts.get('TERBIT', 0),
        'ditolak': status_counts.get('DITOLAK', 0),
        'perlu_tindakan': perlu_tindakan,
        'by_status': dict(status_counts),
    }
    return render(request, 'core/formulir_daftar.html', {
        'formulir_list': formulir_list,
        'sertifikat_alerts': sertifikat_alerts,
        'ringkasan': ringkasan,
    })


@login_required
def kaji_ulang_cetak(request, pk):
    from .models_kaji_ulang import KajiUlangPermohonan
    obj = get_object_or_404(KajiUlangPermohonan, pk=pk)
    return render(request, 'core/kaji_ulang_pdf.html', {'obj': obj})


def tracking_view(request, token):
    try:
        formulir = FormulirPermohonan.objects.get(tracking_token=token)
    except FormulirPermohonan.DoesNotExist:
        messages.error(request, 'Kode tracking tidak ditemukan. Pastikan kode yang Anda masukkan sudah benar.')
        return redirect('login')
    statuses = [
        ('DIAJUKAN',    'Diajukan',          'mdi-email-outline', 'Formulir permohonan telah diterima sistem.'),
        ('DIVERIFIKASI','Dalam Verifikasi',   'mdi-magnify', 'Tim verifikator memeriksa kelengkapan dokumen.'),
        ('DISETUJUI',   'Disetujui',          'mdi-check-circle-outline', 'Dokumen dinyatakan lengkap dan sah.'),
        ('PENJADWALAN_AUDIT', 'Penjadwalan Audit', 'mdi-calendar-clock-outline', 'Tim menjadwalkan tanggal audit lapangan.'),
        ('AUDIT',       'Dalam Audit',        'mdi-clipboard-text-outline', 'Audit lapangan oleh tim auditor.'),
        ('TINDAKAN_PERBAIKAN', 'Proses Tindakan Perbaikan', 'mdi-wrench-outline', 'Menindaklanjuti temuan hasil audit.'),
        ('EVALUASI',    'Proses Evaluasi',    'mdi-clipboard-check-outline', 'Evaluasi hasil audit oleh tim evaluator.'),
        ('TERBIT',      'Terbit Sertifikat',  'mdi-trophy-outline', 'Sertifikat SNI resmi diterbitkan.'),
    ]
    status_order = [s[0] for s in statuses]
    current_index = status_order.index(formulir.status) if formulir.status in status_order else 0
    from .models_penandatangan import ProfilPenandatangan
    profil = ProfilPenandatangan.get_aktif()
    return render(request, 'core/tracking.html', {
        'f': formulir,
        'statuses': statuses,
        'current_index': current_index,
        'profil': profil,
    })


def tracking_view_legacy(request, pk):
    """Redirect URL lama /tracking/<id>/ ke URL baru berbasis token."""
    formulir = get_object_or_404(FormulirPermohonan, pk=pk)
    from django.shortcuts import redirect
    return redirect('tracking', token=formulir.tracking_token)


@never_cache
@login_required
def upload_dokumen(request, pk):
    from .models_upload import DokumenPendukung, PILIHAN_DOKUMEN

    formulir = get_object_or_404(FormulirPermohonan, pk=pk)

    if not request.user.is_staff and formulir.pemohon != request.user:
        messages.error(request, 'Akses ditolak.')
        return redirect('formulir_daftar')

    if formulir.status not in ('DISETUJUI', 'PENJADWALAN_AUDIT', 'AUDIT', 'TINDAKAN_PERBAIKAN', 'EVALUASI', 'TERBIT'):
        messages.error(request, 'Upload dokumen hanya tersedia setelah permohonan disetujui.')
        return redirect('formulir_daftar')

    if request.method == 'POST':
        nomor = request.POST.get('nomor_dokumen')

        if request.POST.get('tandai_siinas') and nomor:
            DokumenPendukung.objects.update_or_create(
                formulir=formulir, nomor_dokumen=nomor,
                defaults={'sudah_di_siinas': True, 'file': None}
            )
            messages.success(request, f'Dokumen no. {nomor} ditandai sudah tersedia di SIINAS.')
            return redirect('upload_dokumen', pk=pk)

        file = request.FILES.get('file')
        if file and nomor:
            from .models_kaji_ulang import DOKUMEN_FOTO
            is_foto = nomor.isdigit() and int(nomor) in DOKUMEN_FOTO
            if file.size > 3 * 1024 * 1024:
                messages.error(request, f'File terlalu besar. Maksimal 3MB.')
            elif is_foto and not file.name.lower().endswith(('.jpg', '.jpeg', '.png')):
                messages.error(request, 'Hanya file JPG/PNG yang diizinkan untuk foto produk.')
            elif not is_foto and not file.name.lower().endswith('.pdf'):
                messages.error(request, 'Hanya file PDF yang diizinkan.')
            else:
                DokumenPendukung.objects.update_or_create(
                    formulir=formulir, nomor_dokumen=nomor,
                    defaults={'file': file, 'sudah_di_siinas': False}
                )
                messages.success(request, f'Dokumen no. {nomor} berhasil diupload.')
        return redirect('upload_dokumen', pk=pk)

    # Build list dokumen
    tersimpan = {d.nomor_dokumen: d for d in formulir.dokumen_pendukung.all()}
    from .models_kaji_ulang import DAFTAR_DOKUMEN
    # Item 1-3 (Surat Permohonan/Data Perusahaan/Daftar Isian Permohonan) diupload jadi satu
    # lewat tombol "Upload Berkas Ditandatangani" di halaman Daftar Permohonan, jadi tidak dobel di sini.
    daftar = [(n, nama, wajib) for n, nama, wajib in DAFTAR_DOKUMEN if n not in (1, 2, 3)]
    dokumen_list = []
    for nomor, nama, wajib in daftar:
        dok = tersimpan.get(str(nomor))
        lengkap = dok is not None and (bool(dok.file) or dok.sudah_di_siinas)
        dokumen_list.append({
            'nomor': nomor,
            'nama': nama,
            'wajib': wajib,
            'uploaded': lengkap,
            'sudah_di_siinas': dok.sudah_di_siinas if dok else False,
            'file_url': dok.file.url if (dok and dok.file) else None,
        })

    total_wajib = sum(1 for d in daftar if d[2])
    jumlah_upload = sum(1 for item in dokumen_list if item['uploaded'])
    jumlah_wajib_upload = sum(1 for item in dokumen_list if item['wajib'] and item['uploaded'])

    return render(request, 'core/upload_dokumen.html', {
        'formulir': formulir,
        'dokumen_list': dokumen_list,
        'jumlah_upload': jumlah_upload,
        'total_dokumen': len(daftar),
        'jumlah_wajib_upload': jumlah_wajib_upload,
        'total_wajib': total_wajib,
    })


@never_cache
@login_required
def upload_bukti_bayar(request, pk):
    from .models_invoice import Invoice
    from django.utils import timezone

    formulir = get_object_or_404(FormulirPermohonan, pk=pk)

    if formulir.pemohon != request.user:
        messages.error(request, 'Akses ditolak.')
        return redirect('formulir_daftar')

    invoice = get_object_or_404(Invoice, formulir=formulir)

    if request.method == 'POST':
        file = request.FILES.get('bukti_bayar')
        if not file:
            messages.error(request, 'Pilih file terlebih dahulu.')
        elif file.size > 5 * 1024 * 1024:
            messages.error(request, 'File terlalu besar. Maksimal 5MB.')
        elif not file.name.lower().endswith(('.pdf', '.jpg', '.jpeg', '.png')):
            messages.error(request, 'Format file harus PDF, JPG, atau PNG.')
        else:
            invoice.file_bukti_bayar = file
            invoice.status_bayar = Invoice.StatusBayar.DIBAYAR
            invoice.bukti_diunggah_pada = timezone.now()
            invoice.save()
            messages.success(request, 'Bukti pembayaran berhasil dikirim. Menunggu konfirmasi admin.')
        return redirect('formulir_daftar')

    return redirect('formulir_daftar')


@never_cache
@login_required
def upload_pks_ttd(request, pk):
    from .models_pks import PerjanjianKerjaSama
    from django.utils import timezone

    formulir = get_object_or_404(FormulirPermohonan, pk=pk)

    if formulir.pemohon != request.user:
        messages.error(request, 'Akses ditolak.')
        return redirect('formulir_daftar')

    pks = get_object_or_404(PerjanjianKerjaSama, formulir=formulir)

    if request.method == 'POST':
        file = request.FILES.get('pks_ttd')
        if not file:
            messages.error(request, 'Pilih file terlebih dahulu.')
        elif file.size > 10 * 1024 * 1024:
            messages.error(request, 'File terlalu besar. Maksimal 10MB.')
        elif not file.name.lower().endswith(('.pdf', '.jpg', '.jpeg', '.png')):
            messages.error(request, 'Format file harus PDF, JPG, atau PNG.')
        else:
            pks.file_pks_ttd = file
            pks.status = PerjanjianKerjaSama.Status.DITANDATANGANI
            pks.ttd_diunggah_pada = timezone.now()
            pks.save()
            messages.success(request, 'Dokumen PKS yang telah ditandatangani berhasil dikirim.')
    return redirect('formulir_daftar')


@login_required
def upload_surat_ttd(request, pk):
    from django.utils import timezone

    formulir = get_object_or_404(FormulirPermohonan, pk=pk)

    if not request.user.is_staff and formulir.pemohon != request.user:
        messages.error(request, 'Akses ditolak.')
        return redirect('formulir_daftar')

    if request.method == 'POST':
        file = request.FILES.get('surat_ttd')
        if not file:
            messages.error(request, 'Pilih file terlebih dahulu.')
        elif file.size > 10 * 1024 * 1024:
            messages.error(request, 'File terlalu besar. Maksimal 10MB.')
        elif not file.name.lower().endswith(('.pdf', '.jpg', '.jpeg', '.png')):
            messages.error(request, 'Format file harus PDF, JPG, atau PNG.')
        else:
            formulir.surat_permohonan_ttd = file
            formulir.surat_permohonan_ttd_pada = timezone.now()
            formulir.save(update_fields=['surat_permohonan_ttd', 'surat_permohonan_ttd_pada'])
            messages.success(request, 'Surat permohonan yang telah ditandatangani berhasil dikirim.')
    return redirect('formulir_daftar')


@login_required
def upload_laporan_produksi(request, pk):
    from django.utils import timezone

    formulir = get_object_or_404(FormulirPermohonan, pk=pk)

    if not request.user.is_staff and formulir.pemohon != request.user:
        messages.error(request, 'Akses ditolak.')
        return redirect('formulir_daftar')

    if request.method == 'POST':
        file = request.FILES.get('laporan_produksi')
        if not file:
            messages.error(request, 'Pilih file terlebih dahulu.')
        elif file.size > 10 * 1024 * 1024:
            messages.error(request, 'File terlalu besar. Maksimal 10MB.')
        elif not file.name.lower().endswith('.pdf'):
            messages.error(request, 'Hanya file PDF yang diizinkan.')
        else:
            formulir.laporan_produksi = file
            formulir.laporan_produksi_pada = timezone.now()
            formulir.save(update_fields=['laporan_produksi', 'laporan_produksi_pada'])
            messages.success(request, 'Laporan produksi berhasil dikirim.')
    return redirect('formulir_daftar')


@never_cache
@login_required
def ajukan_surveilen(request, pk):
    """Buat draft permohonan baru (Surveilen) dengan data ter-copy dari permohonan TERBIT."""
    sumber = get_object_or_404(FormulirPermohonan, pk=pk, status='TERBIT')

    if not request.user.is_staff and sumber.pemohon != request.user:
        messages.error(request, 'Akses ditolak.')
        return redirect('formulir_daftar')

    if request.method != 'POST':
        return redirect('formulir_daftar')

    jenis = request.POST.get('jenis_permohonan', 'SURVEILEN')
    if jenis not in ('SURVEILEN', 'RESERTIFIKASI'):
        jenis = 'SURVEILEN'
    perluasan = request.POST.get('perluasan_ruang_lingkup') == '1'

    # Field yang di-copy dari permohonan sebelumnya
    SKIP_FIELDS = {
        'id', 'pk', 'status', 'jenis_permohonan', 'perluasan_ruang_lingkup', 'dibuat_pada', 'diperbarui_pada',
        'tracking_token', 'catatan_verifikator', 'tanggal_terbit_sertifikat',
        'tempat_tanda_tangan', 'tanggal_tanda_tangan',
        'nama_penandatangan', 'jabatan_penandatangan', 'pernyataan_disetujui',
        # file fields — tidak di-copy, biarkan kosong
        'struktur_organisasi_file', 'file_izin_merek', 'file_lisensi_merek',
        'diagram_bisnis_file', 'diagram_alir_proses_file', 'file_laporan_pengujian',
        'file_perjanjian_uji', 'file_dokumen_mutu', 'file_daftar_dokumen_induk',
        'ilustrasi_tanda_sni_file',
    }

    baru = FormulirPermohonan()
    for field in sumber._meta.get_fields():
        fname = getattr(field, 'name', None)
        if not fname or fname in SKIP_FIELDS:
            continue
        if hasattr(field, 'many_to_many') and field.many_to_many:
            continue
        if hasattr(field, 'one_to_many') and field.one_to_many:
            continue
        if hasattr(field, 'one_to_one') and field.one_to_one:
            continue
        try:
            setattr(baru, fname, getattr(sumber, fname))
        except Exception:
            pass

    baru.pk = None
    baru.pemohon = request.user
    baru.jenis_permohonan = jenis
    baru.perluasan_ruang_lingkup = perluasan
    baru.status = FormulirPermohonan.StatusFormulir.DRAFT
    baru.catatan_verifikator = ''
    baru.tanggal_terbit_sertifikat = None
    baru.pernyataan_disetujui = False
    baru.save()

    # Copy volume produksi
    from .models_form import VolumeProduksi
    for vp in sumber.volume_produksi.all():
        VolumeProduksi.objects.create(
            formulir=baru,
            tahun=vp.tahun,
            jenis_produk=vp.jenis_produk,
            spesifikasi=vp.spesifikasi,
            jumlah_produksi=vp.jumlah_produksi,
        )

    messages.success(request, f'Draft {baru.get_jenis_permohonan_display()} berhasil dibuat. Silakan lengkapi dan ajukan.')
    return redirect('formulir_step', pk=baru.pk, step=0)


@login_required
def histori_permohonan(request, pk):
    from .models_invoice import Invoice
    from .models_pks import PerjanjianKerjaSama
    from .models_audit import PenugasanAudit
    from .models_tindakan import TindakanPerbaikan
    from .models_evaluasi import EvaluasiAudit

    formulir = get_object_or_404(FormulirPermohonan, pk=pk)
    if not request.user.is_staff and formulir.pemohon != request.user:
        messages.error(request, 'Akses ditolak.')
        return redirect('formulir_daftar')

    # Kumpulkan semua event dengan timestamp
    events = []

    events.append({'waktu': formulir.dibuat_pada, 'icon': 'mdi-pencil-outline', 'warna': '#1d4ed8',
        'judul': 'Formulir diajukan', 'detail': f'Status: {formulir.get_status_display()}'})

    try:
        inv = formulir.invoice
        events.append({'waktu': inv.diunggah_pada, 'icon': 'mdi-receipt-text-outline', 'warna': '#059669',
            'judul': 'Invoice diterbitkan', 'detail': f'Status: {inv.get_status_bayar_display()}'})
        if inv.bukti_diunggah_pada:
            events.append({'waktu': inv.bukti_diunggah_pada, 'icon': 'mdi-credit-card-outline', 'warna': '#1d4ed8',
                'judul': 'Bukti bayar diunggah', 'detail': f'Status: {inv.get_status_bayar_display()}'})
    except Exception:
        pass

    try:
        pks = formulir.pks
        events.append({'waktu': pks.diunggah_pada, 'icon': 'mdi-file-document-outline', 'warna': '#7c3aed',
            'judul': 'Dokumen PKS diterbitkan', 'detail': f'Status: {pks.get_status_display()}'})
        if pks.ttd_diunggah_pada:
            events.append({'waktu': pks.ttd_diunggah_pada, 'icon': 'mdi-draw-pen', 'warna': '#7c3aed',
                'judul': 'PKS ditandatangani pemohon', 'detail': f'Status: {pks.get_status_display()}'})
    except Exception:
        pass

    try:
        audit = formulir.penugasan_audit
        events.append({'waktu': audit.dibuat_pada, 'icon': 'mdi-magnify', 'warna': '#0891b2',
            'judul': 'Penugasan audit dibuat',
            'detail': f'Tanggal audit: {audit.tanggal_audit.strftime("%d %b %Y") if audit.tanggal_audit else "—"} | Auditor: {audit.daftar_auditor()}'})
        try:
            hasil = audit.hasil_audit
            events.append({'waktu': hasil.diunggah_pada, 'icon': 'mdi-clipboard-text-outline', 'warna': '#059669',
                'judul': 'Laporan audit diunggah', 'detail': hasil.catatan or 'Laporan audit tersedia'})
        except Exception:
            pass
        try:
            checklist = audit.checklist_iso
            stats = checklist.hitung_statistik()
            events.append({'waktu': checklist.diperbarui_pada, 'icon': 'mdi-check-circle-outline', 'warna': '#059669',
                'judul': 'Checklist audit diisi',
                'detail': f'{stats["major"]} Major, {stats["minor"]} Minor, {stats["observasi"]} Observasi — {checklist.get_kesimpulan_display()}'})
            for tp in TindakanPerbaikan.objects.filter(item__checklist=checklist).exclude(status='DRAFT').order_by('diajukan_pada'):
                if tp.diajukan_pada:
                    events.append({'waktu': tp.diajukan_pada, 'icon': 'mdi-wrench-outline', 'warna': '#dc2626',
                        'judul': f'Tindakan perbaikan diajukan — Klausul {tp.item.id_klausul}',
                        'detail': f'Status: {tp.get_status_display()}'})
                if tp.diverifikasi_pada:
                    icon = 'mdi-check-circle-outline' if tp.status == 'DITERIMA' else 'mdi-close-circle-outline'
                    events.append({'waktu': tp.diverifikasi_pada, 'icon': icon, 'warna': '#059669' if tp.status == 'DITERIMA' else '#dc2626',
                        'judul': f'Tindakan perbaikan {tp.get_status_display()} — Klausul {tp.item.id_klausul}',
                        'detail': tp.catatan_verifikator or '—'})
        except Exception:
            pass
    except Exception:
        pass

    try:
        ev = formulir.evaluasi_audit
        if ev.tanggal_evaluasi:
            from django.utils.timezone import make_aware
            from datetime import datetime
            waktu_ev = make_aware(datetime.combine(ev.tanggal_evaluasi, datetime.min.time())) if ev.tanggal_evaluasi else ev.diperbarui_pada
            events.append({'waktu': waktu_ev, 'icon': 'mdi-chart-box-outline', 'warna': '#1e3a5f',
                'judul': f'Evaluasi audit — {ev.get_rekomendasi_display()}',
                'detail': ev.kesimpulan_evaluasi[:120] if ev.kesimpulan_evaluasi else '—'})
    except Exception:
        pass

    try:
        penilaian = formulir.penugasan_audit.penilaian_kinerja
        if penilaian.sudah_diisi:
            events.append({'waktu': penilaian.diperbarui_pada, 'icon': 'mdi-star-outline', 'warna': '#7c3aed',
                'judul': 'Penilaian kinerja auditor diisi',
                'detail': f'Dinilai oleh: {penilaian.nama_penilai or "—"} | Tanggal: {penilaian.tanggal_penilaian.strftime("%d %b %Y") if penilaian.tanggal_penilaian else "—"}'})
    except Exception:
        pass

    events.sort(key=lambda x: x['waktu'], reverse=True)

    return render(request, 'core/histori_permohonan.html', {
        'formulir': formulir,
        'events': events,
    })
