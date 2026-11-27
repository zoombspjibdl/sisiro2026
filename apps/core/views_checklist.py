import json
from django.shortcuts import get_object_or_404, redirect
from django.contrib.admin.views.decorators import staff_member_required
from django.template.response import TemplateResponse
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib import messages

from .models_checklist import ChecklistAuditISO, ItemChecklistISO, KLAUSUL_DATA, ChecklistAuditHACCP, ItemChecklistHACCP, PRINSIP_HACCP, ChecklistAuditISO22000, ItemChecklistISO22000, KLAUSUL_ISO22000
from .models_audit import PenugasanAudit


@staff_member_required
def checklist_view(request, penugasan_pk):
    penugasan = get_object_or_404(PenugasanAudit, pk=penugasan_pk)
    from django.contrib import admin as django_admin

    # Hanya lead auditor atau admin yang bisa mengisi checklist — PPC tidak boleh
    role = getattr(request.user, 'role', None)
    if role == 'PPC':
        return redirect(f'/penugasan/{penugasan_pk}/detail/')
    if role == 'AUDITOR':
        if penugasan.lead_auditor != request.user:
            return TemplateResponse(request, 'admin/core/akses_ditolak.html', {
                **django_admin.site.each_context(request),
                'penugasan': penugasan,
                'lead': penugasan.lead_auditor,
            }, status=403)

    if penugasan.checklist_dipilih:
        # Manajer Operasional sudah menentukan checklist yang berlaku untuk audit ini
        tersedia = list(penugasan.checklist_dipilih)
    else:
        # Belum ditentukan MO — TIDAK menebak otomatis dari Standar Sertifikasi lagi.
        # Tampilkan pesan agar MO menentukan checklist dulu, bukan auto-pilih.
        tersedia = []

    tipe = request.GET.get('tipe')

    if not tersedia:
        mo_role = getattr(request.user, 'role', None)
        is_mo = mo_role in ('MO', 'ADMIN') or request.user.is_superuser
        ctx = django_admin.site.each_context(request)
        return TemplateResponse(request, 'admin/core/checklist_belum_ditentukan.html', {
            **ctx,
            'title': f'Checklist Belum Ditentukan — {penugasan.formulir.nama_perusahaan}',
            'penugasan': penugasan,
            'opts': PenugasanAudit._meta,
            'is_mo': is_mo,
        })

    if len(tersedia) > 1:
        # Formulir punya lebih dari satu standar — biarkan auditor pilih checklist mana dulu
        if tipe not in tersedia:
            ctx = django_admin.site.each_context(request)
            return TemplateResponse(request, 'admin/core/checklist_pilih.html', {
                **ctx,
                'title': f'Pilih Checklist Audit — {penugasan.formulir.nama_perusahaan}',
                'penugasan': penugasan,
                'opts': PenugasanAudit._meta,
                'tersedia': tersedia,
            })
    elif len(tersedia) == 1:
        tipe = tersedia[0]

    if tipe == 'haccp':
        return _checklist_haccp_view(request, penugasan, django_admin)
    elif tipe == 'iso22000':
        return _checklist_iso22000_view(request, penugasan, django_admin)

    # Auto-create checklist ISO + items jika belum ada
    checklist, created = ChecklistAuditISO.objects.get_or_create(
        penugasan=penugasan,
        defaults={
            'unit_kerja': penugasan.formulir.nama_perusahaan,
            'auditee': penugasan.formulir.penanggung_jawab_mutu or penugasan.formulir.nama_pemohon,
        }
    )
    # Auto-fix jika unit_kerja masih kosong atau belum diisi dari formulir
    if not checklist.unit_kerja or checklist.unit_kerja in ('Test', '-'):
        checklist.unit_kerja = penugasan.formulir.nama_perusahaan
        checklist.auditee = penugasan.formulir.penanggung_jawab_mutu or penugasan.formulir.nama_pemohon
        checklist.save(update_fields=['unit_kerja', 'auditee'])
    if created:
        urutan = 0
        for bagian_data in KLAUSUL_DATA:
            for item in bagian_data['items']:
                ItemChecklistISO.objects.create(
                    checklist=checklist,
                    id_klausul=item['id'],
                    bagian=bagian_data['bagian'],
                    klausul=item['klausul'],
                    kriteria=item['kriteria'],
                    panduan=item.get('panduan', ''),
                    urutan=urutan,
                )
                urutan += 1

    # Ambil semua items terkelompok per bagian
    items_qs = checklist.items.all()
    bagian_map = {}
    for item in items_qs:
        if item.bagian not in bagian_map:
            bagian_map[item.bagian] = []
        bagian_map[item.bagian].append(item)

    stats = checklist.hitung_statistik()

    ctx = django_admin.site.each_context(request)
    context = {
        **ctx,
        'title': f'Checklist Audit ISO 9001 — {penugasan.formulir.nama_perusahaan}',
        'checklist': checklist,
        'penugasan': penugasan,
        'bagian_map': bagian_map,
        'bagian_list': list(bagian_map.keys()),
        'stats': stats,
        'opts': ChecklistAuditISO._meta,
    }
    return TemplateResponse(request, 'admin/core/checklist_iso.html', context)


def _checklist_haccp_view(request, penugasan, django_admin):
    checklist, created = ChecklistAuditHACCP.objects.get_or_create(
        penugasan=penugasan,
        defaults={
            'unit_kerja': penugasan.formulir.nama_perusahaan,
            'auditee': penugasan.formulir.penanggung_jawab_mutu or penugasan.formulir.nama_pemohon,
        }
    )
    if not checklist.unit_kerja or checklist.unit_kerja in ('Test', '-'):
        checklist.unit_kerja = penugasan.formulir.nama_perusahaan
        checklist.auditee = penugasan.formulir.penanggung_jawab_mutu or penugasan.formulir.nama_pemohon
        checklist.save(update_fields=['unit_kerja', 'auditee'])
    if created:
        urutan = 0
        for bagian_data in PRINSIP_HACCP:
            for item in bagian_data['items']:
                ItemChecklistHACCP.objects.create(
                    checklist=checklist,
                    id_prinsip=item['id'],
                    bagian=bagian_data['bagian'],
                    prinsip=item['prinsip'],
                    kriteria=item['kriteria'],
                    panduan=item.get('panduan', ''),
                    urutan=urutan,
                )
                urutan += 1

    items_qs = checklist.items.all()
    bagian_map = {}
    for item in items_qs:
        if item.bagian not in bagian_map:
            bagian_map[item.bagian] = []
        bagian_map[item.bagian].append(item)

    stats = checklist.hitung_statistik()
    ctx = django_admin.site.each_context(request)
    context = {
        **ctx,
        'title': f'Checklist Audit HACCP — {penugasan.formulir.nama_perusahaan}',
        'checklist': checklist,
        'penugasan': penugasan,
        'bagian_map': bagian_map,
        'bagian_list': list(bagian_map.keys()),
        'stats': stats,
        'opts': ChecklistAuditHACCP._meta,
        'is_haccp': True,
    }
    return TemplateResponse(request, 'admin/core/checklist_iso.html', context)


@staff_member_required
@require_POST
def checklist_save(request, checklist_pk):
    checklist = get_object_or_404(ChecklistAuditISO, pk=checklist_pk)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'Invalid JSON'}, status=400)

    # Update identity fields
    for field in ('nomor_audit', 'unit_kerja', 'auditee', 'kesimpulan'):
        if field in data:
            setattr(checklist, field, data[field])
    checklist.save()

    # Update items
    items_data = data.get('items', {})
    for item_id, vals in items_data.items():
        try:
            item = checklist.items.get(id=item_id)
            item.jumlah_sample = vals.get('jumlah_sample', '')
            item.metode = vals.get('metode', '')
            item.temuan_objektif = vals.get('temuan_objektif', '')
            item.hasil = vals.get('hasil', '')
            item.save()
        except ItemChecklistISO.DoesNotExist:
            pass

    # Auto-hitung kesimpulan
    stats = checklist.hitung_statistik()
    if stats['major'] > 0:
        checklist.kesimpulan = ChecklistAuditISO.Kesimpulan.LULUS_MAJOR
    elif stats['minor'] > 0 or stats['observasi'] > 0:
        checklist.kesimpulan = ChecklistAuditISO.Kesimpulan.LULUS_MINOR
    elif stats['total'] > 0:
        checklist.kesimpulan = ChecklistAuditISO.Kesimpulan.LULUS
    checklist.save()

    return JsonResponse({'ok': True, 'kesimpulan': checklist.kesimpulan, 'stats': stats})


@staff_member_required
def checklist_print(request, checklist_pk):
    checklist = get_object_or_404(ChecklistAuditISO, pk=checklist_pk)
    items_qs = checklist.items.all()
    bagian_map = {}
    for item in items_qs:
        if item.bagian not in bagian_map:
            bagian_map[item.bagian] = []
        bagian_map[item.bagian].append(item)

    stats = checklist.hitung_statistik()
    temuan_list = items_qs.exclude(hasil__in=['', 'CONFORM', 'NA']).order_by('urutan')

    return TemplateResponse(request, 'admin/core/checklist_iso_print.html', {
        'checklist': checklist,
        'bagian_map': bagian_map,
        'stats': stats,
        'temuan_list': temuan_list,
    })


@staff_member_required
@require_POST
def checklist_haccp_save(request, checklist_pk):
    checklist = get_object_or_404(ChecklistAuditHACCP, pk=checklist_pk)
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'Invalid JSON'}, status=400)

    for field in ('nomor_audit', 'unit_kerja', 'auditee', 'kesimpulan'):
        if field in data:
            setattr(checklist, field, data[field])
    checklist.save()

    items_data = data.get('items', {})
    for item_id, vals in items_data.items():
        try:
            item = checklist.items.get(id=item_id)
            item.jumlah_sample = vals.get('jumlah_sample', '')
            item.metode = vals.get('metode', '')
            item.temuan_objektif = vals.get('temuan_objektif', '')
            item.hasil = vals.get('hasil', '')
            item.save()
        except ItemChecklistHACCP.DoesNotExist:
            pass

    stats = checklist.hitung_statistik()
    if stats['major'] > 0:
        checklist.kesimpulan = ChecklistAuditHACCP.Kesimpulan.LULUS_MAJOR
    elif stats['minor'] > 0 or stats['observasi'] > 0:
        checklist.kesimpulan = ChecklistAuditHACCP.Kesimpulan.LULUS_MINOR
    elif stats['total'] > 0:
        checklist.kesimpulan = ChecklistAuditHACCP.Kesimpulan.LULUS
    checklist.save()

    return JsonResponse({'ok': True, 'kesimpulan': checklist.kesimpulan, 'stats': stats})


@staff_member_required
def checklist_haccp_print(request, checklist_pk):
    checklist = get_object_or_404(ChecklistAuditHACCP, pk=checklist_pk)
    items_qs = checklist.items.all()
    bagian_map = {}
    for item in items_qs:
        if item.bagian not in bagian_map:
            bagian_map[item.bagian] = []
        bagian_map[item.bagian].append(item)

    stats = checklist.hitung_statistik()
    temuan_list = items_qs.exclude(hasil__in=['', 'CONFORM', 'NA']).order_by('urutan')

    return TemplateResponse(request, 'admin/core/checklist_iso_print.html', {
        'checklist': checklist,
        'bagian_map': bagian_map,
        'stats': stats,
        'temuan_list': temuan_list,
        'is_haccp': True,
    })


def _checklist_iso22000_view(request, penugasan, django_admin):
    checklist, created = ChecklistAuditISO22000.objects.get_or_create(
        penugasan=penugasan,
        defaults={
            'unit_kerja': penugasan.formulir.nama_perusahaan,
            'auditee': penugasan.formulir.penanggung_jawab_mutu or penugasan.formulir.nama_pemohon,
        }
    )
    if not checklist.unit_kerja or checklist.unit_kerja in ('Test', '-'):
        checklist.unit_kerja = penugasan.formulir.nama_perusahaan
        checklist.auditee = penugasan.formulir.penanggung_jawab_mutu or penugasan.formulir.nama_pemohon
        checklist.save(update_fields=['unit_kerja', 'auditee'])
    if created:
        urutan = 0
        for bagian_data in KLAUSUL_ISO22000:
            for item in bagian_data['items']:
                ItemChecklistISO22000.objects.create(
                    checklist=checklist,
                    id_klausul=item['id'],
                    bagian=bagian_data['bagian'],
                    klausul=item['klausul'],
                    kriteria=item['kriteria'],
                    panduan=item.get('panduan', ''),
                    urutan=urutan,
                )
                urutan += 1

    items_qs = checklist.items.all()
    bagian_map = {}
    for item in items_qs:
        if item.bagian not in bagian_map:
            bagian_map[item.bagian] = []
        bagian_map[item.bagian].append(item)

    stats = checklist.hitung_statistik()
    ctx = django_admin.site.each_context(request)
    context = {
        **ctx,
        'title': f'Checklist Audit ISO 22000 — {penugasan.formulir.nama_perusahaan}',
        'checklist': checklist,
        'penugasan': penugasan,
        'bagian_map': bagian_map,
        'bagian_list': list(bagian_map.keys()),
        'stats': stats,
        'opts': ChecklistAuditISO22000._meta,
        'is_iso22000': True,
    }
    return TemplateResponse(request, 'admin/core/checklist_iso.html', context)


@staff_member_required
@require_POST
def checklist_iso22000_save(request, checklist_pk):
    checklist = get_object_or_404(ChecklistAuditISO22000, pk=checklist_pk)
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'Invalid JSON'}, status=400)

    for field in ('nomor_audit', 'unit_kerja', 'auditee', 'kesimpulan'):
        if field in data:
            setattr(checklist, field, data[field])
    checklist.save()

    items_data = data.get('items', {})
    for item_id, vals in items_data.items():
        try:
            item = checklist.items.get(id=item_id)
            item.jumlah_sample = vals.get('jumlah_sample', '')
            item.metode = vals.get('metode', '')
            item.temuan_objektif = vals.get('temuan_objektif', '')
            item.hasil = vals.get('hasil', '')
            item.save()
        except ItemChecklistISO22000.DoesNotExist:
            pass

    stats = checklist.hitung_statistik()
    if stats['major'] > 0:
        checklist.kesimpulan = ChecklistAuditISO22000.Kesimpulan.LULUS_MAJOR
    elif stats['minor'] > 0 or stats['observasi'] > 0:
        checklist.kesimpulan = ChecklistAuditISO22000.Kesimpulan.LULUS_MINOR
    elif stats['total'] > 0:
        checklist.kesimpulan = ChecklistAuditISO22000.Kesimpulan.LULUS
    checklist.save()

    return JsonResponse({'ok': True, 'kesimpulan': checklist.kesimpulan, 'stats': stats})


@staff_member_required
def checklist_iso22000_print(request, checklist_pk):
    checklist = get_object_or_404(ChecklistAuditISO22000, pk=checklist_pk)
    items_qs = checklist.items.all()
    bagian_map = {}
    for item in items_qs:
        if item.bagian not in bagian_map:
            bagian_map[item.bagian] = []
        bagian_map[item.bagian].append(item)

    stats = checklist.hitung_statistik()
    temuan_list = items_qs.exclude(hasil__in=['', 'CONFORM', 'NA']).order_by('urutan')

    return TemplateResponse(request, 'admin/core/checklist_iso_print.html', {
        'checklist': checklist,
        'bagian_map': bagian_map,
        'stats': stats,
        'temuan_list': temuan_list,
        'is_iso22000': True,
    })
