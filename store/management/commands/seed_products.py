from urllib.parse import quote_plus
from django.core.management.base import BaseCommand
from store.models import Category, Product

DATA = {
 "Electronics": (1499, "Bluetooth Speaker,Wireless Earbuds,LED Smart TV,Soundbar,Power Bank,Smart Plug,Webcam,Projector,FM Radio,Headphones"),
 "Mobiles and Smartphones": (7999, "Lite 5G,Plus 5G,Pro 5G,Max,Mini,Camera Edition,Power Edition,Fold,Flip,Feature Phone"),
 "Laptops and Computers": (12999, "Student Laptop,Office Laptop,Ultrabook,Creator Laptop,Desktop PC,All-in-One PC,Monitor,Mini PC,Tablet,Printer"),
 "Fashion - Men": (399, "T-Shirt,Formal Shirt,Jeans,Chinos,Hoodie,Jacket,Kurta,Shorts,Blazer,Track Pants"),
 "Fashion - Women": (449, "Kurti,Saree,Dress,Top,Jeans,Palazzo,Cardigan,Skirt,Dupatta,Jacket"),
 "Footwear": (499, "Running Shoes,Sneakers,Loafers,Sandals,Flip Flops,Formal Shoes,Boots,Heels,Flats,Slippers"),
 "Home and Kitchen": (299, "Pressure Cooker,Non-stick Pan,Mixer Grinder,Kettle,Dinner Set,Water Bottle,Storage Jars,Bedsheet,Table Lamp,Curtains"),
 "Furniture": (1999, "Office Chair,Study Table,Bookshelf,Sofa,Bed Frame,Wardrobe,Coffee Table,Shoe Rack,TV Unit,Bean Bag"),
 "Beauty and Personal Care": (149, "Face Wash,Moisturiser,Sunscreen,Shampoo,Conditioner,Lip Balm,Body Lotion,Hair Oil,Trimmer,Hair Dryer"),
 "Grocery": (79, "Basmati Rice,Wheat Flour,Toor Dal,Sunflower Oil,Tea,Coffee,Honey,Oats,Almonds,Spice Mix"),
 "Sports and Fitness": (249, "Yoga Mat,Dumbbell Set,Cricket Bat,Football,Badminton Racket,Skipping Rope,Gym Bag,Resistance Bands,Cycle Helmet,Shaker"),
 "Books": (199, "Python Basics,Web Design Notes,Data Structures Guide,Short Stories,Cooking at Home,Money Basics,Indian History Primer,Puzzle Book,Science for Kids,Study Planner"),
 "Toys and Baby Products": (199, "Building Blocks,Soft Toy,Puzzle Set,RC Car,Doll House,Baby Wipes,Feeding Bottle,Baby Blanket,Art Kit,Board Game"),
 "Watches and Accessories": (299, "Analog Watch,Digital Watch,Smart Band,Sunglasses,Leather Wallet,Belt,Backpack,Cap,Handbag,Travel Pouch"),
 "Gaming Accessories": (399, "Gaming Mouse,Mechanical Keyboard,Gaming Headset,Controller,Mouse Pad,Cooling Pad,Gaming Chair,Capture Card,RGB Light Strip,Headset Stand"),
}
BRANDS = ["Aurora", "Nimbus", "Verdant", "Kestrel", "Lumio"]


def picture(text):
    return f"https://placehold.co/600x600/e8eefc/1e3a8a.png?text={quote_plus(text)}"


class Command(BaseCommand):
    help = "Add 150 sample products (safe to run repeatedly; keeps your edits)."

    def handle(self, *args, **options):
        added = 0
        for c, (name, (base, items)) in enumerate(DATA.items(), 1):
            category, _ = Category.objects.get_or_create(name=name, defaults={
                "description": f"Sample range of {name} products.", "image": picture(name)})
            for i, item in enumerate(items.split(",")):
                brand = BRANDS[(c + i) % 5]
                original = base + i * max(20, base // 5)
                off = (5, 10, 15, 20, 30, 40)[(c + i) % 6]
                _, created = Product.objects.get_or_create(sku=f"SE-{c:02}-{i + 1:03}", defaults={
                    "name": f"{brand} {item}", "brand": brand, "category": category,
                    "description": f"Sample listing: {brand} {item} in {name}. Brand, price and rating are invented for demonstration.",
                    "original_price": original, "price": round(original * (100 - off) / 100),
                    "stock": 3 if i == 9 else 15 + i * 2, "image": picture(item),
                    "rating": f"{3.6 + ((c + i) % 13) / 10:.1f}", "review_count": 20 + (c * 17 + i * 31) % 400,
                    "is_featured": i == 0, "is_best_seller": i == 1, "is_sample": True})
                added += created
        self.stdout.write(f"Added {added}; database now has {Product.objects.count()} products.")
