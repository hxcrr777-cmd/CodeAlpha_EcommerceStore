from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone
from django.utils.text import slugify


def copy_categories(apps, schema_editor):
    Category = apps.get_model("store", "Category")
    Product = apps.get_model("store", "Product")
    for product in Product.objects.all():
        name = product.old_category.strip() or "Uncategorised"
        product.category, _ = Category.objects.get_or_create(name=name, defaults={"slug": slugify(name)})
        product.save(update_fields=["category"])


def fk(**kw):
    return models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="products", to="store.category", **kw)


class Migration(migrations.Migration):
    atomic = False
    dependencies = [("store", "0002_emailverification")]
    operations = [
        migrations.CreateModel("Category", [
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("name", models.CharField(max_length=100, unique=True)),
            ("slug", models.SlugField(blank=True, max_length=110, unique=True)),
            ("description", models.TextField(blank=True)),
            ("image", models.URLField(blank=True)),
        ], options={"ordering": ["name"], "verbose_name_plural": "categories"}),
        migrations.RenameField("product", "category", "old_category"),
        migrations.AddField("product", "category", fk(null=True)),
        migrations.RunPython(copy_categories, migrations.RunPython.noop),
        migrations.RemoveField("product", "old_category"),
        migrations.AlterField("product", "category", fk()),
        migrations.AddField("product", "brand", models.CharField(blank=True, db_index=True, max_length=100)),
        migrations.AddField("product", "sku", models.CharField(blank=True, max_length=40, null=True, unique=True)),
        migrations.AddField("product", "original_price", models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True)),
        migrations.AddField("product", "rating", models.DecimalField(decimal_places=1, default=0, max_digits=2)),
        migrations.AddField("product", "review_count", models.PositiveIntegerField(default=0)),
        migrations.AddField("product", "is_featured", models.BooleanField(default=False)),
        migrations.AddField("product", "is_best_seller", models.BooleanField(default=False)),
        migrations.AddField("product", "is_sample", models.BooleanField(default=False)),
        migrations.AddField("product", "created_at", models.DateTimeField(db_index=True, default=django.utils.timezone.now)),
    ]
