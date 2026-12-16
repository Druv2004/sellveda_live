from django import forms
from .models import FormField, Service, Enquiry
class ContactForm(forms.Form):
    def __init__(self,*args,service_slug="",**kwargs):
        super().__init__(*args,**kwargs)
        for f in FormField.objects.filter(published=True):
            kw={"label":f.label,"required":f.required}
            attrs={"placeholder":f.placeholder,"class":"sv-field"}
            if f.field_type=="service":
                services=list(Service.objects.filter(published=True))
                choices=[("", "Choose a service")]+[(s.title,s.title) for s in services]+[("Multiple services / not sure","Multiple services / not sure")]
                field=forms.ChoiceField(choices=choices,widget=forms.Select(attrs=attrs),initial=next((s.title for s in services if s.slug==service_slug),""),**kw)
            elif f.field_type=="select":
                field=forms.ChoiceField(choices=[("","Choose an option")]+[(c,c) for c in f.choices.splitlines() if c],widget=forms.Select(attrs=attrs),**kw)
            elif f.field_type=="email": field=forms.EmailField(max_length=250,widget=forms.EmailInput(attrs=attrs),**kw)
            elif f.field_type=="url": field=forms.URLField(max_length=1000,widget=forms.URLInput(attrs=attrs),**kw)
            else:
                widget=forms.Textarea(attrs={**attrs,"rows":5}) if f.field_type=="textarea" else forms.TextInput(attrs={**attrs,**({"type":"tel"} if f.field_type=="tel" else {})})
                field=forms.CharField(max_length=5000 if f.field_type=="textarea" else 250,widget=widget,**kw)
            self.fields[f.key]=field
        self.fields["company_fax"]=forms.CharField(required=False,widget=forms.HiddenInput)
    def clean_company_fax(self):
        if self.cleaned_data["company_fax"]: raise forms.ValidationError("Invalid submission.")
        return ""
    def save(self):
        keys={"name","email","phone","company","website","service","message"}
        data={k:v for k,v in self.cleaned_data.items() if k in keys}
        return Enquiry.objects.create(**data,extra={k:v for k,v in self.cleaned_data.items() if k not in keys and k!="company_fax"})
