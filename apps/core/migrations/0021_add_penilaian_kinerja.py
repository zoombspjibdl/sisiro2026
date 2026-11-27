from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0020_add_jenis_permohonan'),
    ]

    operations = [
        migrations.CreateModel(
            name='PenilaianKinerja',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nilai_1', models.PositiveSmallIntegerField(blank=True, choices=[(1, '1 - Kurang'), (2, '2 - Cukup'), (3, '3 - Baik'), (4, '4 - Amat Baik')], null=True, verbose_name='Kematangan dan profesionalisme')),
                ('nilai_2', models.PositiveSmallIntegerField(blank=True, choices=[(1, '1 - Kurang'), (2, '2 - Cukup'), (3, '3 - Baik'), (4, '4 - Amat Baik')], null=True, verbose_name='Kemampuan berkomunikasi')),
                ('nilai_3', models.PositiveSmallIntegerField(blank=True, choices=[(1, '1 - Kurang'), (2, '2 - Cukup'), (3, '3 - Baik'), (4, '4 - Amat Baik')], null=True, verbose_name='Kerjasama dengan perusahaan')),
                ('nilai_4', models.PositiveSmallIntegerField(blank=True, choices=[(1, '1 - Kurang'), (2, '2 - Cukup'), (3, '3 - Baik'), (4, '4 - Amat Baik')], null=True, verbose_name='Kepemimpinan')),
                ('nilai_5', models.PositiveSmallIntegerField(blank=True, choices=[(1, '1 - Kurang'), (2, '2 - Cukup'), (3, '3 - Baik'), (4, '4 - Amat Baik')], null=True, verbose_name='Pengalokasian waktu untuk audit')),
                ('nilai_6', models.PositiveSmallIntegerField(blank=True, choices=[(1, '1 - Kurang'), (2, '2 - Cukup'), (3, '3 - Baik'), (4, '4 - Amat Baik')], null=True, verbose_name='Kemampuan teknis')),
                ('nilai_7', models.PositiveSmallIntegerField(blank=True, choices=[(1, '1 - Kurang'), (2, '2 - Cukup'), (3, '3 - Baik'), (4, '4 - Amat Baik')], null=True, verbose_name='Tanggungjawab dalam bekerja')),
                ('nilai_8', models.PositiveSmallIntegerField(blank=True, choices=[(1, '1 - Kurang'), (2, '2 - Cukup'), (3, '3 - Baik'), (4, '4 - Amat Baik')], null=True, verbose_name='Lain-lain')),
                ('komentar', models.TextField(blank=True, verbose_name='Komentar Tambahan')),
                ('nama_penilai', models.CharField(blank=True, max_length=200, verbose_name='Nama Pimpinan Perusahaan')),
                ('tanggal_penilaian', models.DateField(blank=True, null=True, verbose_name='Tanggal Penilaian')),
                ('sudah_diisi', models.BooleanField(default=False, verbose_name='Sudah Diisi')),
                ('dibuat_pada', models.DateTimeField(auto_now_add=True)),
                ('diperbarui_pada', models.DateTimeField(auto_now=True)),
                ('penugasan', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='penilaian_kinerja', to='core.penugasanaudit', verbose_name='Penugasan Audit')),
            ],
            options={
                'verbose_name': 'Penilaian Kinerja Auditor',
                'verbose_name_plural': 'Penilaian Kinerja Auditor',
            },
        ),
    ]
