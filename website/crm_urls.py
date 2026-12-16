from django.urls import path
from django.contrib.auth.views import LoginView, LogoutView
from . import crm
app_name="crm"
urlpatterns=[
path("",crm.dashboard,name="dashboard"),
path("login/",LoginView.as_view(template_name="crm/login.html",redirect_authenticated_user=True),name="login"),
path("logout/",LogoutView.as_view(next_page="/crm/login/"),name="logout"),
path("export/",crm.export,name="export"),
path("<slug:key>/",crm.records,name="records"),
path("<slug:key>/new/",crm.editor,name="create"),
path("<slug:key>/<int:pk>/",crm.editor,name="edit"),
path("<slug:key>/<int:pk>/delete/",crm.remove,name="delete"),
]
