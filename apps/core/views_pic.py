from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST

from .models_form import FormulirPermohonan


def _is_pic(user):
    return user.is_authenticated and (
        getattr(user, 'role', None) == 'PIC_OPERASIONAL' or user.is_superuser
    )


@require_POST
@staff_member_required
def klaim_permohonan(request, pk):
    if not _is_pic(request.user):
        return JsonResponse({'ok': False, 'pesan': 'Akses ditolak.'}, status=403)

    with transaction.atomic():
        # select_for_update mencegah race condition jika 2 PIC klik bersamaan
        formulir = get_object_or_404(
            FormulirPermohonan.objects.select_for_update(), pk=pk
        )
        if formulir.pic_operasional_id is not None:
            nama = formulir.pic_operasional.get_full_name() or formulir.pic_operasional.username
            return JsonResponse({'ok': False, 'pesan': f'Sudah diklaim oleh {nama}.'})
        formulir.pic_operasional = request.user
        formulir.save(update_fields=['pic_operasional'])

    return JsonResponse({'ok': True, 'pesan': 'Permohonan berhasil diambil.'})


@require_POST
@staff_member_required
def lepas_permohonan(request, pk):
    formulir = get_object_or_404(FormulirPermohonan, pk=pk)

    # Hanya PIC pemilik atau superuser/admin yang boleh lepas
    is_admin = request.user.is_superuser or getattr(request.user, 'role', None) == 'ADMIN'
    is_owner = formulir.pic_operasional_id == request.user.pk

    if not (is_admin or is_owner):
        return JsonResponse({'ok': False, 'pesan': 'Hanya pemilik klaim atau Admin yang bisa melepas.'}, status=403)

    formulir.pic_operasional = None
    formulir.save(update_fields=['pic_operasional'])
    return JsonResponse({'ok': True, 'pesan': 'Klaim dilepas.'})
