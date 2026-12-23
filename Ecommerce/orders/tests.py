from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from products.models import Product, Category
from cart.models import Cart, CartItem
from .models import Order, OrderItem

User = get_user_model()


class CheckoutTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="test@example.com",
            phone_number="09120000000",
            password="testpass123"
        )

        self.client.force_authenticate(user=self.user)
        self.category = Category.objects.create(category_name="Shoes")
        self.product = Product.objects.create(
            name="Test Shoes",
            price=1000,
            stock=10,
            category=self.category,
            is_active=True
        )

        self.cart = Cart.objects.create(user=self.user)

        CartItem.objects.create(
            cart=self.cart,
            product=self.product,
            quantity=2
        )

    def test_successful_checkout(self):
        response = self.client.post("/api/orders/checkout/")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(OrderItem.objects.count(), 1)

        self.product.refresh_from_db()

        self.assertEqual(self.product.stock, 8)
        self.assertEqual(self.cart.items.count(), 0)
        self.assertEqual(response.data["total_price"], "2000.00")
        self.assertEqual(response.data["status"], "pending")
        self.assertEqual(response.data["items"][0]["unit_price"], "1000.00")
        
    def test_empty_cart(self):
        self.cart.items.all().delete()

        response = self.client.post("/api/orders/checkout/")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)
        
    def test_insufficient_stock(self):
        self.product.stock = 1
        self.product.save()

        response = self.client.post("/api/orders/checkout/")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 1)
        self.assertEqual(self.cart.items.count(), 1)
        
    def test_inactive_product(self):
        self.product.is_active = False
        self.product.save()

        response = self.client.post("/api/orders/checkout/")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 10)
        self.assertEqual(self.cart.items.count(), 1)
        
    def test_unauthenticated_checkout(self):
        self.client.force_authenticate(user=None)

        response = self.client.post("/api/orders/checkout/")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(Order.objects.count(), 0)
        
    def test_cart_not_found(self):
        self.cart.delete()

        response = self.client.post("/api/orders/checkout/")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(Order.objects.count(), 0)
        
      
        
    def test_order_list(self):
        self.client.post("/api/orders/checkout/")

        response = self.client.get("/api/orders/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_order_detail(self):
        checkout_response = self.client.post("/api/orders/checkout/")
        order_id = checkout_response.data["id"]

        response = self.client.get(f"/api/orders/{order_id}/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], order_id)

    def test_user_cannot_access_another_users_order(self):
        checkout_response = self.client.post("/api/orders/checkout/")
        order_id = checkout_response.data["id"]

        another_user = User.objects.create_user(
            email="another@example.com",
            phone_number="09120000001",
            password="testpass123"
        )

        self.client.force_authenticate(user=another_user)

        response = self.client.get(f"/api/orders/{order_id}/")

        self.assertEqual(response.status_code, 404)

    def test_unauthenticated_order_list(self):
        self.client.force_authenticate(user=None)

        response = self.client.get("/api/orders/")

        self.assertEqual(response.status_code, 401)

    def test_unauthenticated_order_detail(self):
        self.client.force_authenticate(user=None)

        response = self.client.get("/api/orders/1/")

        self.assertEqual(response.status_code, 401)