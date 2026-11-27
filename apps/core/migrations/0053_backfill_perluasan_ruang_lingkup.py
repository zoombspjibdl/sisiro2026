from django.db import migrations


def pecah_surveilen_perluasan(apps, schema_editor):
    FormulirPermohonan = apps.get_model('core', 'FormulirPermohonan')
    FormulirPermohonan.objects.filter(jenis_permohonan='SURVEILEN_PERLUASAN').update(
        jenis_permohonan='SURVEILEN',
        perluasan_ruang_lingkup=True,
    )


def gabung_kembali_surveilen_perluasan(apps, schema_editor):
    FormulirPermohonan = apps.get_model('core', 'FormulirPermohonan')
    FormulirPermohonan.objects.filter(
        jenis_permohonan='SURVEILEN', perluasan_ruang_lingkup=True
    ).update(jenis_permohonan='SURVEILEN_PERLUASAN', perluasan_ruang_lingkup=False)


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0052_tambah_perluasan_ruang_lingkup'),
    ]

    operations = [
        migrations.RunPython(pecah_surveilen_perluasan, gabung_kembali_surveilen_perluasan),
    ]
