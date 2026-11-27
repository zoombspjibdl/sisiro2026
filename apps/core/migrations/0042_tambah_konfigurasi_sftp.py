from django.db import migrations, models


def seed_konfigurasi_sftp(apps, schema_editor):
    KonfigurasiSFTP = apps.get_model('core', 'KonfigurasiSFTP')
    KonfigurasiSFTP.objects.get_or_create(
        id=1,
        defaults={
            'host': '36.91.220.134',
            'port': 22,
            'username': 'bspji-node',
            'password': 'GantiPassword123',
            'private_key_path': '',
            'remote_dir': '/home/bspji-node/sertifikat/',
            'timeout': 15,
        },
    )


def hapus_konfigurasi_sftp(apps, schema_editor):
    KonfigurasiSFTP = apps.get_model('core', 'KonfigurasiSFTP')
    KonfigurasiSFTP.objects.filter(id=1).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0041_tambah_sftp_audit_trail'),
    ]

    operations = [
        migrations.CreateModel(
            name='KonfigurasiSFTP',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('host', models.CharField(max_length=255, verbose_name='Alamat IP / Host Server Tujuan')),
                ('port', models.PositiveIntegerField(default=22, verbose_name='Port SSH')),
                ('username', models.CharField(max_length=100, verbose_name='Username')),
                ('password', models.CharField(blank=True, max_length=255, verbose_name='Password')),
                ('private_key_path', models.CharField(
                    blank=True, max_length=500,
                    verbose_name='Path Private Key',
                    help_text='Kosongkan jika menggunakan password.',
                )),
                ('remote_dir', models.CharField(
                    default='/home/bspji-node/sertifikat/',
                    max_length=500,
                    verbose_name='Direktori Tujuan di Server',
                )),
                ('timeout', models.PositiveIntegerField(default=15, verbose_name='Timeout Koneksi (detik)')),
                ('diperbarui_pada', models.DateTimeField(auto_now=True, verbose_name='Terakhir Diperbarui')),
            ],
            options={
                'verbose_name': 'Konfigurasi Server SFTP',
                'verbose_name_plural': 'Konfigurasi Server SFTP',
            },
        ),
        migrations.RunPython(seed_konfigurasi_sftp, hapus_konfigurasi_sftp),
    ]
