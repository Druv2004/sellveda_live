from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Q
from . import models as m
from .forms import ContactForm
MODULES={"platforms":m.Platform,"about":m.AboutPillar,"services":m.Service,"industries":m.Industry,"why":m.Benefit,"projects":m.Project,"process":m.ProcessStep,"audiences":m.Audience,"insights":m.Article,"testimonials":m.Testimonial}
def page(key): return get_object_or_404(m.Page,key=key,published=True)
def section(key): return m.Section.objects.filter(key=key,published=True).first()
def render_public(request, template, context):
    current_page = context.get("page")

    is_contact = (
        current_page is not None
        and current_page.key == "contact"
    )

    enquiry_page = (
        current_page if is_contact
        else m.Page.objects.filter(
            key="contact",
            published=True
        ).first()
    )

    enquiry_section = (
        section("contact_form") if enquiry_page else None
    )

    form = None

    if enquiry_section:
        form = ContactForm(
            request.POST if request.method == "POST" else None,
            service_slug=request.GET.get("service", "")
        )

        if request.method == "POST" and form.is_valid():
            form.save()

            messages.success(
                request,
                "Thank you. Your enquiry has been saved."
            )

            if is_contact:
                return redirect("contact")

            return redirect(
                request.get_full_path() + "#enquiry"
            )

    context.update({
        "enquiry_page": enquiry_page,
        "enquiry_section": enquiry_section,
        "enquiry_form": form,
        "is_contact_page": is_contact,
    })

    return render(request, template, context)
def home(request):
    sections=[]
    for s in m.Section.objects.filter(published=True,key__in=MODULES):
        items=MODULES[s.key].objects.filter(published=True,featured=True)
        if s.key=="testimonials" and not items.exists(): continue
        sections.append({"section":s,"items":items})
    return render_public(request,"home.html",{"page":page("home"),"sections":sections,"growth":section("growth"),"growth_services":m.Service.objects.filter(published=True,featured=True)})
def listing(request,key):
    p=page(key)
    items=MODULES[key].objects.filter(published=True)
    category=request.GET.get("category","")
    search=request.GET.get("q","").strip()[:150]
    categories=[]
    if key in ("insights","industries"):
        field="category" if key=="insights" else "group"
        categories=items.order_by(field).values_list(field,flat=True).distinct()
        if category: items=items.filter(**{field:category})
        if search: items=items.filter(Q(title__icontains=search)|Q(description__icontains=search))
    return render_public(request,"listing.html",{"page":p,"key":key,"items":items,"section":section(key),"categories":categories,"selected":category,"search":search,"process":m.ProcessStep.objects.filter(published=True) if section("process") else m.ProcessStep.objects.none(),"about_section":section("about")})
def detail(request,key,slug):
    obj=get_object_or_404(MODULES[key],slug=slug,published=True)
    page(key)
    expertise=[]
    if key=="services":
        logos={p.title:p.image_url for p in m.Platform.objects.filter(published=True)}
        if obj.slug=="marketplace-management":
            expertise=[(p.title,p.image_url) for p in m.Platform.objects.filter(published=True,marketplace=True)]
        else: expertise=[(name,logos.get("Meta" if name=="Meta Ads" else name,"")) for name in obj.expertise_list]
    return render_public(request,"detail.html",{"item":obj,"key":key,"page_title":getattr(obj,"seo_title","") or obj.title,"expertise":expertise,"process":m.ProcessStep.objects.filter(published=True)})
def contact(request):
    return render_public(
        request,
        "contact.html",
        {"page": page("contact")}
    )
