from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0046_tambah_jenis_standar_dan_haccp'),
    ]

    operations = [
        migrations.AddField(
            model_name='formulirpermohonan',
            name='punya_akun_siinas',
            field=models.BooleanField(default=False, verbose_name='Sudah memiliki akun SIINAS?'),
        ),
        migrations.AddField(
            model_name='formulirpermohonan',
            name='nomor_akun_siinas',
            field=models.CharField(blank=True, max_length=100, verbose_name='Nomor / Username Akun SIINAS'),
        ),
    ]
