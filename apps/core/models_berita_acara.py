from django.db import models


class BeritaAcaraPenerimaanContoh(models.Model):
    penugasan = models.OneToOneField(
        'core.PenugasanAudit',
        on_delete=models.CASCADE,
        related_name='berita_acara_contoh',
        verbose_name='Penugasan Audit',
    )
    nomor_a = models.CharField(max_length=10, blank=True, verbose_name='Nomor BA (urutan)')
    nomor_surat = models.CharField(max_length=50, blank=True, verbose_name='Kode Surat (mis. BA-PPC/BSPJI-BL)')
    nomor_bulan = models.CharField(max_length=10, blank=True, verbose_name='Bulan Romawi (mis. IV)')
    nomor_b = models.CharField(max_length=10, blank=True, verbose_name='Tahun')
    hari = models.CharField(max_length=20, blank=True, verbose_name='Hari')
    tanggal_pengambilan = models.DateField(null=True, blank=True, verbose_name='Tanggal Pengambilan')

    # Pihak perusahaan yang menyiapkan
    nama_penyiap = models.CharField(max_length=255, blank=True, verbose_name='Nama Penyiap (Perusahaan)')
    jabatan_penyiap = models.CharField(max_length=150, blank=True, verbose_name='Jabatan Penyiap')

    # Ringkasan jumlah
    jml_paket_masing = models.CharField(max_length=20, blank=True, verbose_name='Jumlah Paket Masing-masing')
    jml_paket_total = models.CharField(max_length=20, blank=True, verbose_name='Jumlah Paket Total')
    jml_pengujian = models.CharField(max_length=20, blank=True, verbose_name='Jumlah Pengujian')
    jml_arsip = models.CharField(max_length=20, blank=True, verbose_name='Jumlah Arsip')

    catatan_produk_1 = models.CharField(max_length=100, blank=True, verbose_name='Catatan Produk 1 (mewakili ... kemasan)')
    catatan_produk_2 = models.CharField(max_length=100, blank=True, verbose_name='Catatan Produk 2 (mewakili ... kemasan)')
    catatan_lain = models.CharField(max_length=200, blank=True, verbose_name='Catatan Lain yang Mendukung')

    # Nomor surat tengah (format: nomor_a / nomor_surat / nomor_b)
    nomor_surat = models.CharField(max_length=50, blank=True, verbose_name='Nomor Surat (bagian tengah)')

    # Alamat pabrik override (jika berbeda dari formulir)
    alamat_pabrik = models.CharField(max_length=300, blank=True, verbose_name='Alamat Pabrik')

    # Upload BA yang sudah ditandatangani
    file_ba_ttd = models.FileField(
        upload_to='berita_acara_ttd/',
        null=True, blank=True,
        verbose_name='File BA Ditandatangani (Arsip LSPro)',
    )
    file_ba_ttd_diunggah = models.DateTimeField(null=True, blank=True, verbose_name='Waktu Upload BA TTD')

    dibuat_pada = models.DateTimeField(auto_now_add=True)
    diperbarui_pada = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Berita Acara Pengambilan Contoh'
        verbose_name_plural = 'Berita Acara Pengambilan Contoh'

    def __str__(self):
        return f"BA Contoh — {self.penugasan.formulir.nama_perusahaan}"


class ItemContohBA(models.Model):
    berita_acara = models.ForeignKey(
        BeritaAcaraPenerimaanContoh,
        on_delete=models.CASCADE,
        related_name='item_contoh',
        verbose_name='Berita Acara',
    )
    urutan = models.PositiveSmallIntegerField(default=1, verbose_name='No')
    merk = models.CharField(max_length=100, blank=True, verbose_name='Merk')
    jenis_volume = models.CharField(max_length=150, blank=True, verbose_name='Jenis dan Volume (Kemasan)')
    kemasan_luar = models.CharField(max_length=50, blank=True, verbose_name='Jumlah Kemasan Luar/Paket')
    jumlah_kemasan = models.CharField(max_length=50, blank=True, verbose_name='Jumlah Kemasan Tiap Paket')
    titik_sampling = models.CharField(max_length=100, blank=True, verbose_name='Titik Sampling: lini Produksi/Gudang')
    kode_contoh = models.CharField(max_length=50, blank=True, verbose_name='Kode Contoh')
    kapasitas = models.CharField(max_length=100, blank=True, verbose_name='Kapasitas Produksi/Volume di Gudang')

    class Meta:
        verbose_name = 'Item Contoh'
        verbose_name_plural = 'Item Contoh'
        ordering = ['urutan']

    def __str__(self):
        return f"Item {self.urutan} — {self.merk}"
