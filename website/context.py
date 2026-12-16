from .models import SiteSettings, Navigation, Section, Service
def site_context(request):
    if request.path.startswith("/crm/"): return {"site":SiteSettings.objects.first()}
    return {"site":SiteSettings.objects.first(),"navigation":Navigation.objects.filter(published=True),"footer_services":Service.objects.filter(published=True),"cta":Section.objects.filter(key="cta",published=True).first()}
