from django.shortcuts import render
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.db import transaction
from decimal import Decimal

from .models import Product, Order, OrderItem


def home(request):
    products = Product.objects.all()
    return render(request, 'store/home.html',
                  {'products': products})


def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    return render(request, 'store/product_detail.html',
                  {'product': product})


def add_to_cart(request, pk):
    if request.method == "POST":
        product = get_object_or_404(Product, pk=pk)

        if product.stock < 1:
            messages.error(request, "Product out of stock.")
            return redirect('product_detail', pk=pk)

        cart = request.session.get('cart', {})
        key = str(pk)

        if int(cart.get(key, 0)) < product.stock:
            cart[key] = int(cart.get(key, 0)) + 1
            request.session['cart'] = cart
            messages.success(request, "Added to cart!")

    return redirect('cart')


def cart(request):
    cart_data = request.session.get('cart', {})
    products = Product.objects.filter(
        id__in=cart_data.keys()
    )

    items = []
    total = Decimal('0.00')

    for product in products:
        quantity = int(cart_data[str(product.id)])
        subtotal = product.price * quantity
        total += subtotal

        items.append({
            'product': product,
            'quantity': quantity,
            'subtotal': subtotal
        })

    return render(request, 'store/cart.html',
                  {'items': items, 'total': total})


def update_cart(request, pk):
    if request.method == "POST":
        product = get_object_or_404(Product, pk=pk)
        quantity = int(request.POST.get('quantity', 1))

        cart_data = request.session.get('cart', {})
        key = str(pk)

        if 1 <= quantity <= product.stock:
            if key in cart_data:
                cart_data[key] = quantity
        else:
            messages.error(request, "Invalid quantity.")

        request.session['cart'] = cart_data

    return redirect('cart')


def remove_from_cart(request, pk):
    if request.method == "POST":
        cart_data = request.session.get('cart', {})
        cart_data.pop(str(pk), None)
        request.session['cart'] = cart_data

    return redirect('cart')


@login_required
def checkout(request):
    cart_data = request.session.get('cart', {})

    if not cart_data:
        return redirect('cart')

    if request.method == "POST":
        try:
            with transaction.atomic():
                products = Product.objects.filter(
                    id__in=cart_data.keys()
                ).select_for_update()

                product_map = {
                    str(p.id): p for p in products
                }

                total = Decimal('0.00')

                for key, quantity in cart_data.items():
                    product = product_map.get(key)
                    quantity = int(quantity)

                    if not product or quantity < 1:
                        raise ValueError("Invalid cart item.")

                    if quantity > product.stock:
                        raise ValueError(
                            f"Insufficient stock for {product.name}"
                        )

                    total += product.price * quantity

                order = Order.objects.create(
                    user=request.user,
                    total_price=total
                )

                for key, quantity in cart_data.items():
                    product = product_map[key]
                    quantity = int(quantity)

                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        quantity=quantity,
                        price=product.price
                    )

                    product.stock -= quantity
                    product.save()

            request.session['cart'] = {}
            messages.success(request, "Order placed successfully!")
            return redirect('orders')

        except (ValueError, TypeError) as error:
            messages.error(request, str(error))

    return render(request, 'store/checkout.html')


@login_required
def orders(request):
    user_orders = Order.objects.filter(
        user=request.user
    ).prefetch_related('items__product')

    return render(request, 'store/orders.html',
                  {'orders': user_orders})


def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, "Account created!")
            return redirect('login')
    else:
        form = UserCreationForm()

    return render(request, 'registration/register.html',
                  {'form': form})