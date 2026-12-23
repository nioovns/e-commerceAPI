from decimal import Decimal
from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from cart.models import Cart
from products.models import Product
from .models import Order, OrderItem
from .serializers import OrderSerializer
from rest_framework.generics import ListAPIView, RetrieveAPIView


class CheckoutView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):

        try:
            cart = Cart.objects.select_for_update().get(
                user=request.user
            )
        except Cart.DoesNotExist:
            return Response(
                {"detail": "Cart not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        cart_items = cart.items.select_related("product")

        if not cart_items.exists():
            return Response(
                {"detail": "Your cart is empty."},
                status=status.HTTP_400_BAD_REQUEST
            )

        total_price = Decimal("0.00")
        products = []

        for item in cart_items:
            product = Product.objects.select_for_update().get(
                pk=item.product_id
            )

            if not product.is_active:
                return Response(
                    {"detail": f"{product.name} is unavailable."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if product.stock < item.quantity:
                return Response(
                    {"detail": f"Insufficient stock for {product.name}."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            total_price += product.price * item.quantity
            products.append((item, product))

        order = Order.objects.create(
            user=request.user,
            total_price=total_price
        )

        for item, product in products:
            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=item.quantity,
                unit_price=product.price
            )

            product.stock -= item.quantity
            product.save(update_fields=["stock"])

        cart_items.delete()

        return Response(
            OrderSerializer(order).data,
            status=status.HTTP_201_CREATED
        )
        

class OrderListView(ListAPIView):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Order.objects
            .filter(user=self.request.user)
            .prefetch_related("items__product")
            .order_by("-created_at")
        )


class OrderDetailView(RetrieveAPIView):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            Order.objects
            .filter(user=self.request.user)
            .prefetch_related("items__product")
        )