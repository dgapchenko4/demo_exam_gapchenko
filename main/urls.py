from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('guest/', views.guest_login, name='guest_login'),
    path('logout/', views.logout_view, name='logout'),
    path('products/', views.product_list, name='product_list'),
    path('product/add/', views.product_form, name='product_add'),
    path('product/edit/<int:pk>/', views.product_form, name='product_edit'),
    path('product/delete/<int:pk>/', views.product_delete, name='product_delete'),
]