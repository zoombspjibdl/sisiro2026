from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0045_konfigurasi_menu_role'),
    ]

    operations = [
        migrations.AddField(
            model_name='formulirpermohonan',
            name='jenis_standar',
            field=models.CharField(
                choices=[
                    ('PRODUK_SNI', 'Sertifikasi Produk SNI'),
                    ('ISO9001', 'ISO 9001'),
                    ('HACCP', 'HACCP'),
                ],
                default='PRODUK_SNI',
                max_length=20,
                verbose_name='Standar Sertifikasi',
            ),
        ),
        migrations.CreateModel(
            name='ChecklistAuditHACCP',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nomor_audit', models.CharField(blank=True, max_length=50, verbose_name='Nomor Audit')),
                ('unit_kerja', models.CharField(blank=True, max_length=255, verbose_name='Unit Kerja / Pemohon')),
                ('auditee', models.CharField(blank=True, max_length=255, verbose_name='Nama Auditee')),
                ('kesimpulan', models.CharField(
                    choices=[
                        ('LULUS', 'Lulus'),
                        ('LULUS_MINOR', 'Lulus \u2014 Perbaikan Minor (maks. 1 bulan)'),
                        ('LULUS_MAJOR', 'Lulus \u2014 Perbaikan Major (maks. 3 bulan)'),
                        ('DRAFT', 'Draft'),
                    ],
                    default='DRAFT',
                    max_length=20,
                    verbose_name='Kesimpulan Audit',
                )),
                ('dibuat_pada', models.DateTimeField(auto_now_add=True)),
                ('diperbarui_pada', models.DateTimeField(auto_now=True)),
                ('penugasan', models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='checklist_haccp',
                    to='core.penugasanaudit',
                    verbose_name='Penugasan Audit',
                )),
            ],
            options={'verbose_name': 'Checklist Audit HACCP', 'verbose_name_plural': 'Checklist Audit HACCP'},
        ),
        migrations.CreateModel(
            name='ItemChecklistHACCP',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('id_prinsip', models.CharField(max_length=20, verbose_name='ID Prinsip')),
                ('bagian', models.CharField(max_length=100, verbose_name='Bagian')),
                ('prinsip', models.CharField(max_length=255, verbose_name='Prinsip')),
                ('kriteria', models.TextField(verbose_name='Kriteria')),
                ('panduan', models.TextField(blank=True, verbose_name='Panduan Verifikasi')),
                ('urutan', models.PositiveIntegerField(default=0)),
                ('jumlah_sample', models.CharField(blank=True, max_length=20, verbose_name='Jumlah Sample')),
                ('metode', models.CharField(
                    blank=True,
                    choices=[
                        ('DOC_REVIEW', 'Doc Review'),
                        ('INTERVIEW', 'Interview'),
                        ('OBSERVASI_M', 'Observasi'),
                        ('UJI_FISIK', 'Uji Fisik'),
                    ],
                    max_length=20,
                    verbose_name='Metode Verifikasi',
                )),
                ('temuan_objektif', models.TextField(blank=True, verbose_name='Temuan Objektif')),
                ('hasil', models.CharField(
                    blank=True,
                    choices=[
                        ('CONFORM', 'Conform'),
                        ('MINOR', 'Minor'),
                        ('MAJOR', 'Major'),
                        ('OBSERVASI', 'Observasi'),
                        ('NA', 'N/A'),
                    ],
                    max_length=20,
                    verbose_name='Hasil Audit',
                )),
                ('checklist', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='items',
                    to='core.checklistaudithaccp',
                    verbose_name='Checklist',
                )),
            ],
            options={
                'verbose_name': 'Item Checklist HACCP',
                'verbose_name_plural': 'Item Checklist HACCP',
                'ordering': ['urutan'],
            },
        ),
    ]
