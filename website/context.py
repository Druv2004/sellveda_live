from .models import SiteSettings, Navigation, Section, Service, Page
from .forms import ContactForm


def site_context(request):
    site = SiteSettings.objects.first()

    if request.path.startswith("/crm/"):
        return {"site": site}

    is_contact_page = request.path == "/contact/"

    enquiry_page = Page.objects.filter(
        key="contact",
        published=True
    ).first()

    enquiry_section = Section.objects.filter(
        key="contact_form",
        published=True
    ).first()

    enquiry_form = ContactForm(
        request.POST if is_contact_page and request.method == "POST" else None,
        service_slug=request.GET.get("service", "")
    )

    return {
        "site": site,
        "navigation": Navigation.objects.filter(published=True),
        "footer_services": Service.objects.filter(published=True),
        "cta": Section.objects.filter(
            key="cta",
            published=True
        ).first(),

        "enquiry_page": enquiry_page,
        "enquiry_section": enquiry_section,
        "enquiry_form": enquiry_form,
        "is_contact_page": is_contact_page,
    }