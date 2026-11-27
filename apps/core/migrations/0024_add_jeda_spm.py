from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0023_add_tanggal_terbit_sertifikat'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='JedaSPM',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('mulai_jeda', models.DateField(verbose_name='Mulai Jeda')),
                ('selesai_jeda', models.DateField(blank=True, null=True, verbose_name='Selesai Jeda')),
                ('alasan', models.TextField(verbose_name='Alasan Jeda')),
                ('resume_otomatis', models.BooleanField(default=False, verbose_name='Resume Otomatis')),
                ('dibuat_pada', models.DateTimeField(auto_now_add=True)),
                ('dijeda_oleh', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL, verbose_name='Dijeda Oleh')),
                ('formulir', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='jeda_spm', to='core.formulirpermohonan', verbose_name='Formulir Permohonan')),
            ],
            options={
                'verbose_name': 'Jeda SPM',
                'verbose_name_plural': 'Jeda SPM',
                'ordering': ['-mulai_jeda'],
            },
        ),
    ]
