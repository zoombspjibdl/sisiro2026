from datetime import date, timedelta
from functools import lru_cache


@lru_cache(maxsize=1)
def _get_libur_set():
    """Cache set tanggal libur dari DB. Cache di-reset tiap request via invalidasi manual."""
    from .models_hari_libur import HariLibur
    return set(HariLibur.objects.values_list('tanggal', flat=True))


def invalidate_libur_cache():
    _get_libur_set.cache_clear()


def hitung_hari_kerja(tgl_mulai: date, tgl_selesai: date, jeda_list=None) -> int:
    """
    Hitung jumlah hari kerja antara tgl_mulai dan tgl_selesai.
    Exclude: Sabtu, Minggu, hari libur nasional, dan periode jeda SPM.
    jeda_list: list of (mulai_jeda, selesai_jeda) tuples
    """
    if tgl_selesai <= tgl_mulai:
        return 0
    libur = _get_libur_set()

    # Bangun set hari yang dijeda
    jeda_hari = set()
    if jeda_list:
        for mulai, selesai in jeda_list:
            if selesai is None:
                selesai = tgl_selesai  # jeda masih aktif
            cur = mulai
            while cur <= selesai:
                jeda_hari.add(cur)
                cur += timedelta(days=1)

    count = 0
    current = tgl_mulai
    while current < tgl_selesai:
        if current.weekday() < 5 and current not in libur and current not in jeda_hari:
            count += 1
        current += timedelta(days=1)
    return count


SPM_HARI = 28

# Batas hari kerja kumulatif per tahap
TAHAP_BATAS = {
    'DIAJUKAN':     3,
    'DIVERIFIKASI': 8,
    'DISETUJUI':    11,
    'AUDIT':        23,
}

STATUS_SELESAI = ('TERBIT', 'DITOLAK')


def hitung_deadline_spm(tgl_mulai: date, jeda_list=None) -> date:
    """Hitung tanggal perkiraan SPM berakhir (28 hari kerja dari tgl_mulai, exclude jeda)."""
    libur = _get_libur_set()

    jeda_hari = set()
    if jeda_list:
        from django.utils import timezone
        hari_ini = timezone.now().date()
        for mulai, selesai in jeda_list:
            if selesai is None:
                selesai = hari_ini + timedelta(days=365)  # estimasi jeda aktif
            cur = mulai
            while cur <= selesai:
                jeda_hari.add(cur)
                cur += timedelta(days=1)

    count = 0
    current = tgl_mulai
    while count < SPM_HARI:
        current += timedelta(days=1)
        if current.weekday() < 5 and current not in libur and current not in jeda_hari:
            count += 1
    return current


def hitung_sla(formulir):
    """
    Hitung SLA untuk satu formulir, memperhitungkan jeda SPM.
    """
    from django.utils import timezone
    from .models_jeda_spm import JedaSPM

    tgl_mulai = formulir.dibuat_pada.date()

    # Ambil semua jeda untuk formulir ini
    jeda_list = list(
        JedaSPM.objects.filter(formulir=formulir)
        .values_list('mulai_jeda', 'selesai_jeda')
    )
    jeda_aktif = any(s is None for _, s in jeda_list)

    if formulir.status in STATUS_SELESAI:
        tgl_selesai = formulir.diperbarui_pada.date()
        hari_terpakai = hitung_hari_kerja(tgl_mulai, tgl_selesai, jeda_list)
        return {
            'selesai': True,
            'jeda_aktif': False,
            'hari_berjalan': hari_terpakai,
            'sisa': SPM_HARI - hari_terpakai,
            'persen': min(100, round(hari_terpakai / SPM_HARI * 100)),
            'warna': 'hijau' if hari_terpakai <= SPM_HARI else 'merah',
            'batas_tahap': None,
            'terlambat_tahap': False,
            'terlambat_spm': hari_terpakai > SPM_HARI,
            'tgl_deadline': hitung_deadline_spm(tgl_mulai, jeda_list),
        }

    tgl_hari_ini = timezone.now().date()
    hari_berjalan = hitung_hari_kerja(tgl_mulai, tgl_hari_ini, jeda_list)
    sisa = SPM_HARI - hari_berjalan
    batas_tahap = TAHAP_BATAS.get(formulir.status)
    terlambat_tahap = batas_tahap is not None and hari_berjalan > batas_tahap
    tgl_deadline = hitung_deadline_spm(tgl_mulai, jeda_list)

    if jeda_aktif:
        warna = 'biru'   # sedang dijeda
    elif sisa <= 3:
        warna = 'merah'
    elif sisa <= 7:
        warna = 'kuning'
    else:
        warna = 'hijau'

    return {
        'selesai': False,
        'jeda_aktif': jeda_aktif,
        'hari_berjalan': hari_berjalan,
        'sisa': sisa,
        'persen': min(100, round(hari_berjalan / SPM_HARI * 100)),
        'warna': warna,
        'batas_tahap': batas_tahap,
        'terlambat_tahap': terlambat_tahap,
        'terlambat_spm': sisa < 0,
        'tgl_deadline': tgl_deadline,
    }
