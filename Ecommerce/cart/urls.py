from django.urls import path
from .views import CartView, AddToCartView, RemoveCartItemView

urlpatterns = [
    path("", CartView.as_view(), name="cart"),
    path("add/", AddToCartView.as_view(), name="add-to-cart"),
    path("items/<int:pk>/", RemoveCartItemView.as_view(), name="remove-cart-item"),
]