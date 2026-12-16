from django.urls import path
from . import views
urlpatterns=[path("",views.home,name="home"),path("contact/",views.contact,name="contact")]
for key in ("about","services","industries","projects","insights"):
    urlpatterns.append(path(key+"/",views.listing,{"key":key},name=key))
for key in ("services","projects","insights"):
    urlpatterns.append(path(key+"/<slug:slug>/",views.detail,{"key":key},name=key+"_detail"))
