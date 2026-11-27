from django.db import migrations


def isi_jenis_standar_list(apps, schema_editor):
    FormulirPermohonan = apps.get_model('core', 'FormulirPermohonan')
    for f in FormulirPermohonan.objects.exclude(jenis_standar='').iterator():
        if not f.jenis_standar_list:
            f.jenis_standar_list = [f.jenis_standar]
            f.save(update_fields=['jenis_standar_list'])


def kosongkan_jenis_standar_list(apps, schema_editor):
    FormulirPermohonan = apps.get_model('core', 'FormulirPermohonan')
    FormulirPermohonan.objects.update(jenis_standar_list=[])


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0050_tambah_multi_standar'),
    ]

    operations = [
        migrations.RunPython(isi_jenis_standar_list, kosongkan_jenis_standar_list),
    ]
