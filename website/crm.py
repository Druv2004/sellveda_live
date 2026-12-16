import csv
from functools import wraps
from django import forms
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import PermissionDenied
from django.db.models import Q, Count
from django.forms import modelform_factory
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.core.paginator import Paginator
from . import models as m

User=get_user_model()
MODULES={
"enquiries":(m.Enquiry,"Enquiries","Sales"),
"pages":(m.Page,"Website pages","Website"),
"sections":(m.Section,"Homepage sections","Website"),
"platforms":(m.Platform,"Platforms & logos","Website"),
"about":(m.AboutPillar,"About Sellveda","Website"),
"services":(m.Service,"Services","Website"),
"industries":(m.Industry,"Industries","Website"),
"benefits":(m.Benefit,"Why Sellveda","Website"),
"projects":(m.Project,"Our work","Website"),
"process":(m.ProcessStep,"Our process","Website"),
"audiences":(m.Audience,"Who we help","Website"),
"articles":(m.Article,"Insights","Website"),
"testimonials":(m.Testimonial,"Testimonials","Website"),
"navigation":(m.Navigation,"Navigation","Settings"),
"settings":(m.SiteSettings,"Brand & contact details","Settings"),
"fields":(m.FormField,"Enquiry form fields","Settings"),
"users":(User,"Team members","Access"),
"roles":(Group,"Roles & permissions","Access"),
}
SECTION_MODELS={"platforms":m.Platform,"about":m.AboutPillar,"services":m.Service,"industries":m.Industry,"why":m.Benefit,"projects":m.Project,"process":m.ProcessStep,"audiences":m.Audience,"insights":m.Article,"testimonials":m.Testimonial,"cta":m.Page,"growth":m.Service,"contact_form":m.FormField}
def can(user,model,action):
    if model in (User,Group): return user.is_superuser
    if model in (m.Page,m.Section) and action in ("add","delete"): return False
    if model is m.SiteSettings and action=="delete": return False
    if model is m.SiteSettings and action=="add" and model.objects.exists(): return False
    opts=model._meta
    return user.has_perm(f"{opts.app_label}.{action}_{opts.model_name}") or (action=="view" and user.has_perm(f"{opts.app_label}.change_{opts.model_name}"))
def staff(fn):
    @wraps(fn)
    def wrapped(request,*args,**kwargs):
        if not request.user.is_authenticated: return redirect("crm:login")
        if not request.user.is_active or not request.user.is_staff: raise PermissionDenied
        return fn(request,*args,**kwargs)
    return wrapped
def context(request,**extra):
    nav=[{"key":k,"title":title,"group":group} for k,(model,title,group) in MODULES.items() if can(request.user,model,"view") or can(request.user,model,"add")]
    return {"crm_nav":nav,**extra}
def module(key):
    if key not in MODULES: from django.http import Http404; raise Http404
    return MODULES[key]
def scoped(request,model,action="view"):
    qs=model.objects.all()
    if model is m.Section:
        qs=qs.filter(key__in=[k for k,v in SECTION_MODELS.items() if can(request.user,v,action)])
    return qs
@staff
def dashboard(request):
    metrics=[]; recent=[]; pipeline=[]
    if can(request.user,m.Enquiry,"view"):
        qs=m.Enquiry.objects.all()
        counts=dict(qs.values_list("status").annotate(total=Count("id")))
        metrics=[("Total enquiries",qs.count()),("New enquiries",counts.get("new",0)),("Active pipeline",sum(counts.get(k,0) for k in ("contacted","qualified","proposal"))),("Won clients",counts.get("won",0))]
        pipeline=[{"label":label,"count":counts.get(k,0),"key":k} for k,label in m.Enquiry.STATUS]
        recent=qs[:6]
    content=[{"key":k,"title":t,"count":scoped(request,model).count()} for k,(model,t,g) in MODULES.items() if g=="Website" and can(request.user,model,"view")]
    return render(request,"crm/dashboard.html",context(request,title="Overview",metrics=metrics,pipeline=pipeline,recent=recent,content_modules=content,pipeline_max=max(1,metrics[0][1]) if metrics else 1))
@staff
def records(request,key):
    model,title,group=module(key)
    if not (can(request.user,model,"view") or can(request.user,model,"add")): raise PermissionDenied
    qs=scoped(request,model) if can(request.user,model,"view") else model.objects.none()
    query=request.GET.get("q","").strip()[:150]
    status=request.GET.get("status","")
    fields={f.name for f in model._meta.fields}
    if query:
        cond=Q()
        for f in ("title","name","username","label","company","email","description","key"):
            if f in fields: cond|=Q(**{f+"__icontains":query})
        qs=qs.filter(cond)
    if model is m.Enquiry and status in dict(m.Enquiry.STATUS): qs=qs.filter(status=status)
    if "published" in fields and status in ("published","draft"): qs=qs.filter(published=status=="published")
    page=Paginator(qs,20).get_page(request.GET.get("page"))
    rows=[]
    for obj in page:
        rows.append({"obj":obj,"title":str(obj),"image":getattr(obj,"image_url",""),"secondary":getattr(obj,"email","") or getattr(obj,"category","") or getattr(obj,"key","") or getattr(obj,"description","")[:100],"status":obj.get_status_display() if model is m.Enquiry else ("Published" if obj.published else "Draft") if "published" in fields else ("Active" if obj.is_active else "Inactive") if model is User else "—","order":obj.follow_up if model is m.Enquiry else getattr(obj,"sort_order","—")})
    return render(request,"crm/records.html",context(request,title=title,key=key,rows=rows,page_obj=page,query=query,status=status,can_add=can(request.user,model,"add"),lead=model is m.Enquiry,can_export=model is m.Enquiry and can(request.user,model,"view"),publication="published" in fields,statuses=m.Enquiry.STATUS if model is m.Enquiry else [("published","Published"),("draft","Draft")]))
class RoleForm(forms.ModelForm):
    permissions=forms.ModelMultipleChoiceField(queryset=Permission.objects.none(),required=False,widget=forms.CheckboxSelectMultiple)
    class Meta:
        model=Group
        fields=["name","permissions"]
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields["permissions"].queryset=Permission.objects.filter(content_type__app_label="website").select_related("content_type").order_by("content_type__model","codename")
class TeamCreate(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model=User
        fields=("username","first_name","last_name","email","is_active","is_staff","groups")
        widgets={"groups":forms.CheckboxSelectMultiple}
class TeamEdit(forms.ModelForm):
    new_password=forms.CharField(required=False,widget=forms.PasswordInput,help_text="Leave blank to retain the current password.")
    class Meta:
        model=User
        fields=("username","first_name","last_name","email","is_active","is_staff","groups")
        widgets={"groups":forms.CheckboxSelectMultiple}
    def clean_new_password(self):
        from django.contrib.auth.password_validation import validate_password
        value=self.cleaned_data["new_password"]
        if value: validate_password(value,self.instance)
        return value
    def save(self,commit=True):
        obj=super().save(commit=False)
        if self.cleaned_data["new_password"]: obj.set_password(self.cleaned_data["new_password"])
        if commit: obj.save(); self.save_m2m()
        return obj
@staff
def editor(request,key,pk=None):
    model,title,group=module(key)
    if pk is not None and not can(request.user,model,"view"): raise PermissionDenied
    obj=get_object_or_404(scoped(request,model),pk=pk) if pk is not None else None
    action="change" if obj else "add"
    editable=can(request.user,model,action)
    if obj and model is m.Section and obj.key not in [k for k,v in SECTION_MODELS.items() if can(request.user,v,"change")]: editable=False
    if not editable and (not obj or not can(request.user,model,"view") or request.method=="POST"): raise PermissionDenied
    if model is User:
        if obj and obj.is_superuser: raise PermissionDenied
        formclass=TeamEdit if obj else TeamCreate
    elif model is Group: formclass=RoleForm
    else:
        exclude=["extra"] if model is m.Enquiry else []
        if obj and model in (m.Page,m.Section): exclude.append("key")
        if obj and model is m.FormField and obj.key in ("name","email","phone","company","website","service","message"): exclude+=["key","field_type"]
        formclass=modelform_factory(model,exclude=exclude)
    form=formclass(request.POST if request.method=="POST" else None,request.FILES if request.method=="POST" else None,instance=obj)
    if not editable:
        for field in form.fields.values(): field.disabled=True
    if request.method=="POST" and form.is_valid():
        form.save()
        messages.success(request,"Changes saved successfully.")
        return redirect("crm:records",key=key)
    return render(request,"crm/editor.html",context(request,title=title,key=key,obj=obj,form=form,editable=editable,can_delete=bool(obj and can(request.user,model,"delete")),role_editor=model is Group))
@staff
def remove(request,key,pk):
    model,title,group=module(key)
    if not can(request.user,model,"delete"): raise PermissionDenied
    obj=get_object_or_404(scoped(request,model,"delete"),pk=pk)
    if model is User and (obj.is_superuser or obj==request.user): raise PermissionDenied
    if request.method=="POST":
        from django.db.models import ProtectedError
        try: obj.delete()
        except ProtectedError: messages.error(request,"This record is referenced by other records.")
        else: messages.success(request,"Record deleted.")
        return redirect("crm:records",key=key)
    return render(request,"crm/delete.html",context(request,title="Delete record",key=key,obj=obj))
@staff
def export(request):
    if not can(request.user,m.Enquiry,"view"): raise PermissionDenied
    response=HttpResponse(content_type="text/csv")
    response["Content-Disposition"]='attachment; filename="sellveda-enquiries.csv"'
    w=csv.writer(response)
    fields=["created_at","name","email","phone","company","website","service","message","status","assigned_to","follow_up","notes","extra"]
    w.writerow(fields)
    def safe(v):
        s=str(v or "")
        return "'"+s if s.lstrip().startswith(("=","+","-","@")) or s.startswith(("\t","\r","\n")) else s
    for obj in m.Enquiry.objects.all(): w.writerow([safe(getattr(obj,f)) for f in fields])
    return response
