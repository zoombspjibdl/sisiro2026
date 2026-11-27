from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0022_add_hari_libur'),
    ]

    operations = [
        migrations.AddField(
            model_name='formulirpermohonan',
            name='tanggal_terbit_sertifikat',
            field=models.DateField(
                blank=True, null=True,
                verbose_name='Tanggal Terbit Sertifikat',
                help_text='Diisi otomatis saat status berubah ke Terbit.',
            ),
        ),
    ]
