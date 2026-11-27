from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [
        ('core', '0054_petugas_sampel_fk'),
    ]
    operations = [
        migrations.AddField(model_name='evaluasiaudit', name='penilaian_1',
            field=models.CharField(blank=True, choices=[('M','Memenuhi'),('T','Tidak'),('','—')], max_length=1, verbose_name='1. Persyaratan administrasi berkas permohonan')),
        migrations.AddField(model_name='evaluasiaudit', name='penilaian_2',
            field=models.CharField(blank=True, choices=[('M','Memenuhi'),('T','Tidak'),('','—')], max_length=1, verbose_name='2. Kelengkapan Dokumen Sistem Mutu')),
        migrations.AddField(model_name='evaluasiaudit', name='penilaian_3',
            field=models.CharField(blank=True, choices=[('M','Memenuhi'),('T','Tidak'),('','—')], max_length=1, verbose_name='3. Kesesuaian penerapan Dokumen Sistem Mutu')),
        migrations.AddField(model_name='evaluasiaudit', name='penilaian_4',
            field=models.CharField(blank=True, choices=[('M','Memenuhi'),('T','Tidak'),('','—')], max_length=1, verbose_name='4. Kesesuaian dengan Peraturan Perundangan')),
        migrations.AddField(model_name='evaluasiaudit', name='penilaian_5',
            field=models.CharField(blank=True, choices=[('M','Memenuhi'),('T','Tidak'),('','—')], max_length=1, verbose_name='5. Kesesuaian Mutu Produk dengan standar yang diacu')),
        migrations.AddField(model_name='evaluasiaudit', name='penilaian_6',
            field=models.CharField(blank=True, choices=[('M','Memenuhi'),('T','Tidak'),('','—')], max_length=1, verbose_name='6. Pengambilan Contoh')),
        migrations.AddField(model_name='evaluasiaudit', name='penilaian_7',
            field=models.CharField(blank=True, choices=[('M','Memenuhi'),('T','Tidak'),('','—')], max_length=1, verbose_name='7. Verifikasi Tindakan Perbaikan')),
    ]
