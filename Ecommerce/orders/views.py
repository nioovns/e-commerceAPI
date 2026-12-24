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
from drf_spectacular.utils import extend_schema

class CheckoutView(APIView):
    permission_classes = [IsAuthenticated]
    
    @extend_schema(
        request=None,
        responses={201: OrderSerializer},
    )
    @transaction.atomic
    def post(self, request):
        try:
            cart = Cart.objects.select_for_update().get(
                user=request.user
            )
        except Cart.DoesNotExist:
            return Response(
                {"detail": "Cart not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        cart_items = list(
            cart.items.select_related("product").all()
        )

        if not cart_items:
            return Response(
                {"detail": "Your cart is empty."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Lock all products in a consistent order to reduce deadlocks.
        product_ids = [item.product_id for item in cart_items]

        locked_products = Product.objects.select_for_update().filter(
            pk__in=product_ids
        ).order_by("pk")

        products_by_id = {
            product.pk: product for product in locked_products
        }

        total_price = Decimal("0.00")
        order_items = []

        for item in cart_items:
            product = products_by_id.get(item.product_id)

            if product is None or not product.is_active:
                return Response(
                    {"detail": "A product in your cart is unavailable."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if product.stock < item.quantity:
                return Response(
                    {"detail": f"Insufficient stock for {product.name}."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            total_price += product.price * item.quantity
            order_items.append((item, product))

        order = Order.objects.create(
            user=request.user,
            total_price=total_price,
        )

        for item, product in order_items:
            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=item.quantity,
                unit_price=product.price,
            )

            product.stock -= item.quantity
            product.save(update_fields=["stock"])

        cart.items.all().delete()

        return Response(
            OrderSerializer(order).data,
            status=status.HTTP_201_CREATED,
        )

class OrderListView(ListAPIView):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()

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
        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()
        return (
            Order.objects
            .filter(user=self.request.user)
            .prefetch_related("items__product")
        )