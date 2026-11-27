import uuid
from django.db import migrations, models


def generate_tokens_for_existing(apps, schema_editor):
    """Isi tracking_token unik untuk setiap permohonan yang sudah ada."""
    FormulirPermohonan = apps.get_model('core', 'FormulirPermohonan')
    for obj in FormulirPermohonan.objects.all():
        obj.tracking_token = str(uuid.uuid4())
        obj.save(update_fields=['tracking_token'])


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0037_add_penilaian_per_auditor'),
    ]

    operations = [
        # Step 1: tambah kolom tanpa unique, boleh null dulu
        migrations.AddField(
            model_name='formulirpermohonan',
            name='tracking_token',
            field=models.CharField(
                max_length=36,
                null=True,
                blank=True,
                verbose_name='Token Tracking',
            ),
        ),
        # Step 2: isi token unik untuk semua baris yang ada
        migrations.RunPython(generate_tokens_for_existing, migrations.RunPython.noop),
        # Step 3: ubah ke UUIDField final dengan unique=True
        migrations.AlterField(
            model_name='formulirpermohonan',
            name='tracking_token',
            field=models.UUIDField(
                default=uuid.uuid4,
                editable=False,
                unique=True,
                verbose_name='Token Tracking',
                help_text='Token unik untuk lacak status permohonan tanpa login.',
            ),
        ),
    ]
