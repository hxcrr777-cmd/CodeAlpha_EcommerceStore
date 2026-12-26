
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Homepage
    path('', views.home, name='home'),

    path('category/<slug:slug>/', views.category_page, name='category'),
    path('verify/', views.verify_email, name='verify_email'),
    path('verify/resend/', views.resend_verification, name='resend_verification'),

    # Product Details
    path('product/<int:pk>/',
         views.product_detail, name='product_detail'),

    # Shopping Cart
    path('cart/', views.cart, name='cart'),

    path('add/<int:pk>/',
         views.add_to_cart, name='add_to_cart'),

    path('update/<int:pk>/',
         views.update_cart, name='update_cart'),

    path('remove/<int:pk>/',
         views.remove_from_cart, name='remove_from_cart'),

    # Checkout
    path('checkout/', views.checkout, name='checkout'),

    # Orders
    path('orders/', views.orders, name='orders'),

    # Registration
    path('register/', views.register, name='register'),

    # Login
    path('login/',
         auth_views.LoginView.as_view(
             template_name='registration/login.html'
         ),
         name='login'),

    # Logout
    path('logout/',
         auth_views.LogoutView.as_view(),
         name='logout'),
]

