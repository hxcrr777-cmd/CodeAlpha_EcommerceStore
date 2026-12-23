from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    path('product/<int:pk>/',
         views.product_detail, name='product_detail'),

    path('cart/', views.cart, name='cart'),

    path('add/<int:pk>/',
         views.add_to_cart, name='add_to_cart'),

    path('update/<int:pk>/',
         views.update_cart, name='update_cart'),

    path('remove/<int:pk>/',
         views.remove_from_cart, name='remove_from_cart'),

    path('checkout/', views.checkout, name='checkout'),

    path('orders/', views.orders, name='orders'),

    path('register/', views.register, name='register'),

    path('login/',
         auth_views.LoginView.as_view(),
         name='login'),

    path('logout/',
         auth_views.LogoutView.as_view(),
         name='logout'),
]