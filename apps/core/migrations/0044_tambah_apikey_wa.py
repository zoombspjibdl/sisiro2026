from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0043_tambah_nohp_dan_wa_gateway'),
    ]

    operations = [
        migrations.AddField(
            model_name='konfigurasiwagateway',
            name='api_key',
            field=models.CharField(
                max_length=255, blank=True,
                verbose_name='API Key',
                help_text='API Key user di CloudLinkd/gateway.',
            ),
        ),
    ]
