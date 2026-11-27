import django, os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "sni_project.settings")
django.setup()
from apps.core.models import ProfilLembaga
profil = ProfilLembaga.objects.first()
print("Profil ada?", profil)
if profil:
    print("Logo field:", profil.logo)
    print("Logo url:", profil.logo.url if profil.logo else None)