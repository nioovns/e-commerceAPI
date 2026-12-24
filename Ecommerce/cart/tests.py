from decimal import Decimal
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from products.models import Category, Product
from .models import Cart, CartItem


User = get_user_model()

class CartAPITestCase(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="user@example.com",
            password="testpassword123",
            phone_number="09120000001"
        )

        self.other_user = User.objects.create_user(
            email="other@example.com",
            password="testpassword123",
            phone_number="09120000002"
        )

        self.category = Category.objects.create(
            category_name="Shoes"
        )

        self.product = Product.objects.create(
            name="Nike Shoes",
            description="Running shoes",
            price=Decimal("55000.00"),
            stock=10,
            category=self.category,
            is_active=True
        )

        self.inactive_product = Product.objects.create(
            name="Inactive Shoes",
            description="Unavailable shoes",
            price=Decimal("30000.00"),
            stock=5,
            category=self.category,
            is_active=False
        )

        self.cart = Cart.objects.create(user=self.user)

        self.cart_item = CartItem.objects.create(
            cart=self.cart,
            product=self.product,
            quantity=2
        )

        self.client.force_authenticate(user=self.user)

    def test_get_cart_successful(self):
        response = self.client.get(reverse("cart"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.cart.id)
        self.assertEqual(len(response.data["items"]), 1)

    def test_get_cart_creates_cart_if_not_exists(self):
        Cart.objects.filter(user=self.user).delete()

        response = self.client.get(reverse("cart"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(Cart.objects.filter(user=self.user).exists())


    def test_add_product_to_cart_successful(self):
        response = self.client.post(
            reverse("add-to-cart"),
            {
                "product_id": self.product.id,
                "quantity": 3
            },
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        cart_item = CartItem.objects.get(
            cart=self.cart,
            product=self.product
        )

        # Existing quantity 2 + new quantity 3
        self.assertEqual(cart_item.quantity, 5)

    def test_add_product_without_quantity(self):
        self.cart_item.delete()

        response = self.client.post(
            reverse("add-to-cart"),
            {"product_id": self.product.id},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        cart_item = CartItem.objects.get(
            cart=self.cart,
            product=self.product
        )

        self.assertEqual(cart_item.quantity, 1)

    def test_add_inactive_product_fails(self):
        response = self.client.post(
            reverse("add-to-cart"),
            {
                "product_id": self.inactive_product.id,
                "quantity": 1
            },
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_add_nonexistent_product_fails(self):
        response = self.client.post(
            reverse("add-to-cart"),
            {
                "product_id": 9999,
                "quantity": 1
            },
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_add_product_with_invalid_quantity_fails(self):
        response = self.client.post(
            reverse("add-to-cart"),
            {
                "product_id": self.product.id,
                "quantity": 0
            },
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


    def test_remove_cart_item_successful(self):
        response = self.client.delete(
            reverse(
                "remove-cart-item",
                kwargs={"pk": self.cart_item.id}
            )
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.assertFalse(
            CartItem.objects.filter(id=self.cart_item.id).exists()
        )

    def test_user_cannot_remove_another_users_cart_item(self):
        other_cart = Cart.objects.create(user=self.other_user)

        other_item = CartItem.objects.create(
            cart=other_cart,
            product=self.product,
            quantity=1
        )

        response = self.client.delete(
            reverse(
                "remove-cart-item",
                kwargs={"pk": other_item.id}
            )
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        self.assertTrue(
            CartItem.objects.filter(id=other_item.id).exists()
        )


    def test_update_cart_item_successful(self):
        response = self.client.put(
            reverse(
                "update-cart-item",
                kwargs={"pk": self.cart_item.id}
            ),
            {"quantity": 5},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.cart_item.refresh_from_db()
        self.assertEqual(self.cart_item.quantity, 5)

    def test_update_cart_item_invalid_quantity(self):
        response = self.client.put(
            reverse(
                "update-cart-item",
                kwargs={"pk": self.cart_item.id}
            ),
            {"quantity": 0},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        self.cart_item.refresh_from_db()
        self.assertEqual(self.cart_item.quantity, 2)

    def test_update_nonexistent_cart_item(self):
        response = self.client.put(
            reverse(
                "update-cart-item",
                kwargs={"pk": 9999}
            ),
            {"quantity": 5},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_user_cannot_update_another_users_cart_item(self):
        other_cart = Cart.objects.create(user=self.other_user)

        other_item = CartItem.objects.create(
            cart=other_cart,
            product=self.product,
            quantity=2
        )

        response = self.client.put(
            reverse(
                "update-cart-item",
                kwargs={"pk": other_item.id}
            ),
            {"quantity": 5},
            format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        other_item.refresh_from_db()
        self.assertEqual(other_item.quantity, 2)


    def test_unauthenticated_user_cannot_access_cart(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(reverse("cart"))

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status

from users.models import User
from products.models import Product, Category
from cart.models import Cart, CartItem


class CartPermissionTests(APITestCase):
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

        self.cart1 = Cart.objects.create(user=self.user1)
        self.cart2 = Cart.objects.create(user=self.user2)

        self.item1 = CartItem.objects.create(
            cart=self.cart1,
            product=self.product,
            quantity=1,
        )

        self.item2 = CartItem.objects.create(
            cart=self.cart2,
            product=self.product,
            quantity=1,
        )

    def test_anonymous_user_cannot_access_cart(self):
        response = self.client.get(reverse("cart"))

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_user_cannot_delete_another_users_cart_item(self):
        self.client.force_authenticate(user=self.user1)

        response = self.client.delete(
            reverse("remove-cart-item", kwargs={"pk": self.item2.pk})
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        self.assertTrue(
            CartItem.objects.filter(pk=self.item2.pk).exists()
        )

    def test_user_cannot_update_another_users_cart_item(self):
        self.client.force_authenticate(user=self.user1)

        response = self.client.patch(
            reverse("update-cart-item", kwargs={"pk": self.item2.pk}),
            {"quantity": 3},
        )
        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        self.item2.refresh_from_db()
        self.assertEqual(self.item2.quantity, 1)