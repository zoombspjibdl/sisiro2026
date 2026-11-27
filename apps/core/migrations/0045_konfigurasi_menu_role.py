from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0044_tambah_apikey_wa'),
    ]

    operations = [
        migrations.CreateModel(
            name='KonfigurasiMenuRole',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False)),
                ('role', models.CharField(max_length=20, unique=True, verbose_name='Role',
                    choices=[('ADMIN','Admin'),('VERIFIKATOR','Verifikator'),('PIC_OPERASIONAL','PIC Operasional')])),
                ('menu_dashboard',          models.BooleanField(default=True,  verbose_name='Dashboard')),
                ('menu_formulir',           models.BooleanField(default=True,  verbose_name='Daftar Formulir Permohonan')),
                ('menu_kaji_ulang',         models.BooleanField(default=True,  verbose_name='Kaji Ulang Permohonan')),
                ('menu_audit_lapangan',     models.BooleanField(default=True,  verbose_name='Audit Lapangan')),
                ('menu_tindakan_perbaikan', models.BooleanField(default=True,  verbose_name='Tindakan Perbaikan')),
                ('menu_evaluasi_audit',     models.BooleanField(default=True,  verbose_name='Evaluasi Audit')),
                ('menu_pengguna',           models.BooleanField(default=False, verbose_name='Pengguna')),
                ('menu_setting_sftp',       models.BooleanField(default=False, verbose_name='Setting SFTP')),
                ('menu_setting_notifikasi', models.BooleanField(default=False, verbose_name='Setting Notifikasi')),
            ],
            options={'verbose_name': 'Konfigurasi Menu', 'verbose_name_plural': 'Konfigurasi Menu', 'ordering': ['role']},
        ),
        migrations.RunPython(
            code=lambda apps, se: _seed(apps),
            reverse_code=lambda apps, se: apps.get_model('core','KonfigurasiMenuRole').objects.all().delete(),
        ),
    ]


def _seed(apps):
    M = apps.get_model('core', 'KonfigurasiMenuRole')
    M.objects.get_or_create(role='ADMIN', defaults={
        'menu_dashboard': True, 'menu_formulir': True, 'menu_kaji_ulang': True,
        'menu_audit_lapangan': True, 'menu_tindakan_perbaikan': True, 'menu_evaluasi_audit': True,
        'menu_pengguna': True, 'menu_setting_sftp': True, 'menu_setting_notifikasi': True,
    })
    M.objects.get_or_create(role='VERIFIKATOR', defaults={
        'menu_dashboard': True, 'menu_formulir': True, 'menu_kaji_ulang': True,
        'menu_audit_lapangan': True, 'menu_tindakan_perbaikan': True, 'menu_evaluasi_audit': True,
        'menu_pengguna': False, 'menu_setting_sftp': False, 'menu_setting_notifikasi': False,
    })
    M.objects.get_or_create(role='PIC_OPERASIONAL', defaults={
        'menu_dashboard': True, 'menu_formulir': True, 'menu_kaji_ulang': True,
        'menu_audit_lapangan': True, 'menu_tindakan_perbaikan': True, 'menu_evaluasi_audit': True,
        'menu_pengguna': False, 'menu_setting_sftp': False, 'menu_setting_notifikasi': False,
    })
