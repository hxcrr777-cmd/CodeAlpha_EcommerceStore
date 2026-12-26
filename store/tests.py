from django.core.management import call_command
from django.test import TestCase, override_settings
from .models import Category, Product


@override_settings(STORAGES={"staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}},
                   SECURE_SSL_REDIRECT=False, DEBUG=True, RESEND_API_KEY=None)
class ShopTests(TestCase):
    def test_seed_and_pages(self):
        call_command("seed_products", verbosity=0)
        call_command("seed_products", verbosity=0)
        self.assertEqual((Category.objects.count(), Product.objects.count()), (15, 150))
        product = Product.objects.first()
        for url in ["/", "/?q=Aurora", "/?page=2", f"/category/{product.category.slug}/", f"/product/{product.id}/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_signup_reaches_verify_page(self):
        response = self.client.post("/register/", {"username": "asha", "email": "asha@example.com",
            "password1": "Str0ng-pass-2026", "password2": "Str0ng-pass-2026"}, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "asha@example.com")
