import json
from pathlib import Path
from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.db import transaction
from website import models
class Command(BaseCommand):
    help="Install original website content and starter roles without overwriting existing content."
    @transaction.atomic
    def handle(self,*args,**options):
        data=json.loads((Path(__file__).resolve().parents[2]/"seed.json").read_text(encoding="utf8"))
        for name,rows in data.items():
            model=getattr(models,name)
            for row in rows:
                key=next((k for k in ("slug","key","title","label","name") if k in row),None)
                if name=="SiteSettings" and model.objects.exists(): continue
                model.objects.get_or_create(**{key:row[key]},defaults=row)
        roles={
          "Website Manager":["sitesettings","navigation","page","section","platform","aboutpillar","service","industry","benefit","project","processstep","audience","article","testimonial","formfield"],
          "Content Editor":["section","aboutpillar","service","industry","benefit","processstep","audience","article","testimonial"],
          "Portfolio Manager":["section","project"],
          "Marketing Editor":["section","platform","article"],
          "Sales CRM":["enquiry"],
        }
        for name,modelnames in roles.items():
            group,created=Group.objects.get_or_create(name=name)
            if created:
                group.permissions.set(Permission.objects.filter(content_type__app_label="website",content_type__model__in=modelnames))
        self.stdout.write(self.style.SUCCESS("Sellveda content and starter roles installed."))
