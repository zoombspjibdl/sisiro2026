from django import template

register = template.Library()

@register.filter
def split(value, delimiter=','):
    """Split string by delimiter, return list of stripped items."""
    if not value:
        return []
    return [item.strip() for item in str(value).split(delimiter) if item.strip()]

@register.filter
def strip(value):
    return str(value).strip() if value else ''

@register.filter
def format_auditor_list(value):
    """Format nama auditor dengan jabatan: nama pertama Lead Auditor, lainnya Anggota."""
    if not value:
        return '—'
    import re
    names = [n.strip() for n in re.split(r'[\r\n,]+', str(value)) if n.strip()]
    if not names:
        return '—'
    parts = []
    for i, name in enumerate(names):
        jabatan = 'Lead Auditor' if i == 0 else 'Anggota'
        parts.append(f'{name} <span style="color:#64748b;font-size:9px;">({jabatan})</span>')
    return ' <span style="color:#cbd5e1;margin:0 6px;">|</span> '.join(parts)

@register.simple_tag(takes_context=True)
def is_auditor_role(context):
    request = context.get('request')
    if request and hasattr(request, 'user'):
        return getattr(request.user, 'role', None) == 'AUDITOR'
    # fallback: coba dari context 'user' langsung
    user = context.get('user')
    if user:
        return getattr(user, 'role', None) == 'AUDITOR'
    return False

@register.filter
def has_role(user, role):
    return getattr(user, 'role', None) == role

@register.filter
def terbilang(value):
    """Konversi angka ke terbilang Indonesia, misal 2 -> '2 (dua)'"""
    SATUAN = ['', 'satu', 'dua', 'tiga', 'empat', 'lima', 'enam', 'tujuh', 'delapan', 'sembilan',
              'sepuluh', 'sebelas', 'dua belas', 'tiga belas', 'empat belas', 'lima belas',
              'enam belas', 'tujuh belas', 'delapan belas', 'sembilan belas']
    PULUHAN = ['', '', 'dua puluh', 'tiga puluh', 'empat puluh', 'lima puluh',
               'enam puluh', 'tujuh puluh', 'delapan puluh', 'sembilan puluh']
    try:
        n = int(value)
    except (ValueError, TypeError):
        return value
    if n < 0 or n > 99:
        return value
    if n < 20:
        kata = SATUAN[n]
    else:
        kata = PULUHAN[n // 10]
        if n % 10:
            kata += ' ' + SATUAN[n % 10]
    return f'{n} ({kata})' if kata else str(n)


# ============================================================
# Kriteria checklist audit (ISO/HACCP): pisahkan CATATAN dari
# kalimat inti "Apakah...", dan rapikan poin berhuruf/angka
# menjadi daftar bertingkat agar tidak jadi satu blok teks padat.
# ============================================================
import re as _re
from django.utils.safestring import mark_safe as _mark_safe
from django.utils.html import escape as _escape

_CATATAN_RE = _re.compile(r'^CATATAN\b')
_LIST_ITEM_RE = _re.compile(r'^(\u25cf|\u2022|[a-zA-Z]\)|[a-zA-Z]\.|\d+\)|\d+\.)\s*')


def _kriteria_split(value):
    lines = (value or '').split('\n')
    main_lines, catatan_lines = [], []
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        if _CATATAN_RE.match(line.strip()):
            catatan_lines.append(line)
            i += 1
            while i < n and not _CATATAN_RE.match(lines[i].strip()) and not lines[i].strip().startswith('Apakah'):
                catatan_lines.append(lines[i])
                i += 1
        else:
            main_lines.append(line)
            i += 1
    return main_lines, catatan_lines


def _kriteria_render(lines):
    parts = []
    buf = []

    def flush():
        if buf:
            items = ''.join(f'<li>{_escape(l)}</li>' for l in buf)
            parts.append(f'<ul class="kriteria-list">{items}</ul>')
            buf.clear()

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if _LIST_ITEM_RE.match(stripped):
            buf.append(stripped)
        else:
            flush()
            parts.append(f'<div class="kriteria-line">{_escape(stripped)}</div>')
    flush()
    return ''.join(parts)


@register.filter
def kriteria_main(value):
    main_lines, _catatan = _kriteria_split(value)
    return _mark_safe(_kriteria_render(main_lines))


@register.filter
def kriteria_catatan(value):
    _main, catatan_lines = _kriteria_split(value)
    return _mark_safe(_kriteria_render(catatan_lines))


@register.filter
def has_catatan(value):
    _main, catatan_lines = _kriteria_split(value)
    return bool(catatan_lines)
