from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0021_add_penilaian_kinerja'),
    ]

    operations = [
        migrations.CreateModel(
            name='HariLibur',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('tanggal', models.DateField(unique=True, verbose_name='Tanggal')),
                ('keterangan', models.CharField(max_length=200, verbose_name='Keterangan')),
            ],
            options={
                'verbose_name': 'Hari Libur Nasional',
                'verbose_name_plural': 'Hari Libur Nasional',
                'ordering': ['tanggal'],
            },
        ),
    ]
