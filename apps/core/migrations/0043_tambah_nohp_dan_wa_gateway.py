from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0042_tambah_konfigurasi_sftp'),
    ]

    operations = [
        # Tambah no_hp ke User
        migrations.AddField(
            model_name='user',
            name='no_hp',
            field=models.CharField(
                max_length=20, blank=True,
                verbose_name='Nomor HP / WhatsApp',
                help_text='Digunakan untuk notifikasi WhatsApp. Format: 08xx atau 628xx.',
            ),
        ),
        # Buat tabel KonfigurasiWAGateway
        migrations.CreateModel(
            name='KonfigurasiWAGateway',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('api_url', models.CharField(
                    default='http://36.91.220.133:3000', max_length=255,
                    verbose_name='URL Gateway',
                )),
                ('token_pengirim', models.CharField(
                    max_length=100, verbose_name='Token / Nomor Pengirim',
                )),
                ('aktif', models.BooleanField(default=True, verbose_name='Aktifkan Notifikasi WA')),
                ('diperbarui_pada', models.DateTimeField(auto_now=True, verbose_name='Terakhir Diperbarui')),
            ],
            options={
                'verbose_name': 'Konfigurasi WA Gateway',
                'verbose_name_plural': 'Konfigurasi WA Gateway',
            },
        ),
        # Seed data awal
        migrations.RunPython(
            lambda apps, schema_editor: apps.get_model('core', 'KonfigurasiWAGateway').objects.get_or_create(
                pk=1,
                defaults={
                    'api_url': 'http://36.91.220.133:3000',
                    'token_pengirim': '6288287691107',
                    'aktif': True,
                },
            ),
            reverse_code=lambda apps, schema_editor: apps.get_model('core', 'KonfigurasiWAGateway').objects.filter(pk=1).delete(),
        ),
    ]
