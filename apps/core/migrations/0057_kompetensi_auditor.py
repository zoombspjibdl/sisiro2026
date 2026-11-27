from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [
        ('core', '0056_evaluasi_nomor_rekomendasi'),
    ]
    operations = [
        migrations.CreateModel(
            name='KompetensiAuditor',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nama', models.CharField(max_length=200, verbose_name='Nama Kompetensi')),
                ('kode_standar', models.CharField(choices=[('PRODUK_SNI','Sertifikasi Produk SNI'),('ISO9001','ISO 9001'),('HACCP','HACCP'),('SEMUA','Semua Jenis')], default='SEMUA', max_length=20, verbose_name='Berlaku untuk Standar')),
                ('keterangan', models.TextField(blank=True, verbose_name='Keterangan')),
            ],
            options={'verbose_name': 'Kompetensi Auditor', 'verbose_name_plural': 'Kompetensi Auditor', 'ordering': ['kode_standar', 'nama']},
        ),
        migrations.AddField(
            model_name='user',
            name='kompetensi',
            field=models.ManyToManyField(blank=True, help_text='Centang kompetensi yang dimiliki auditor ini.', related_name='auditor_set', to='core.kompetensiauditor', verbose_name='Kompetensi'),
        ),
    ]
