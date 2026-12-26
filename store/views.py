
from decimal import Decimal

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.db import transaction
from django.shortcuts import render, get_object_or_404, redirect

from .models import Category, Product, Order, OrderItem
import secrets

from datetime import timedelta

from django.utils import timezone
from django.contrib.auth.hashers import (
    make_password,
    check_password
)
import resend
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.conf import settings

from .models import EmailVerification


# -------------------------
# USER REGISTRATION
# -------------------------

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = [
            'username',
            'email',
            'password1',
            'password2'
        ]

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "This email is already registered."
            )

        return email


# Generate and email OTP
def send_verification_code(user):
    code = f"{secrets.randbelow(1000000):06d}"

    verification, created = EmailVerification.objects.get_or_create(
        user=user,
        defaults={
            'code_hash': make_password(code),
            'expires_at': timezone.now() + timedelta(minutes=10),
            'last_sent_at': timezone.now(),
            'attempts': 0
        }
    )

    if not created:
        verification.code_hash = make_password(code)
        verification.expires_at = timezone.now() + timedelta(minutes=10)
        verification.last_sent_at = timezone.now()
        verification.attempts = 0
        verification.save()

    message = (
        f"Hello {user.username},\n\nYour ShopEase verification code is: {code}\n\n"
        "This code expires in 10 minutes. Do not share it with anyone.")

    if not settings.RESEND_API_KEY:
        if settings.DEBUG:  # local development: show the code in the terminal
            print(message)
            return
        raise RuntimeError("RESEND_API_KEY is not set")

    resend.api_key = settings.RESEND_API_KEY
    resend.Emails.send({
        "from": settings.DEFAULT_FROM_EMAIL,
        "to": [user.email],
        "subject": "ShopEase Email Verification",
        "text": message,
    })


# User Registration
def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)

        if form.is_valid():
            user = form.save(commit=False)
            user.email = form.cleaned_data['email']
            user.is_active = False
            user.save()

            request.session['pending_user_id'] = user.id

            try:
                send_verification_code(user)
                messages.success(
                    request,
                    "Verification code sent to your email!"
                )
            except Exception:
                messages.error(
                    request,
                    "Email could not be sent. Please try resending."
                )

            return redirect('verify_email')

    else:
        form = CustomUserCreationForm()

    return render(
        request,
        'registration/register.html',
        {'form': form}
    )


# Verify Email OTP
def verify_email(request):
    user_id = request.session.get('pending_user_id')

    if not user_id:
        messages.error(request, "Please register first.")
        return redirect('register')

    user = get_object_or_404(User, id=user_id)

    if user.is_active:
        return redirect('login')

    if request.method == 'POST':
        code = request.POST.get('otp', '').strip()

        verification = EmailVerification.objects.filter(
            user=user
        ).first()

        if not verification:
            messages.error(
                request,
                "No verification code found. Please resend."
            )
            return redirect('verify_email')

        if verification.attempts >= 5:
            messages.error(
                request,
                "Too many incorrect attempts. Please resend the code."
            )
            return redirect('verify_email')

        if timezone.now() > verification.expires_at:
            messages.error(
                request,
                "OTP expired. Please request a new code."
            )
            return redirect('verify_email')

        if not check_password(code, verification.code_hash):
            verification.attempts += 1
            verification.save(update_fields=['attempts'])

            messages.error(request, "Incorrect verification code.")
            return redirect('verify_email')

        user.is_active = True
        user.save(update_fields=['is_active'])

        verification.delete()
        request.session.pop('pending_user_id', None)

        messages.success(
            request,
            "Email verified! Your account is ready. Please log in."
        )

        return redirect('login')

    return render(
        request,
        'registration/verify_email.html',
        {'email': user.email}
    )


# Resend OTP
def resend_verification(request):
    if request.method != 'POST':
        return redirect('verify_email')

    user_id = request.session.get('pending_user_id')

    if not user_id:
        return redirect('register')

    user = get_object_or_404(User, id=user_id)

    if user.is_active:
        return redirect('login')

    verification = EmailVerification.objects.filter(
        user=user
    ).first()

    if verification:
        wait_time = (
            timezone.now() - verification.last_sent_at
        ).total_seconds()

        if wait_time < 60:
            messages.warning(
                request,
                f"Please wait {int(60 - wait_time)} seconds before requesting another code."
            )
            return redirect('verify_email')

    try:
        send_verification_code(user)

        messages.success(
            request,
            "A new verification code has been sent!"
        )

    except Exception:
        messages.error(
            request,
            "Unable to send email. Please try again later."
        )

    return redirect('verify_email')



# -------------------------
# HOMEPAGE
# -------------------------

def home(request):
    query = request.GET.get('q', '').strip()
    products = Product.objects.order_by('-created_at', 'id')
    sections = []
    if query:
        products = products.filter(
            Q(name__icontains=query) | Q(brand__icontains=query)
            | Q(category__name__icontains=query) | Q(description__icontains=query))
    elif not request.GET.get('page'):
        sections = [
            ('Featured products', products.filter(is_featured=True)[:4]),
            ('Best sellers', products.filter(is_best_seller=True)[:4]),
        ]
    return listing(request, products, query=query, sections=sections,
                   title=f'Results for "{query}"' if query else 'All products')


def category_page(request, slug):
    category = get_object_or_404(Category, slug=slug)
    return listing(request, category.products.order_by('id'),
                   title=category.name, category=category)


def listing(request, products, **context):
    context['page'] = Paginator(products, 24).get_page(request.GET.get('page'))
    context['categories'] = Category.objects.annotate(total=Count('products'))
    return render(request, 'store/home.html', context)


# -------------------------
# PRODUCT DETAILS
# -------------------------

def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)

    return render(request, 'store/product_detail.html', {
        'product': product
    })


# -------------------------
# ADD TO CART
# -------------------------

@login_required
def add_to_cart(request, pk):
    if request.method != 'POST':
        return redirect('home')

    product = get_object_or_404(Product, pk=pk)

    if product.stock <= 0:
        messages.error(request, "Product is out of stock!")
        return redirect('home')

    cart_items = request.session.get('cart', {})
    product_id = str(pk)

    current_quantity = int(cart_items.get(product_id, 0))

    if current_quantity < product.stock:
        cart_items[product_id] = current_quantity + 1
        request.session['cart'] = cart_items
        messages.success(request, "Product added to cart!")
    else:
        messages.warning(request, "Available stock limit reached!")

    return redirect('cart')


# -------------------------
# VIEW CART
# -------------------------

@login_required
def cart(request):
    cart_items = request.session.get('cart', {})
    products = []
    total = Decimal('0.00')

    for product_id, quantity in cart_items.items():
        product = Product.objects.filter(pk=product_id).first()

        if product is None:
            continue

        quantity = int(quantity)
        subtotal = product.price * quantity

        products.append({
            'product': product,
            'quantity': quantity,
            'subtotal': subtotal
        })

        total += subtotal

    return render(request, 'store/cart.html', {
        'cart_items': products,
        'total': total
    })


# -------------------------
# UPDATE CART
# -------------------------

@login_required
def update_cart(request, pk):
    if request.method != 'POST':
        return redirect('cart')

    cart_items = request.session.get('cart', {})
    product = get_object_or_404(Product, pk=pk)

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (ValueError, TypeError):
        messages.error(request, "Invalid quantity!")
        return redirect('cart')

    if quantity <= 0:
        cart_items.pop(str(pk), None)

    elif quantity > product.stock:
        messages.error(request, "Requested quantity exceeds available stock!")
        return redirect('cart')

    else:
        cart_items[str(pk)] = quantity

    request.session['cart'] = cart_items

    return redirect('cart')


# -------------------------
# REMOVE FROM CART
# -------------------------

@login_required
def remove_from_cart(request, pk):
    if request.method != 'POST':
        return redirect('cart')

    cart_items = request.session.get('cart', {})
    cart_items.pop(str(pk), None)

    request.session['cart'] = cart_items

    messages.success(request, "Product removed from cart!")

    return redirect('cart')


# -------------------------
# CHECKOUT
# -------------------------

@login_required
@transaction.atomic
def checkout(request):
    if request.method != 'POST':
        return redirect('cart')

    cart_items = request.session.get('cart', {})

    if not cart_items:
        messages.warning(request, "Your cart is empty!")
        return redirect('cart')

    order_products = []
    total = Decimal('0.00')

    # Verify stock and calculate total
    for product_id, quantity in cart_items.items():

        try:
            quantity = int(quantity)
        except (ValueError, TypeError):
            messages.error(request, "Invalid cart quantity!")
            return redirect('cart')

        if quantity <= 0:
            messages.error(request, "Invalid cart quantity!")
            return redirect('cart')

        product = get_object_or_404(
            Product.objects.select_for_update(),
            pk=product_id
        )

        if quantity > product.stock:
            messages.error(
                request,
                f"Insufficient stock for {product.name}!"
            )
            return redirect('cart')

        total += product.price * quantity
        order_products.append((product, quantity))

    # Create order
    order = Order.objects.create(
        user=request.user,
        total_price=total,
        status="Placed"
    )

    # Create order items and update stock
    for product, quantity in order_products:

        OrderItem.objects.create(
            order=order,
            product=product,
            quantity=quantity,
            price=product.price
        )

        product.stock -= quantity
        product.save(update_fields=['stock'])

    # Clear cart
    request.session['cart'] = {}

    messages.success(request, "Your order was placed successfully!")

    return redirect('orders')


# -------------------------
# ORDER HISTORY
# -------------------------

@login_required
def orders(request):
    user_orders = Order.objects.filter(
        user=request.user
    ).prefetch_related('items__product').order_by('-created_at')

    return render(request, 'store/orders.html', {
        'orders': user_orders
    })
