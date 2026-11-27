"""
Management command: import hari libur nasional & cuti bersama Indonesia.
Data bersumber dari Surat Keputusan Bersama (SKB) 3 Menteri.

Usage:
    python manage.py import_hari_libur          # import tahun berjalan
    python manage.py import_hari_libur --tahun 2026
    python manage.py import_hari_libur --replace  # hapus data lama tahun tsb dulu
"""
from django.core.management.base import BaseCommand
from datetime import date


# Data SKB 3 Menteri — update tiap tahun
HARI_LIBUR_DATA = {
    2025: [
        (date(2025, 1, 1),   "Tahun Baru Masehi"),
        (date(2025, 1, 27),  "Cuti Bersama Isra Mikraj"),
        (date(2025, 1, 28),  "Isra Mikraj Nabi Muhammad SAW"),
        (date(2025, 1, 29),  "Cuti Bersama Tahun Baru Imlek"),
        (date(2025, 1, 30),  "Tahun Baru Imlek 2576"),
        (date(2025, 3, 29),  "Hari Raya Nyepi"),
        (date(2025, 3, 31),  "Cuti Bersama Idul Fitri"),
        (date(2025, 4, 1),   "Cuti Bersama Idul Fitri"),
        (date(2025, 4, 2),   "Hari Raya Idul Fitri 1446 H"),
        (date(2025, 4, 3),   "Hari Raya Idul Fitri 1446 H"),
        (date(2025, 4, 4),   "Cuti Bersama Idul Fitri"),
        (date(2025, 4, 7),   "Cuti Bersama Idul Fitri"),
        (date(2025, 4, 18),  "Wafat Isa Al Masih"),
        (date(2025, 5, 1),   "Hari Buruh Internasional"),
        (date(2025, 5, 12),  "Hari Raya Waisak"),
        (date(2025, 5, 13),  "Cuti Bersama Waisak"),
        (date(2025, 5, 29),  "Kenaikan Isa Al Masih"),
        (date(2025, 6, 1),   "Hari Lahir Pancasila"),
        (date(2025, 6, 6),   "Hari Raya Idul Adha 1446 H"),
        (date(2025, 6, 9),   "Cuti Bersama Idul Adha"),
        (date(2025, 6, 27),  "Tahun Baru Islam 1447 H"),
        (date(2025, 8, 17),  "Hari Kemerdekaan RI"),
        (date(2025, 9, 5),   "Maulid Nabi Muhammad SAW"),
        (date(2025, 12, 25), "Hari Raya Natal"),
        (date(2025, 12, 26), "Cuti Bersama Natal"),
    ],
    2026: [
        (date(2026, 1, 1),   "Tahun Baru Masehi"),
        (date(2026, 1, 16),  "Isra Mikraj Nabi Muhammad SAW"),
        (date(2026, 2, 17),  "Tahun Baru Imlek 2577"),
        (date(2026, 3, 19),  "Hari Raya Nyepi"),
        (date(2026, 3, 20),  "Hari Raya Idul Fitri 1447 H"),
        (date(2026, 3, 21),  "Hari Raya Idul Fitri 1447 H"),
        (date(2026, 4, 3),   "Wafat Isa Al Masih"),
        (date(2026, 5, 1),   "Hari Buruh Internasional"),
        (date(2026, 5, 14),  "Kenaikan Isa Al Masih"),
        (date(2026, 5, 31),  "Hari Raya Waisak"),
        (date(2026, 5, 27),  "Hari Raya Idul Adha 1447 H"),
        (date(2026, 6, 1),   "Hari Lahir Pancasila"),
        (date(2026, 6, 17),  "Tahun Baru Islam 1448 H"),
        (date(2026, 8, 17),  "Hari Kemerdekaan RI"),
        (date(2026, 8, 25),  "Maulid Nabi Muhammad SAW"),
        (date(2026, 12, 25), "Hari Raya Natal"),
    ],
    # 2027–2030: estimasi berdasarkan kalender hijriah & kalender tetap.
    # Harap diverifikasi dan dikoreksi via /admin/core/harilibur/ saat SKB resmi terbit.
    2027: [
        (date(2027, 1, 1),   "Tahun Baru Masehi"),
        (date(2027, 1, 6),   "Isra Mikraj Nabi Muhammad SAW (est.)"),
        (date(2027, 2, 6),   "Tahun Baru Imlek 2578"),
        (date(2027, 3, 9),   "Hari Raya Idul Fitri 1448 H (est.)"),
        (date(2027, 3, 10),  "Hari Raya Idul Fitri 1448 H (est.)"),
        (date(2027, 3, 26),  "Wafat Isa Al Masih"),
        (date(2027, 3, 28),  "Hari Raya Nyepi (est.)"),
        (date(2027, 5, 1),   "Hari Buruh Internasional"),
        (date(2027, 5, 6),   "Kenaikan Isa Al Masih"),
        (date(2027, 5, 16),  "Hari Raya Idul Adha 1448 H (est.)"),
        (date(2027, 5, 20),  "Hari Raya Waisak (est.)"),
        (date(2027, 6, 1),   "Hari Lahir Pancasila"),
        (date(2027, 6, 6),   "Tahun Baru Islam 1449 H (est.)"),
        (date(2027, 8, 14),  "Maulid Nabi Muhammad SAW (est.)"),
        (date(2027, 8, 17),  "Hari Kemerdekaan RI"),
        (date(2027, 12, 25), "Hari Raya Natal"),
        (date(2027, 12, 26), "Cuti Bersama Natal"),
    ],
    2028: [
        (date(2028, 1, 1),   "Tahun Baru Masehi"),
        (date(2028, 1, 26),  "Isra Mikraj Nabi Muhammad SAW (est.)"),
        (date(2028, 1, 26),  "Tahun Baru Imlek 2579"),
        (date(2028, 2, 26),  "Hari Raya Idul Fitri 1449 H (est.)"),
        (date(2028, 2, 27),  "Hari Raya Idul Fitri 1449 H (est.)"),
        (date(2028, 3, 16),  "Hari Raya Nyepi (est.)"),
        (date(2028, 4, 14),  "Wafat Isa Al Masih"),
        (date(2028, 5, 1),   "Hari Buruh Internasional"),
        (date(2028, 5, 4),   "Hari Raya Idul Adha 1449 H (est.)"),
        (date(2028, 5, 18),  "Kenaikan Isa Al Masih"),
        (date(2028, 5, 25),  "Tahun Baru Islam 1450 H (est.)"),
        (date(2028, 6, 1),   "Hari Lahir Pancasila"),
        (date(2028, 6, 4),   "Hari Raya Waisak (est.)"),
        (date(2028, 8, 2),   "Maulid Nabi Muhammad SAW (est.)"),
        (date(2028, 8, 17),  "Hari Kemerdekaan RI"),
        (date(2028, 12, 25), "Hari Raya Natal"),
        (date(2028, 12, 26), "Cuti Bersama Natal"),
    ],
    2029: [
        (date(2029, 1, 1),   "Tahun Baru Masehi"),
        (date(2029, 1, 14),  "Isra Mikraj Nabi Muhammad SAW (est.)"),
        (date(2029, 2, 13),  "Tahun Baru Imlek 2580"),
        (date(2029, 2, 14),  "Hari Raya Idul Fitri 1450 H (est.)"),
        (date(2029, 2, 15),  "Hari Raya Idul Fitri 1450 H (est.)"),
        (date(2029, 3, 5),   "Hari Raya Nyepi (est.)"),
        (date(2029, 3, 30),  "Wafat Isa Al Masih"),
        (date(2029, 4, 24),  "Hari Raya Idul Adha 1450 H (est.)"),
        (date(2029, 5, 1),   "Hari Buruh Internasional"),
        (date(2029, 5, 14),  "Tahun Baru Islam 1451 H (est.)"),
        (date(2029, 5, 17),  "Kenaikan Isa Al Masih"),
        (date(2029, 5, 24),  "Hari Raya Waisak (est.)"),
        (date(2029, 6, 1),   "Hari Lahir Pancasila"),
        (date(2029, 7, 22),  "Maulid Nabi Muhammad SAW (est.)"),
        (date(2029, 8, 17),  "Hari Kemerdekaan RI"),
        (date(2029, 12, 25), "Hari Raya Natal"),
        (date(2029, 12, 26), "Cuti Bersama Natal"),
    ],
    2030: [
        (date(2030, 1, 1),   "Tahun Baru Masehi"),
        (date(2030, 1, 3),   "Isra Mikraj Nabi Muhammad SAW (est.)"),
        (date(2030, 2, 3),   "Tahun Baru Imlek 2581"),
        (date(2030, 2, 4),   "Hari Raya Idul Fitri 1451 H (est.)"),
        (date(2030, 2, 5),   "Hari Raya Idul Fitri 1451 H (est.)"),
        (date(2030, 3, 25),  "Hari Raya Nyepi (est.)"),
        (date(2030, 4, 14),  "Hari Raya Idul Adha 1451 H (est.)"),
        (date(2030, 4, 19),  "Wafat Isa Al Masih"),
        (date(2030, 5, 1),   "Hari Buruh Internasional"),
        (date(2030, 5, 3),   "Tahun Baru Islam 1452 H (est.)"),
        (date(2030, 5, 9),   "Kenaikan Isa Al Masih"),
        (date(2030, 5, 14),  "Hari Raya Waisak (est.)"),
        (date(2030, 6, 1),   "Hari Lahir Pancasila"),
        (date(2030, 7, 11),  "Maulid Nabi Muhammad SAW (est.)"),
        (date(2030, 8, 17),  "Hari Kemerdekaan RI"),
        (date(2030, 12, 25), "Hari Raya Natal"),
        (date(2030, 12, 26), "Cuti Bersama Natal"),
    ],
}


class Command(BaseCommand):
    help = 'Import hari libur nasional & cuti bersama Indonesia'

    def add_arguments(self, parser):
        parser.add_argument('--tahun', type=int, default=None)
        parser.add_argument('--replace', action='store_true', help='Hapus data lama tahun tersebut sebelum import')

    def handle(self, *args, **options):
        from apps.core.models_hari_libur import HariLibur
        from django.utils import timezone

        tahun = options['tahun'] or timezone.now().year
        data = HARI_LIBUR_DATA.get(tahun)

        if not data:
            self.stdout.write(self.style.ERROR(f'Data tahun {tahun} belum tersedia. Tambahkan ke HARI_LIBUR_DATA.'))
            return

        if options['replace']:
            deleted, _ = HariLibur.objects.filter(tanggal__year=tahun).delete()
            self.stdout.write(f'Hapus {deleted} data lama tahun {tahun}.')

        dibuat = 0
        skip = 0
        for tgl, ket in data:
            _, created = HariLibur.objects.get_or_create(tanggal=tgl, defaults={'keterangan': ket})
            if created:
                dibuat += 1
            else:
                skip += 1

        self.stdout.write(self.style.SUCCESS(
            f'Tahun {tahun}: {dibuat} hari libur diimport, {skip} sudah ada.'
        ))
