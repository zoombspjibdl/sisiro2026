from django.core.management.base import BaseCommand
from django.utils import timezone
from dateutil.relativedelta import relativedelta


class Command(BaseCommand):
    help = 'Kirim WA pengingat bulanan surveilen & resertifikasi (dijalankan tiap tgl 15)'

    def handle(self, *args, **options):
        from apps.core.models_form import FormulirPermohonan
        from apps.core.utils_wa import notif_surveilen_bulanan, notif_resertifikasi_bulanan

        hari_ini = timezone.now().date()
        kirim_surveilen = 0
        kirim_resertifikasi = 0
        lewati = 0

        qs = FormulirPermohonan.objects.filter(
            status='TERBIT',
            tanggal_terbit_sertifikat__isnull=False,
        ).exclude(jenis_permohonan='SURVEILEN')

        for f in qs:
            if not f.telepon_pemohon:
                lewati += 1
                continue

            tgl_terbit = f.tanggal_terbit_sertifikat
            tgl_kadaluarsa = tgl_terbit + relativedelta(years=5)
            tgl_batas_surveilen = tgl_terbit + relativedelta(years=1)
            tgl_mulai_surveilen = tgl_terbit + relativedelta(months=6)
            tgl_mulai_resertifikasi = tgl_kadaluarsa - relativedelta(months=6)

            # Window surveilen: 6 bln setelah terbit s/d 1 tahun setelah terbit
            if tgl_mulai_surveilen <= hari_ini <= tgl_batas_surveilen:
                ok = notif_surveilen_bulanan(f, tgl_batas_surveilen)
                if ok:
                    kirim_surveilen += 1
                    self.stdout.write(f'  [SURVEILEN] {f.nama_perusahaan} -> {f.telepon_pemohon}')
                else:
                    self.stdout.write(self.style.WARNING(f'  [GAGAL] {f.nama_perusahaan}'))

            # Window resertifikasi: 6 bln sebelum kadaluarsa s/d kadaluarsa
            elif tgl_mulai_resertifikasi <= hari_ini <= tgl_kadaluarsa:
                sisa_bulan = (tgl_kadaluarsa.year - hari_ini.year) * 12 + (tgl_kadaluarsa.month - hari_ini.month)
                ok = notif_resertifikasi_bulanan(f, tgl_kadaluarsa, sisa_bulan)
                if ok:
                    kirim_resertifikasi += 1
                    self.stdout.write(f'  [RESERTIFIKASI] {f.nama_perusahaan} -> {f.telepon_pemohon}')
                else:
                    self.stdout.write(self.style.WARNING(f'  [GAGAL] {f.nama_perusahaan}'))

        self.stdout.write(self.style.SUCCESS(
            f'Selesai: {kirim_surveilen} surveilen, {kirim_resertifikasi} resertifikasi dikirim. '
            f'{lewati} dilewati (no HP kosong).'
        ))
