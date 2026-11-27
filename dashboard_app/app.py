"""
Dashboard Gabungan BSPJI Bandar Lampung
Menggabungkan data SISIRO (Sertifikasi SNI) dan Kalibrasi App
Port: 8002  |  Read-only, tidak mengubah data apapun
"""
import sqlite3
from datetime import date
from flask import Flask, render_template, jsonify

app = Flask(__name__)

SISIRO_DB = '/home/bspji-node/sisiro/db.sqlite3'
KALIB_DB  = '/home/bspji-node/kalibrasi_app/instance/kalibrasi_simple.db'


# ── DB helper (read-only) ─────────────────────────────────────────────────────

def query(db_path, sql, params=()):
    try:
        con = sqlite3.connect(f'file:{db_path}?mode=ro', uri=True, timeout=5)
        con.row_factory = sqlite3.Row
        rows = con.execute(sql, params).fetchall()
        con.close()
        return rows
    except Exception as e:
        print(f"[DB ERROR] {db_path}: {e}")
        return []


def scalar(db_path, sql, params=()):
    rows = query(db_path, sql, params)
    return rows[0][0] if rows else 0


# ── SISIRO ────────────────────────────────────────────────────────────────────

def get_sisiro_stats():
    total = scalar(SISIRO_DB, "SELECT COUNT(*) FROM core_formulirpermohonan")
    def c(s): return scalar(SISIRO_DB,
        "SELECT COUNT(*) FROM core_formulirpermohonan WHERE status=?", (s,))
    return {
        'total': total,
        'diajukan':    c('DIAJUKAN'),
        'diverifikasi':c('DIVERIFIKASI'),
        'disetujui':   c('DISETUJUI'),
        'audit':       c('AUDIT'),
        'terbit':      c('TERBIT'),
        'ditolak':     c('DITOLAK'),
    }


def get_sisiro_spm():
    rows = query(SISIRO_DB, """
        SELECT id, nama_perusahaan, nama_pemohon, status, dibuat_pada
        FROM core_formulirpermohonan
        WHERE status NOT IN ('TERBIT','DITOLAK','DRAFT')
        ORDER BY dibuat_pada ASC
    """)
    today = date.today()
    SPM = 28
    result = []
    for r in rows:
        tgl = date.fromisoformat(r['dibuat_pada'][:10])
        delta = (today - tgl).days
        hari_kerja = int(delta * 5 / 7)
        sisa = SPM - hari_kerja
        pct = min(100, round(hari_kerja / SPM * 100))
        warna = 'merah' if sisa <= 3 else ('kuning' if sisa <= 7 else 'hijau')
        result.append({
            'id': r['id'],
            'perusahaan': r['nama_perusahaan'],
            'pemohon': r['nama_pemohon'],
            'status': r['status'],
            'tgl_mulai': tgl.strftime('%d/%m/%Y'),
            'hari_kerja': hari_kerja,
            'sisa': sisa,
            'pct': pct,
            'warna': warna,
        })
    return result


def get_sisiro_berlangsung():
    rows = query(SISIRO_DB, """
        SELECT id, nama_perusahaan, nama_pemohon, status,
               jenis_permohonan, dibuat_pada
        FROM core_formulirpermohonan
        WHERE status IN ('DIAJUKAN','DIVERIFIKASI','DISETUJUI','AUDIT')
        ORDER BY dibuat_pada DESC
        LIMIT 10
    """)
    return [dict(r) for r in rows]


def get_sisiro_perusahaan():
    rows = query(SISIRO_DB, """
        SELECT nama_perusahaan,
               COUNT(*) as total,
               SUM(CASE WHEN status='TERBIT'  THEN 1 ELSE 0 END) as terbit,
               SUM(CASE WHEN status NOT IN ('TERBIT','DITOLAK') THEN 1 ELSE 0 END) as aktif
        FROM core_formulirpermohonan
        GROUP BY nama_perusahaan
        ORDER BY total DESC
        LIMIT 20
    """)
    return [dict(r) for r in rows]


# ── KALIBRASI ─────────────────────────────────────────────────────────────────

def get_kalib_stats():
    def c(where): return scalar(KALIB_DB,
        f"SELECT COUNT(*) FROM calibration_job WHERE {where}")
    today = date.today().isoformat()
    return {
        'total':   scalar(KALIB_DB, "SELECT COUNT(*) FROM calibration_job"),
        'aktif':   c("status IN ('akan_dilakukan','sedang_dilakukan')"),
        'selesai': c("status='selesai'"),
        # job aktif yang smp_deadline sudah lewat hari ini
        'lewat':   c(f"status IN ('akan_dilakukan','sedang_dilakukan') AND smp_deadline < '{today}'"),
        # job aktif dengan sisa hari <= 5 (peringatan)
        'warning': c(f"status IN ('akan_dilakukan','sedang_dilakukan') AND smp_status='peringatan'"),
        # job aktif dengan smp sudah habis/terlewati
        'overdue': c(f"status IN ('akan_dilakukan','sedang_dilakukan') AND smp_status IN ('habis','terlewati')"),
    }


def hitung_hari_kerja(start, end):
    """Hitung hari kerja (Senin-Jumat) antara dua tanggal, tidak termasuk start_date."""
    if start >= end:
        return 0
    count = 0
    cur = start
    while cur < end:
        cur = date.fromordinal(cur.toordinal() + 1)
        if cur.weekday() < 5:  # Senin=0 .. Jumat=4
            count += 1
    return count


def get_kalib_spm():
    rows = query(KALIB_DB, """
        SELECT cj.id, c.name as perusahaan, cj.equipment_name,
               cj.status, cj.smp_status, cj.start_date, cj.smp_deadline,
               et.name as jenis_alat
        FROM calibration_job cj
        JOIN company c       ON c.id  = cj.company_id
        JOIN equipment_type et ON et.id = cj.equipment_type_id
        WHERE cj.status IN ('akan_dilakukan','sedang_dilakukan')
        ORDER BY cj.smp_deadline ASC
        LIMIT 20
    """)
    today = date.today()
    SPM_KALIB = 13
    result = []
    for r in rows:
        sisa_hk = SPM_KALIB  # default: belum mulai
        used_hk = 0
        pct = 0

        if r['start_date'] and r['status'] != 'akan_dilakukan':
            try:
                start = date.fromisoformat(r['start_date'])
                if today > start:
                    used_hk = hitung_hari_kerja(start, today)
                    sisa_hk = max(0, SPM_KALIB - used_hk)
                    pct = min(100, round(used_hk / SPM_KALIB * 100))
            except Exception:
                pass

        smp = r['smp_status'] or 'aman'
        if smp in ('habis', 'terlewati'):
            warna = 'merah'
        elif smp == 'peringatan':
            warna = 'kuning'
        else:
            warna = 'hijau'

        result.append({
            'id': r['id'],
            'perusahaan': r['perusahaan'],
            'alat': r['equipment_name'],
            'jenis_alat': r['jenis_alat'],
            'status': r['status'],
            'smp_status': smp,
            'start_date': r['start_date'] or '-',
            'smp_deadline': r['smp_deadline'] or '-',
            'used_hk': used_hk,
            'sisa_hk': sisa_hk,
            'pct': pct,
            'warna': warna,
        })
    return result


def get_tren_bulanan():
    """Tren permohonan masuk 6 bulan terakhir untuk chart"""
    sni_rows = query(SISIRO_DB, """
        SELECT strftime('%Y-%m', dibuat_pada) as bln, COUNT(*) as total
        FROM core_formulirpermohonan
        GROUP BY bln ORDER BY bln DESC LIMIT 6
    """)
    kalib_rows = query(KALIB_DB, """
        SELECT strftime('%Y-%m', start_date) as bln, COUNT(*) as total
        FROM calibration_job
        GROUP BY bln ORDER BY bln DESC LIMIT 6
    """)
    # gabungkan semua bulan
    bulan_set = set()
    for r in sni_rows: bulan_set.add(r['bln'])
    for r in kalib_rows: bulan_set.add(r['bln'])
    bulan_list = sorted(bulan_set)[-6:]

    sni_map   = {r['bln']: r['total'] for r in sni_rows}
    kalib_map = {r['bln']: r['total'] for r in kalib_rows}

    labels = []
    sni_data = []
    kalib_data = []
    bulan_nama = ['Jan','Feb','Mar','Apr','Mei','Jun','Jul','Agu','Sep','Okt','Nov','Des']
    for b in bulan_list:
        y, m = b.split('-')
        labels.append(f"{bulan_nama[int(m)-1]} {y}")
        sni_data.append(sni_map.get(b, 0))
        kalib_data.append(kalib_map.get(b, 0))

    return {'labels': labels, 'sni': sni_data, 'kalibrasi': kalib_data}


def get_kalib_berlangsung():
    rows = query(KALIB_DB, """
        SELECT cj.id, c.name as perusahaan, cj.equipment_name,
               cj.status, cj.start_date, cj.smp_deadline,
               et.name as jenis_alat,
               COALESCE(t.name, '-') as teknisi
        FROM calibration_job cj
        JOIN company c         ON c.id  = cj.company_id
        JOIN equipment_type et ON et.id = cj.equipment_type_id
        LEFT JOIN technician t ON t.id  = cj.technician_id
        WHERE cj.status IN ('akan_dilakukan','sedang_dilakukan')
        ORDER BY cj.created_at DESC
        LIMIT 10
    """)
    return [dict(r) for r in rows]


def get_kalib_perusahaan():
    rows = query(KALIB_DB, """
        SELECT c.name as nama_perusahaan,
               COUNT(*) as total,
               SUM(CASE WHEN cj.status='selesai' THEN 1 ELSE 0 END) as selesai,
               SUM(CASE WHEN cj.status IN ('akan_dilakukan','sedang_dilakukan') THEN 1 ELSE 0 END) as aktif
        FROM calibration_job cj
        JOIN company c ON c.id = cj.company_id
        GROUP BY c.name
        ORDER BY total DESC
        LIMIT 20
    """)
    return [dict(r) for r in rows]


# ── Gabungan per perusahaan ───────────────────────────────────────────────────

def get_gabungan_perusahaan():
    sni   = {r['nama_perusahaan']: r for r in get_sisiro_perusahaan()}
    kalib = {r['nama_perusahaan']: r for r in get_kalib_perusahaan()}
    semua = sorted(set(list(sni.keys()) + list(kalib.keys())))
    result = []
    for nama in semua:
        s = sni.get(nama, {})
        k = kalib.get(nama, {})
        result.append({
            'nama':          nama,
            'sni_total':     s.get('total', 0),
            'sni_terbit':    s.get('terbit', 0),
            'sni_aktif':     s.get('aktif', 0),
            'kalib_total':   k.get('total', 0),
            'kalib_selesai': k.get('selesai', 0),
            'kalib_aktif':   k.get('aktif', 0),
        })
    result.sort(key=lambda x: -(x['sni_total'] + x['kalib_total']))
    return result[:25]


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    sisiro_stats = get_sisiro_stats()
    kalib_stats  = get_kalib_stats()
    sisiro_spm   = get_sisiro_spm()
    kalib_spm    = get_kalib_spm()
    sisiro_aktif = get_sisiro_berlangsung()
    kalib_aktif  = get_kalib_berlangsung()
    perusahaan   = get_gabungan_perusahaan()
    tren         = get_tren_bulanan()

    sni_kritis   = sum(1 for x in sisiro_spm if x['warna'] == 'merah')
    sni_waspada  = sum(1 for x in sisiro_spm if x['warna'] == 'kuning')
    kal_kritis   = kalib_stats['overdue'] + kalib_stats['lewat']
    kal_waspada  = kalib_stats['warning']

    return render_template('dashboard.html',
        sisiro_stats=sisiro_stats,
        kalib_stats=kalib_stats,
        sisiro_spm=sisiro_spm,
        kalib_spm=kalib_spm,
        sisiro_aktif=sisiro_aktif,
        kalib_aktif=kalib_aktif,
        perusahaan=perusahaan,
        tren=tren,
        sni_kritis=sni_kritis,
        sni_waspada=sni_waspada,
        kal_kritis=kal_kritis,
        kal_waspada=kal_waspada,
        today=date.today().strftime('%d %B %Y'),
    )


@app.route('/api/stats')
def api_stats():
    return jsonify({
        'sisiro':    get_sisiro_stats(),
        'kalibrasi': get_kalib_stats(),
    })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8002, debug=False)
