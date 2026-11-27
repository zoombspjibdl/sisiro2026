from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [
        ('core', '0055_evaluasi_penilaian_audit'),
    ]
    operations = [
        migrations.AddField(
            model_name='evaluasiaudit',
            name='nomor_rekomendasi',
            field=models.CharField(blank=True, max_length=100, verbose_name='Nomor Surat Rekomendasi'),
        ),
    ]
