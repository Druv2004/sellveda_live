from django.test import TestCase
from django.core.management import call_command
from django.contrib.auth.models import User, Group
from django.urls import reverse
from .models import Enquiry, Industry, Project, Section, Article
class WebsiteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_sellveda",verbosity=0)
    def test_public_pages(self):
        for url in ("/","/about/","/services/","/industries/","/projects/","/insights/","/contact/","/services/marketplace-management/","/projects/roliin-premium-ppf/","/insights/marketplace-growth/"):
            with self.subTest(url=url): self.assertEqual(self.client.get(url).status_code,200)
    def test_home_industries(self):
        self.assertEqual(Industry.objects.count(),14)
        r=self.client.get("/")
        self.assertContains(r,"Electronics &amp; Technology")
        self.assertNotContains(r,"Footwear")
    def test_enquiry(self):
        response=self.client.post("/contact/",{"name":"Test Lead","email":"test@example.com","phone":"9999999999","company":"Test Brand","website":"","service":"Marketplace Management","message":"Please help with our project."})
        self.assertRedirects(response,"/contact/")
        self.assertEqual(Enquiry.objects.get().status,"new")
    def test_disabled_section(self):
        Section.objects.filter(key="industries").update(published=False)
        self.assertNotContains(self.client.get("/"),"03 / Industry expertise")
    def test_project_publishing(self):
        Project.objects.filter(slug="roliin-premium-ppf").update(published=False)
        self.assertEqual(self.client.get("/projects/roliin-premium-ppf/").status_code,404)
    def test_role_separation(self):
        user=User.objects.create_user("portfolio",password="test-only-password",is_staff=True)
        user.groups.add(Group.objects.get(name="Portfolio Manager"))
        self.client.force_login(user)
        self.assertEqual(self.client.get("/crm/").status_code,200)
        self.assertEqual(self.client.get(reverse("crm:records",args=["projects"])).status_code,200)
        self.assertEqual(self.client.get(reverse("crm:records",args=["enquiries"])).status_code,403)
        self.assertEqual(self.client.get(reverse("crm:records",args=["users"])).status_code,403)
        s=Section.objects.get(key="insights")
        self.assertIn(self.client.get(reverse("crm:edit",args=["sections",s.pk])).status_code,(302,403,404))
    def test_sales_role(self):
        user=User.objects.create_user("sales",password="test-only-password",is_staff=True)
        user.groups.add(Group.objects.get(name="Sales CRM"))
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("crm:records",args=["enquiries"])).status_code,200)
        self.assertEqual(self.client.get(reverse("crm:records",args=["projects"])).status_code,403)

    def test_custom_workspace(self):
        user=User.objects.create_superuser("root",password="test-only-password")
        self.client.force_login(user)
        response=self.client.get("/crm/")
        self.assertContains(response,"BUSINESS WORKSPACE")
        self.assertNotContains(response,"Django administration")
        for key in ("pages","sections","platforms","about","services","industries","benefits","projects","process","audiences","articles","testimonials","navigation","settings","fields","users","roles","enquiries"):
            self.assertEqual(self.client.get(reverse("crm:records",args=[key])).status_code,200)
        project=Project.objects.first()
        self.assertEqual(self.client.get(reverse("crm:edit",args=["projects",project.pk])).status_code,200)
    def test_forbidden_write(self):
        user=User.objects.create_user("writer",password="test-only-password",is_staff=True)
        user.groups.add(Group.objects.get(name="Content Editor"))
        self.client.force_login(user)
        self.assertEqual(self.client.post(reverse("crm:edit",args=["projects",Project.objects.first().pk]),{"title":"Blocked"}).status_code,403)
        self.assertEqual(self.client.get("/crm/export/").status_code,403)
