from django.test import TestCase, TransactionTestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient, APIRequestFactory, force_authenticate, APITestCase
from products.models import Product, Category
from cart.models import Cart, CartItem
from .models import Order, OrderItem
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from django.db import close_old_connections
from users.models import User
from orders.views import CheckoutView
from django.urls import reverse
from rest_framework import status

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
        
        
    def test_order_list_only_returns_current_users_orders(self):
        checkout_response = self.client.post("/api/orders/checkout/")
        self.assertEqual(checkout_response.status_code, 201)
        own_order_id = checkout_response.data["id"]

        another_user = User.objects.create_user(
            email="another@example.com",
            phone_number="09120000001",
            password="testpass123"
        )

        other_order = Order.objects.create(
            user=another_user,
            total_price=500
        )

        response = self.client.get("/api/orders/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

        returned_order_ids = [
            order["id"] for order in response.data["results"]
        ]

        self.assertIn(own_order_id, returned_order_ids)
        self.assertNotIn(other_order.id, returned_order_ids)
          
class CheckoutConcurrencyTest(TransactionTestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.barrier = Barrier(2)

        self.user1 = User.objects.create_user(
            email="user1@test.com",
            password="TestPassword123!",
            phone_number="09120000001",
        )

        self.user2 = User.objects.create_user(
            email="user2@test.com",
            password="TestPassword123!",
            phone_number="09120000002",
        )

        self.category = Category.objects.create(
            category_name="Electronics"
        )

        self.product = Product.objects.create(
            name="Test Product",
            description="Concurrency test",
            price=100,
            stock=1,
            category=self.category,
            is_active=True,
        )

        self.cart1 = Cart.objects.create(user=self.user1)
        self.cart2 = Cart.objects.create(user=self.user2)

        CartItem.objects.create(
            cart=self.cart1,
            product=self.product,
            quantity=1,
        )

        CartItem.objects.create(
            cart=self.cart2,
            product=self.product,
            quantity=1,
        )

    def checkout(self, user):
        close_old_connections()

        try:
            request = self.factory.post("/checkout/")
            force_authenticate(request, user=user)
            self.barrier.wait(timeout=10)
            response = CheckoutView.as_view()(request)

            return response.status_code

        finally:
            close_old_connections()

    def test_two_users_cannot_buy_last_product_simultaneously(self):

        with ThreadPoolExecutor(max_workers=2) as executor:
            future1 = executor.submit(
                self.checkout, self.user1
            )

            future2 = executor.submit(
                self.checkout, self.user2
            )

            results = [
                future1.result(timeout=30),
                future2.result(timeout=30),
            ]

        self.assertEqual(results.count(201), 1)
        self.assertEqual(results.count(400), 1)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 0)
        self.assertEqual(Order.objects.count(), 1)
        total_cart_items = CartItem.objects.count()
        self.assertEqual(total_cart_items, 1)
        

class OrderPermissionTests(APITestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(
            email="user1@test.com",
            password="TestPassword123!",
            phone_number="09120000001",
        )

        self.user2 = User.objects.create_user(
            email="user2@test.com",
            password="TestPassword123!",
            phone_number="09120000002",
        )

        category = Category.objects.create(
            category_name="Electronics"
        )

        self.product = Product.objects.create(
            name="Laptop",
            description="Test laptop",
            price=1000,
            stock=5,
            category=category,
        )

        self.order1 = Order.objects.create(
            user=self.user1,
            total_price=1000,
        )

        self.order2 = Order.objects.create(
            user=self.user2,
            total_price=1000,
        )

        OrderItem.objects.create(
            order=self.order1,
            product=self.product,
            quantity=1,
            unit_price=1000,
        )

        OrderItem.objects.create(
            order=self.order2,
            product=self.product,
            quantity=1,
            unit_price=1000,
        )

        self.order_list_url = reverse("order-list")

    def test_anonymous_user_cannot_access_orders(self):
        response = self.client.get(self.order_list_url)
        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_user_can_only_see_own_orders(self):
        self.client.force_authenticate(user=self.user1)
        response = self.client.get(self.order_list_url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        returned_ids = {
            order["id"] for order in response.data["results"]
        }

        self.assertIn(self.order1.id, returned_ids)
        self.assertNotIn(self.order2.id, returned_ids)

    def test_user_cannot_retrieve_another_users_order(self):
        self.client.force_authenticate(user=self.user1)
        response = self.client.get(
            reverse(
                "order-detail",
                kwargs={"pk": self.order2.pk},
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_user_can_retrieve_own_order(self):
        self.client.force_authenticate(user=self.user1)
        response = self.client.get(
            reverse(
                "order-detail",
                kwargs={"pk": self.order1.pk},
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(response.data["id"], self.order1.id)