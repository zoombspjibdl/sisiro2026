from django.urls import path
from django.shortcuts import redirect
from . import views
from . import views_checklist
from . import views_tindakan
from . import views_evaluasi
from . import views_dashboard
from . import views_auditor
from . import views_penilaian
from .views_notif import notif_admin_json, notif_auditor_json, notif_ppc_json
from . import views_laporan
from . import views_ttd
from . import views_berita_acara
from . import views_laporan_audit
from . import views_pic
from . import views_sftp

def home_redirect(request):
    if not request.user.is_authenticated:
        return redirect('login')
    role = getattr(request.user, 'role', None)
    if role == 'PPC':
        return redirect('/admin/core/penugasanaudit/')
    if request.user.is_staff:
        return redirect('/admin/core/formulirpermohonan/')
    return redirect('formulir_daftar')

urlpatterns = [
    # Home
    path('', home_redirect),

    # Auth
    path('login/', views.login_view, name='login'),
    path('signup/', views.signup_view, name='signup'),
    path('logout/', views.logout_view, name='logout'),

    # Formulir
    path('formulir/', views.formulir_view, {'step': 0}, name='formulir_baru'),
    path('formulir/daftar/', views.formulir_daftar, name='formulir_daftar'),
    path('formulir/sukses/<int:pk>/', views.formulir_sukses, name='formulir_sukses'),
    path('formulir/<int:pk>/step/<int:step>/', views.formulir_view, name='formulir_step'),
    path('formulir/<int:pk>/cetak/', views.formulir_cetak, name='formulir_cetak'),
    path('formulir/<int:pk>/surat-permohonan/cetak/', views.surat_permohonan_cetak, name='surat_permohonan_cetak'),
    path('formulir/<int:pk>/laporan-produksi/', views.upload_laporan_produksi, name='upload_laporan_produksi'),
    path('formulir/<int:pk>/data-perusahaan/cetak/', views.data_perusahaan_cetak, name='data_perusahaan_cetak'),

    # Kaji Ulang
    path('formulir/kaji-ulang/<int:pk>/cetak/', views.kaji_ulang_cetak, name='kaji_ulang_cetak'),

    # Upload Dokumen Pendukung
    path('formulir/<int:pk>/upload/', views.upload_dokumen, name='upload_dokumen'),

    # Upload Bukti Bayar Invoice
    path('formulir/<int:pk>/bukti-bayar/', views.upload_bukti_bayar, name='upload_bukti_bayar'),

    # Notifikasi admin JSON
    path('api/notif-admin/', notif_admin_json, name='notif_admin_json'),
    path('api/notif-auditor/', notif_auditor_json, name='notif_auditor_json'),
    path('api/notif-ppc/', notif_ppc_json, name='notif_ppc_json'),

    # Upload PKS TTD Pemohon
    path('formulir/<int:pk>/pks-ttd/', views.upload_pks_ttd, name='upload_pks_ttd'),
    path('formulir/<int:pk>/surat-ttd/', views.upload_surat_ttd, name='upload_surat_ttd'),

    # Tindakan Perbaikan Pemohon
    path('tindakan-perbaikan/<int:penugasan_pk>/', views_tindakan.tindakan_perbaikan_view, name='tindakan_perbaikan'),
    path('tindakan-perbaikan/', views_tindakan.tindakan_perbaikan_admin_list, name='tindakan_perbaikan_admin_list'),
    path('tindakan-perbaikan/<int:tp_pk>/tutup/', views_tindakan.tutup_temuan, name='tutup_temuan'),

    # Evaluasi Audit
    path('evaluasi/', views_evaluasi.evaluasi_list, name='evaluasi_list'),
    path('evaluasi/<int:formulir_pk>/', views_evaluasi.evaluasi_detail, name='evaluasi_detail'),
    path('evaluasi/<int:formulir_pk>/cetak-sertifikat/', views_evaluasi.cetak_sertifikat, name='cetak_sertifikat'),
    path('evaluasi/<int:formulir_pk>/cetak-rekomendasi/', views_evaluasi.cetak_rekomendasi, name='cetak_rekomendasi'),
    path('evaluasi/<int:formulir_pk>/cetak-sertifikat-siinas/', views_evaluasi.cetak_sertifikat_siinas, name='cetak_sertifikat_siinas'),
    path('evaluasi/<int:formulir_pk>/kirim-sftp/', views_sftp.kirim_sertifikat_sftp, name='kirim_sertifikat_sftp'),

    # Dashboard Monitoring
    path('dashboard/', views_dashboard.dashboard, name='admin_dashboard'),
    path('masa-berlaku-sertifikat/', views_dashboard.masa_berlaku_sertifikat_list, name='masa_berlaku_sertifikat_list'),

    # Auditor — detail penugasan
    path('penugasan/<int:penugasan_pk>/detail/', views_auditor.auditor_penugasan_detail, name='auditor_penugasan_detail'),
    path('checklist/<int:penugasan_pk>/', views_checklist.checklist_view, name='checklist_view'),
    path('checklist/save/<int:checklist_pk>/', views_checklist.checklist_save, name='checklist_save'),
    path('checklist/print/<int:checklist_pk>/', views_checklist.checklist_print, name='checklist_print'),
    path('checklist/haccp/save/<int:checklist_pk>/', views_checklist.checklist_haccp_save, name='checklist_haccp_save'),
    path('checklist/haccp/print/<int:checklist_pk>/', views_checklist.checklist_haccp_print, name='checklist_haccp_print'),
    path('checklist/iso22000/save/<int:checklist_pk>/', views_checklist.checklist_iso22000_save, name='checklist_iso22000_save'),
    path('checklist/iso22000/print/<int:checklist_pk>/', views_checklist.checklist_iso22000_print, name='checklist_iso22000_print'),

    # Penilaian Kinerja Auditor (pemohon isi, lead cetak)
    path('penilaian/<int:penugasan_pk>/', views_penilaian.penilaian_kinerja_view, name='penilaian_kinerja'),
    path('penilaian/<int:penugasan_pk>/cetak/', views_penilaian.penilaian_kinerja_pdf, name='penilaian_kinerja_pdf'),

    # Tracking status publik
    path('tracking/<int:pk>/', views.tracking_view_legacy, name='tracking_legacy'),
    path('tracking/<uuid:token>/', views.tracking_view, name='tracking'),

    # Histori permohonan
    path('formulir/<int:pk>/histori/', views.histori_permohonan, name='histori_permohonan'),
    path('formulir/<int:pk>/ajukan-surveilen/', views.ajukan_surveilen, name='ajukan_surveilen'),

    # Laporan Auditor
    path('laporan-auditor/', views_laporan.laporan_auditor, name='laporan_auditor'),
    path('laporan-auditor/pdf/', views_laporan.laporan_auditor_pdf, name='laporan_auditor_pdf'),

    # Berita Acara Pengambilan Contoh
    path('penugasan/<int:penugasan_pk>/berita-acara/', views_berita_acara.berita_acara_view, name='berita_acara_view'),
    path('penugasan/<int:penugasan_pk>/berita-acara/cetak/', views_berita_acara.berita_acara_cetak, name='berita_acara_cetak'),
    path('penugasan/<int:penugasan_pk>/label-contoh/cetak/', views_berita_acara.label_contoh_cetak, name='label_contoh_cetak'),
    path('penugasan/<int:penugasan_pk>/berita-acara/upload-ttd/', views_berita_acara.upload_ba_ttd, name='upload_ba_ttd'),
    path('penugasan/<int:penugasan_pk>/laporan-lengkap/', views_laporan_audit.laporan_audit_view, name='laporan_audit_view'),
    path('penugasan/<int:penugasan_pk>/laporan-lengkap/cetak/', views_laporan_audit.laporan_audit_cetak, name='laporan_audit_cetak'),
    path('penugasan/<int:penugasan_pk>/laporan-ringkasan/', views_laporan_audit.laporan_ringkasan_view, name='laporan_ringkasan_view'),
    path('penugasan/<int:penugasan_pk>/laporan-ringkasan/cetak/', views_laporan_audit.laporan_ringkasan_cetak, name='laporan_ringkasan_cetak'),
    path('penugasan/<int:penugasan_pk>/audit-kecukupan/', views_laporan_audit.audit_kecukupan_view, name='audit_kecukupan_view'),
    path('penugasan/<int:penugasan_pk>/audit-kecukupan/cetak/', views_laporan_audit.audit_kecukupan_cetak, name='audit_kecukupan_cetak'),
    path('audit-kecukupan/', views_laporan_audit.audit_kecukupan_list, name='audit_kecukupan_list'),

    # Tanda Tangan Digital (BSrE)
    path('ttd/', views_ttd.ttd_list, name='ttd_list'),
    path('ttd/test/', views_ttd.ttd_test, name='ttd_test'),
    path('ttd/ajukan/<int:formulir_pk>/', views_ttd.ttd_ajukan, name='ttd_ajukan'),
    path('ttd/sign/<int:pk>/', views_ttd.ttd_sign, name='ttd_sign'),
    path('ttd/sign-massal/', views_ttd.ttd_sign_massal, name='ttd_sign_massal'),
    path('ttd/download/<int:pk>/', views_ttd.ttd_download, name='ttd_download'),
    path('ttd/simpan-koordinat/', views_ttd.ttd_simpan_koordinat, name='ttd_simpan_koordinat'),

    # PIC Operasional — klaim & lepas permohonan
    path('permohonan/<int:pk>/klaim/', views_pic.klaim_permohonan, name='pic_klaim'),
    path('permohonan/<int:pk>/lepas/', views_pic.lepas_permohonan, name='pic_lepas'),
]
