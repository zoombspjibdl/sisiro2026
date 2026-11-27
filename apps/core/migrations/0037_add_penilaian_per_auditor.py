from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0036_add_ba_ttd_upload'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='PenilaianPerAuditor',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nilai_1', models.PositiveSmallIntegerField(blank=True, choices=[(1, '1 - Kurang'), (2, '2 - Cukup'), (3, '3 - Baik'), (4, '4 - Amat Baik')], null=True)),
                ('nilai_2', models.PositiveSmallIntegerField(blank=True, choices=[(1, '1 - Kurang'), (2, '2 - Cukup'), (3, '3 - Baik'), (4, '4 - Amat Baik')], null=True)),
                ('nilai_3', models.PositiveSmallIntegerField(blank=True, choices=[(1, '1 - Kurang'), (2, '2 - Cukup'), (3, '3 - Baik'), (4, '4 - Amat Baik')], null=True)),
                ('nilai_4', models.PositiveSmallIntegerField(blank=True, choices=[(1, '1 - Kurang'), (2, '2 - Cukup'), (3, '3 - Baik'), (4, '4 - Amat Baik')], null=True)),
                ('nilai_5', models.PositiveSmallIntegerField(blank=True, choices=[(1, '1 - Kurang'), (2, '2 - Cukup'), (3, '3 - Baik'), (4, '4 - Amat Baik')], null=True)),
                ('nilai_6', models.PositiveSmallIntegerField(blank=True, choices=[(1, '1 - Kurang'), (2, '2 - Cukup'), (3, '3 - Baik'), (4, '4 - Amat Baik')], null=True)),
                ('nilai_7', models.PositiveSmallIntegerField(blank=True, choices=[(1, '1 - Kurang'), (2, '2 - Cukup'), (3, '3 - Baik'), (4, '4 - Amat Baik')], null=True)),
                ('nilai_8', models.PositiveSmallIntegerField(blank=True, choices=[(1, '1 - Kurang'), (2, '2 - Cukup'), (3, '3 - Baik'), (4, '4 - Amat Baik')], null=True)),
                ('auditor', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='penilaian_diterima', to=settings.AUTH_USER_MODEL, verbose_name='Auditor')),
                ('penugasan', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='penilaian_per_auditor', to='core.penugasanaudit', verbose_name='Penugasan Audit')),
            ],
            options={
                'verbose_name': 'Penilaian Per Auditor',
                'verbose_name_plural': 'Penilaian Per Auditor',
                'unique_together': {('penugasan', 'auditor')},
            },
        ),
    ]
