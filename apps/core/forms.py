from django import forms
from django.forms import inlineformset_factory
from .models_form import FormulirPermohonan, SertifikasiSebelumnya, VolumeProduksi, MerekProduk, DokumenMutu

MOTIVASI_CHOICES = [
    ('penghematan', 'Penghematan'),
    ('penyederhanaan', 'Penyederhanaan'),
    ('menjamin_mutu', 'Menjamin Mutu'),
    ('diwajibkan', 'Karena Diwajibkan Peraturan'),
    ('lainnya', 'Lainnya'),
]


class FormulirSeksi1Form(forms.ModelForm):
    """Seksi I: Keterangan Umum"""

    jenis_standar_list = forms.MultipleChoiceField(
        choices=FormulirPermohonan.JenisStandar.choices,
        widget=forms.CheckboxSelectMultiple,
        label='Standar Sertifikasi',
        help_text='Bisa pilih lebih dari satu (mis. Produk SNI dan HACCP sekaligus).',
    )

    class Meta:
        model = FormulirPermohonan
        fields = [
            'jenis_standar_list',
            'jenis_permohonan',
            'perluasan_ruang_lingkup',
            'jenis_industri',
            'punya_akun_siinas',
            'nomor_akun_siinas',
            'nama_pemohon', 'alamat_pemohon', 'telepon_pemohon', 'fax_pemohon',
            'email_pemohon', 'kewarganegaraan', 'jabatan_pemohon',
            'nama_perusahaan', 'bentuk_badan_hukum', 'alamat_kantor', 'telepon_kantor',
            'alamat_pabrik', 'telepon_pabrik', 'akte_notaris_nomor', 'akte_notaris_tanggal',
            'nama_notaris', 'alamat_notaris', 'izin_usaha_industri', 'nomor_izin_berusaha',
            'npwp_perusahaan', 'direksi', 'penanggung_jawab_pabrik', 'importir',
            'tipe_sertifikasi',
            'struktur_organisasi_file', 'denah_pabrik', 'penanggung_jawab_mutu', 'keanggotaan_asosiasi',
            'multi_lokasi_pabrik', 'lokasi_sama_sebutkan', 'audit_per_lokasi',
            'kegiatan_disubkontrak', 'pernah_konsultasi_sistem', 'nama_konsultan',
            'ada_subkontrak_fungsi', 'detail_subkontrak', 'automasi_tinggi',
            'pernah_sertifikasi_lain',
        ]
        widgets = {
            'akte_notaris_tanggal': forms.DateInput(attrs={'type': 'date'}),
            'alamat_pemohon': forms.Textarea(attrs={'rows': 3}),
            'alamat_kantor': forms.Textarea(attrs={'rows': 3}),
            'alamat_pabrik': forms.Textarea(attrs={'rows': 3}),
            'alamat_notaris': forms.Textarea(attrs={'rows': 3}),
            'keanggotaan_asosiasi': forms.Textarea(attrs={'rows': 2}),
            'denah_pabrik': forms.Textarea(attrs={'rows': 3}),
            'lokasi_sama_sebutkan': forms.Textarea(attrs={'rows': 2}),
            'kegiatan_disubkontrak': forms.Textarea(attrs={'rows': 2}),
            'detail_subkontrak': forms.Textarea(attrs={'rows': 2}),
        }


class FormulirSeksi2Form(forms.ModelForm):
    """Seksi II: Lingkup Sertifikasi"""
    class Meta:
        model = FormulirPermohonan
        fields = [
            'ruang_lingkup_sni',
            'file_lisensi_merek', 'kapasitas_produksi_per_tahun', 'tahun_mulai_produksi',
            'sni_digunakan', 'produksi_berdasarkan_lisensi', 'asal_lisensi',
            'diagram_bisnis_file', 'berdasarkan_subkontrak', 'memberikan_subkontrak',
            'menerbitkan_perintah_kerja', 'perintah_kerja_identifikasi_batch',
            'identifikasi_pada_kontainer', 'cara_pisah_produk_tidak_sesuai',
            'jenis_bahan_baku', 'spesifikasi_bahan_baku', 'supplier_utama',
            'diagram_alir_proses_file', 'tahapan_proses_kritis',
            'daftar_mesin_produksi', 'peralatan_inspeksi_pengujian',
            'pengujian_di_lab_sendiri', 'file_laporan_pengujian',
            'kerjasama_lab_independen', 'nama_laboratorium', 'file_perjanjian_uji',
            'file_daftar_dokumen_induk', 'sistem_manajemen_dipakai',
            'ilustrasi_tanda_sni_file', 'tahapan_pembubuhan_sni',
        ]
        widgets = {
            'ruang_lingkup_sni': forms.CheckboxSelectMultiple(),
            'cara_pisah_produk_tidak_sesuai': forms.Textarea(attrs={'rows': 3}),
            'jenis_bahan_baku': forms.Textarea(attrs={'rows': 3}),
            'spesifikasi_bahan_baku': forms.Textarea(attrs={'rows': 3}),
            'supplier_utama': forms.Textarea(attrs={'rows': 3}),
            'tahapan_proses_kritis': forms.Textarea(attrs={'rows': 3}),
            'daftar_mesin_produksi': forms.Textarea(attrs={'rows': 3}),
            'peralatan_inspeksi_pengujian': forms.Textarea(attrs={'rows': 3}),
            'tahapan_pembubuhan_sni': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .models import KompetensiAuditor
        from django.db.models import Q
        standar_terpilih = []
        if self.instance and self.instance.pk:
            standar_terpilih = self.instance.daftar_standar_efektif
        if standar_terpilih:
            self.fields['ruang_lingkup_sni'].queryset = KompetensiAuditor.objects.filter(
                Q(kode_standar__in=standar_terpilih) | Q(kode_standar='SEMUA')
            )
        else:
            self.fields['ruang_lingkup_sni'].queryset = KompetensiAuditor.objects.all()
        self.fields['ruang_lingkup_sni'].required = False


class FormulirSeksi3Form(forms.ModelForm):
    """Seksi III: Tenaga Kerja"""
    class Meta:
        model = FormulirPermohonan
        fields = [
            'total_tenaga_kerja', 'tk_produksi', 'tk_quality_control',
            'tk_perawatan', 'internal_auditor', 'tk_staf', 'tk_non_staf',
            'tenaga_ahli_indonesia', 'tenaga_ahli_asing',
            'kerja_shift', 'jumlah_shift', 'pekerjaan_shift_sama', 'jumlah_pekerja_per_shift',
            'detail_pekerja_per_shift',
        ]


class FormulirSeksi4Form(forms.ModelForm):
    """Seksi IV & VI: Pemasaran & Lain-lain"""
    motivasi_sertifikasi = forms.MultipleChoiceField(
        choices=MOTIVASI_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label='Motivasi Sertifikasi',
    )

    class Meta:
        model = FormulirPermohonan
        fields = [
            'pemasaran_lokal', 'ekspor_asean', 'ekspor_negara_lain',
            'persyaratan_mutu_pasar', 'motivasi_sertifikasi', 'motivasi_lainnya',
        ]
        widgets = {
            'pemasaran_lokal': forms.Textarea(attrs={'rows': 3}),
            'ekspor_asean': forms.Textarea(attrs={'rows': 2}),
            'ekspor_negara_lain': forms.Textarea(attrs={'rows': 2}),
            'persyaratan_mutu_pasar': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.motivasi_sertifikasi:
            self.initial['motivasi_sertifikasi'] = self.instance.motivasi_sertifikasi

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.motivasi_sertifikasi = self.cleaned_data.get('motivasi_sertifikasi', [])
        if commit:
            instance.save()
        return instance


class FormulirTandaTanganForm(forms.ModelForm):
    """Bagian Akhir: Tanda Tangan"""
    class Meta:
        model = FormulirPermohonan
        fields = [
            'nomor_surat_permohonan',
            'tempat_tanda_tangan', 'tanggal_tanda_tangan',
            'nama_penandatangan', 'jabatan_penandatangan', 'pernyataan_disetujui',
        ]
        widgets = {
            'tanggal_tanda_tangan': forms.DateInput(attrs={'type': 'date'}),
        }

    def clean_pernyataan_disetujui(self):
        val = self.cleaned_data.get('pernyataan_disetujui')
        if not val:
            raise forms.ValidationError('Anda harus menyetujui pernyataan untuk melanjutkan.')
        return val


# Inline formsets
SertifikasiSebelumnyaFormSet = inlineformset_factory(
    FormulirPermohonan, SertifikasiSebelumnya,
    fields=['bidang_sertifikasi', 'lembaga_sertifikasi', 'standar_teknis'],
    extra=1, can_delete=True,
)

VolumeProduksiFormSet = inlineformset_factory(
    FormulirPermohonan, VolumeProduksi,
    fields=['tahun', 'jenis_produk', 'spesifikasi', 'jumlah_produksi'],
    extra=3, can_delete=True,
)

MerekProdukFormSet = inlineformset_factory(
    FormulirPermohonan, MerekProduk,
    fields=['merek_dagang', 'tipe_jenis_produk', 'komoditi', 'sertifikat_merek'],
    extra=1, can_delete=True,
)

DokumenMutuFormSet = inlineformset_factory(
    FormulirPermohonan, DokumenMutu,
    fields=['file', 'keterangan'],
    extra=1, can_delete=True,
)


# ===== AUTH FORMS =====
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import User


class SignupForm(UserCreationForm):
    email = forms.EmailField(required=True, label='Email')
    first_name = forms.CharField(max_length=100, required=True, label='Nama Depan')
    last_name = forms.CharField(max_length=100, required=False, label='Nama Belakang')

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'password1', 'password2']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.role = User.Role.PEMOHON
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    pass


# Auth forms
from django import forms as django_forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import User


class SignupForm(UserCreationForm):
    first_name = django_forms.CharField(max_length=100, required=True, widget=django_forms.TextInput(attrs={'placeholder': 'Nama depan'}))
    last_name = django_forms.CharField(max_length=100, required=False, widget=django_forms.TextInput(attrs={'placeholder': 'Nama belakang'}))
    email = django_forms.EmailField(required=True, widget=django_forms.EmailInput(attrs={'placeholder': 'email@contoh.com'}))

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'username', 'email', 'password1', 'password2')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.role = User.Role.PEMOHON
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    username = django_forms.CharField(widget=django_forms.TextInput(attrs={'placeholder': 'Username', 'autofocus': True}))
    password = django_forms.CharField(widget=django_forms.PasswordInput(attrs={'placeholder': 'Password'}))
