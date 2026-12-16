from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator, FileExtensionValidator, RegexValidator
from django.templatetags.static import static
from django.utils import timezone

def safe_link(value):
    if not value: return
    if value.startswith("/") and not value.startswith("//") and "\\" not in value and not any(ord(c)<32 for c in value): return
    URLValidator(schemes=["http","https"])(value)

def check_image(value):
    if value.size>8*1024*1024: raise ValidationError("Maximum image size is 8 MB.")

def linkfield(**kw):
    return models.CharField(max_length=1000,blank=True,validators=[safe_link],**kw)

def imagefield():
    return models.ImageField(upload_to="website/%Y/%m/",blank=True,validators=[FileExtensionValidator(["jpg","jpeg","png","webp","gif"]),check_image])

def asset(value):
    return static(value[1:]) if value.startswith("/") and not value.startswith("//") else value

class SiteSettings(models.Model):
    name=models.CharField(max_length=100,default="SELLVEDA")
    logo=imagefield()
    logo_source=linkfield(default="/sellveda-logo.png")
    email=models.EmailField()
    phone=models.CharField(max_length=60,blank=True)
    whatsapp=models.CharField(max_length=20,blank=True,validators=[RegexValidator(r"^[0-9]{8,15}$","Enter 8–15 digits with country code.")],help_text="Digits with country code, e.g. 919876543210")
    address=models.TextField(blank=True)
    linkedin=linkfield()
    instagram=linkfield()
    facebook=linkfield()
    header_button_text=models.CharField(max_length=100,default="Start a project")
    header_button_link=linkfield(default="/contact/")
    footer_heading=models.CharField(max_length=200,default="Build. Market. Scale.")
    footer_text=models.TextField(default="Strategy. Creativity. Technology. Growth.")
    copyright=models.CharField(max_length=200,default="© 2026 Sellveda. All rights reserved.")
    seo_title=models.CharField(max_length=200,default="Sellveda — Marketplace, Software, Marketing & Design Agency")
    seo_description=models.TextField(blank=True)
    favicon=imagefield()
    @property
    def logo_url(self): return self.logo.url if self.logo else asset(self.logo_source)
    def __str__(self): return self.name
    class Meta: verbose_name_plural="Site branding & contact details"

class Ordered(models.Model):
    sort_order=models.PositiveIntegerField(default=0)
    published=models.BooleanField(default=True)
    class Meta:
        abstract=True
        ordering=["sort_order","pk"]

class Navigation(Ordered):
    label=models.CharField(max_length=100)
    link=linkfield()
    show_header=models.BooleanField(default=True)
    show_footer=models.BooleanField(default=True)
    def __str__(self): return self.label

class Page(Ordered):
    key=models.SlugField(unique=True,help_text="Existing route key: home, about, services, industries, projects, insights, contact.")
    eyebrow=models.CharField(max_length=150,blank=True)
    title=models.CharField(max_length=250)
    accent=models.CharField(max_length=200,blank=True)
    description=models.TextField(blank=True)
    image=imagefield()
    image_source=linkfield()
    dark=models.BooleanField(default=False)
    button_text=models.CharField(max_length=100,blank=True)
    button_link=linkfield()
    secondary_text=models.CharField(max_length=100,blank=True)
    secondary_link=linkfield()
    seo_title=models.CharField(max_length=200,blank=True)
    seo_description=models.TextField(blank=True)
    tags=models.TextField(blank=True,help_text="One tag per line.")
    @property
    def image_url(self): return self.image.url if self.image else asset(self.image_source)
    @property
    def tag_list(self): return self.tags.splitlines()
    def __str__(self): return self.key

SECTION_CHOICES=[("platforms","Platforms we work with"),("about","01 / About Sellveda"),("services","02 / Our services"),("industries","03 / Industry expertise"),("why","04 / Why Sellveda"),("projects","05 / Our work"),("process","06 / Our process"),("audiences","07 / Who we help"),("insights","08 / Insights"),("testimonials","Testimonials"),("cta","Final call to action"),("growth","Desktop growth panel"),("contact_form","Contact form")]
class Section(Ordered):
    key=models.CharField(max_length=40,choices=SECTION_CHOICES,unique=True)
    eyebrow=models.CharField(max_length=150,blank=True)
    title=models.CharField(max_length=250,blank=True)
    description=models.TextField(blank=True)
    button_text=models.CharField(max_length=100,blank=True)
    button_link=linkfield()
    banner=imagefield()
    banner_source=linkfield()
    banner_link=linkfield()
    note=models.TextField(blank=True,help_text="Optional supporting note.")
    @property
    def banner_url(self): return self.banner.url if self.banner else asset(self.banner_source)
    def __str__(self): return self.get_key_display()

class Content(Ordered):
    title=models.CharField(max_length=250)
    description=models.TextField(blank=True)
    image=imagefield()
    image_source=linkfield(help_text="Optional external image URL or bundled asset path.")
    link=linkfield(help_text="Optional external or internal website link.")
    featured=models.BooleanField(default=True,help_text="Show on homepage.")
    @property
    def image_url(self): return self.image.url if self.image else asset(self.image_source)
    def __str__(self): return self.title
    class Meta: abstract=True; ordering=["sort_order","pk"]

class Platform(Content):
    marketplace=models.BooleanField(default=True)
    class Meta: ordering=["sort_order","pk"]; verbose_name_plural="Platforms & logos"
class AboutPillar(Content): pass
class Benefit(Content): pass
class ProcessStep(Content): pass
class Audience(Content): pass
class Testimonial(Content):
    author=models.CharField(max_length=150,blank=True)
    company=models.CharField(max_length=150,blank=True)
class Service(Content):
    slug=models.SlugField(unique=True)
    summary=models.TextField(blank=True)
    promise=models.CharField(max_length=250,blank=True)
    tags=models.TextField(blank=True)
    bullets=models.TextField(blank=True)
    expertise_title=models.CharField(max_length=250,blank=True)
    expertise_copy=models.TextField(blank=True)
    expertise=models.TextField(blank=True,help_text="One expertise item per line.")
    challenges=models.TextField(blank=True)
    faq=models.TextField(blank=True,help_text="One question | answer per line.")
    growth_label=models.CharField(max_length=50,blank=True)
    growth_title=models.CharField(max_length=250,blank=True)
    growth_description=models.TextField(blank=True)
    growth_actions=models.TextField(blank=True)
    icon=models.CharField(max_length=20,blank=True)
    @property
    def tag_list(self): return self.tags.splitlines()
    @property
    def bullet_list(self): return self.bullets.splitlines()
    @property
    def expertise_list(self): return self.expertise.splitlines()
    @property
    def challenge_list(self): return self.challenges.splitlines()
    @property
    def faq_list(self): return [x.split("|",1) for x in self.faq.splitlines() if "|" in x]
    @property
    def growth_list(self): return self.growth_actions.splitlines()

class Industry(Content):
    slug=models.SlugField(unique=True)
    group=models.CharField(max_length=120,blank=True)
    focus=models.TextField(blank=True)

class Project(Content):
    slug=models.SlugField(unique=True)
    client=models.CharField(max_length=200,blank=True)
    category=models.CharField(max_length=120,blank=True)
    year=models.PositiveIntegerField(default=2026)
    banner=imagefield()
    banner_source=linkfield()
    challenge=models.TextField(blank=True)
    solution=models.TextField(blank=True)
    results=models.TextField(blank=True)
    seo_title=models.CharField(max_length=200,blank=True)
    seo_description=models.TextField(blank=True)
    @property
    def banner_url(self): return self.banner.url if self.banner else (asset(self.banner_source) or self.image_url)

class Article(Content):
    slug=models.SlugField(unique=True)
    category=models.CharField(max_length=120)
    body=models.TextField(help_text="Plain text; use blank lines between paragraphs.")
    author=models.CharField(max_length=120,blank=True)
    published_at=models.DateField(default=timezone.localdate)
    seo_title=models.CharField(max_length=200,blank=True)
    seo_description=models.TextField(blank=True)

class FormField(Ordered):
    key=models.SlugField(unique=True,help_text="Keep standard keys unchanged: name, email, phone, company, website, service, message. Add extra unique keys if needed.")
    label=models.CharField(max_length=120)
    placeholder=models.CharField(max_length=250,blank=True)
    field_type=models.CharField(max_length=20,choices=[("text","Text"),("email","Email"),("tel","Phone"),("url","URL"),("textarea","Long text"),("service","Service selector"),("select","Custom dropdown")],default="text")
    required=models.BooleanField(default=False)
    choices=models.TextField(blank=True,help_text="One option per line (custom dropdown).")
    def clean(self):
        super().clean()
        if self.key=="company_fax": raise ValidationError({"key":"This key is reserved."})
    def __str__(self): return self.label

class Enquiry(models.Model):
    STATUS=[("new","New"),("contacted","Contacted"),("qualified","Qualified"),("proposal","Proposal sent"),("won","Won"),("lost","Lost")]
    name=models.CharField(max_length=250,blank=True)
    email=models.EmailField(blank=True)
    phone=models.CharField(max_length=250,blank=True)
    company=models.CharField(max_length=250,blank=True)
    website=models.URLField(max_length=1000,blank=True)
    service=models.CharField(max_length=250,blank=True)
    message=models.TextField(blank=True)
    extra=models.JSONField(default=dict,blank=True)
    status=models.CharField(max_length=20,choices=STATUS,default="new")
    assigned_to=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,blank=True,related_name="sellveda_leads",limit_choices_to={"is_staff":True,"is_active":True})
    notes=models.TextField(blank=True)
    follow_up=models.DateTimeField(null=True,blank=True)
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now=True)
    def __str__(self): return self.company or self.name or f"Enquiry {self.pk}"
    class Meta: ordering=["-created_at"]; verbose_name_plural="CRM enquiries"
