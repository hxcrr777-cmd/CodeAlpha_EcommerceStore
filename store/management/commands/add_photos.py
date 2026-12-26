import json
import os
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.management.base import BaseCommand
from store.models import Product

# Some product names make poor photo searches, so use one word for these categories
CATEGORY_SEARCH = {"Mobiles and Smartphones": "smartphone", "Books": "book"}


def fetch(url):
    request = Request(url, headers={"User-Agent": "ShopEase/1.0"})
    for wait in (30, 60, 120, None):
        try:
            with urlopen(request, timeout=20) as response:
                data = response.read()
            time.sleep(3)  # go slowly to stay under the limit
            return data
        except HTTPError as error:
            if error.code != 429 or wait is None:
                # show the host only: the full address contains the API key
                raise RuntimeError(f"HTTP {error.code} from {request.host}") from None
            print(f"{request.host} is busy. Waiting {wait} seconds...", flush=True)
            time.sleep(wait)


def search(query, key):
    params = {"key": key, "q": query, "image_type": "photo", "safesearch": "true", "per_page": 10}
    data = json.loads(fetch("https://pixabay.com/api/?" + urlencode(params)))
    return [photo["webformatURL"] for photo in data["hits"]]


class Command(BaseCommand):
    help = "Download Pixabay photos for sample products. Needs PIXABAY_API_KEY for new downloads."

    def handle(self, *args, **options):
        key = os.environ.get("PIXABAY_API_KEY")
        folder = settings.BASE_DIR / "store" / "static" / "store" / "products"
        folder.mkdir(parents=True, exist_ok=True)
        found, used, changed, missing = {}, {}, 0, 0
        # Only placeholders are replaced, so images you set yourself are kept
        products = Product.objects.filter(is_sample=True, image__contains="placehold.co")
        for product in products.select_related("category").order_by("id"):
            query = CATEGORY_SEARCH.get(product.category.name) or product.name.removeprefix(product.brand).strip()
            number = used.get(query, 0)
            used[query] = number + 1
            file = folder / f"{product.sku}.jpg"
            if not file.exists():
                if not key:
                    missing += 1
                    continue
                try:
                    if query not in found:
                        found[query] = search(query, key)
                    if not found[query]:
                        missing += 1
                        continue
                    file.write_bytes(fetch(found[query][number % len(found[query])]))
                except Exception as error:
                    self.stderr.write(f"Stopped: {error}. Run the command again in a minute to continue.")
                    break
            product.image = f"{settings.STATIC_URL}store/products/{file.name}"
            product.save(update_fields=["image"])
            changed += 1
            self.stdout.write(f"{changed}: {product.name}")
        self.stdout.write(f"Added photos to {changed} products. {missing} have no photo.")
