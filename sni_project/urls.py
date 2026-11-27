from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve

admin.site.site_header = "Sisiro – Sistem Sertifikasi Produk Lampung"
admin.site.site_title = "Sisiro"
admin.site.index_title = "Panel Administrasi"

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('apps.core.urls')),
    # Serve media files langsung via Django (works regardless of DEBUG)
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
]
