from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase, APIClient
from .models import Category, Product, ProductImage
from users.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from io import BytesIO
from PIL import Image
from products.models import Category, Product
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.db import connection

class CategoryAPITestCase(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@test.com",
            password="Admin12345",
            phone_number="09123456789",
            is_staff=True
        )

        self.user = User.objects.create_user(
            email="user@test.com",
            password="User12345",
            phone_number="09987654321"
        )

        self.category = Category.objects.create(
            category_name="Shoes"
        )
    
    def test_category_list(self):
        response = self.client.get(
            reverse("categories")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )
    
    
    def test_create_category_successful(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.post(
            reverse("categories"),
            {
                "category_name": "Laptops"
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        self.assertEqual(
            Category.objects.count(),
            2
        )    
    
    def test_create_category_unauthorized(self):
        response = self.client.post(
            reverse("categories"),
            {
                "category_name": "Laptops"
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )
    
    def test_create_category_by_user(self):
        self.client.force_authenticate(
            user=self.user
        )

        response = self.client.post(
            reverse("categories"),
            {
                "category_name": "Laptops"
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_create_category_with_invalid_name(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.post(
            reverse("categories"),
            {
                "category_name": "A"
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )
        
    def test_create_category_duplicate_name(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.post(
            reverse("categories"),
            {
                "category_name": "clothes"
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )
        
        response2 = self.client.post(
            reverse("categories"),
            {
                "category_name": "clothes"
            }
        )
        self.assertEqual(
            response2.status_code,
            status.HTTP_400_BAD_REQUEST
        )
        
        
        
    def test_update_category_successful(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.post(
            reverse("categories"),
            {
                "category_name": "Laptops"
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        category = Category.objects.get(
            category_name="Laptops"
        )

        response2 = self.client.patch(
            reverse(
                "category-detail",
                kwargs={"pk": category.id}
            ),
            {
                "category_name": "clothes"
            }
        )

        self.assertEqual(
            response2.status_code,
            status.HTTP_200_OK
        )

        category.refresh_from_db()

        self.assertEqual(
            category.category_name,
            "clothes"
        )
        
    def test_update_category_by_user(self):
        self.client.force_authenticate(
            user=self.user
        )

        response = self.client.patch(
            reverse(
                "category-detail",
                kwargs={"pk": self.category.id}
            ),
            {
                "category_name": "Clothes"
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )
        
    def test_update_category_unauthorized(self):
        response = self.client.patch(
            reverse(
                "category-detail",
                kwargs={"pk": self.category.id}
            ),
            {
                "category_name": "Clock"
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )
        
    def test_update_category_with_invalid_name(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.post(
            reverse("categories"),
            {
                "category_name": "Laptops"
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        category = Category.objects.get(
            category_name="Laptops"
        )

        response2 = self.client.patch(
            reverse(
                "category-detail",
                kwargs={"pk": category.id}
            ),
            {
                "category_name": "L"
            }
        )

        self.assertEqual(
            response2.status_code,
            status.HTTP_400_BAD_REQUEST
        )
        
    def test_update_category_with_duplicate_name(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.post(
            reverse("categories"),
            {
                "category_name": "Laptops"
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        category = Category.objects.get(
            category_name="Laptops"
        )

        response2 = self.client.patch(
            reverse(
                "category-detail",
                kwargs={"pk": category.id}
            ),
            {
                "category_name": "Shoes"
            }
        )

        self.assertEqual(
            response2.status_code,
            status.HTTP_400_BAD_REQUEST
        )
    
    
    def test_delete_category_successful(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.post(
            reverse("categories"),
            {
                "category_name": "Laptops"
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        category = Category.objects.get(
            category_name="Laptops"
        )

        response2 = self.client.delete(
            reverse(
                "category-detail",
                kwargs={"pk": category.id}
            )
        )

        self.assertEqual(
            response2.status_code,
            status.HTTP_204_NO_CONTENT
        )
        self.assertFalse(
            Category.objects.filter(
                id=category.id
            ).exists()
        )

    def test_delete_category_by_user(self):
        self.client.force_authenticate(
            user=self.user
        )

        response2 = self.client.delete(
            reverse(
                "category-detail",
                kwargs={"pk": self.category.id}
            )
        )

        self.assertEqual(
            response2.status_code,
            status.HTTP_403_FORBIDDEN
        )
        
    def test_delete_category_unauthorized(self):
        response = self.client.delete(
            reverse(
                "category-detail",
                kwargs={"pk": self.category.id}
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )
        

class ProductAPITestCase(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@test.com",
            password="Admin12345",
            phone_number="09123456789",
            is_staff=True
        )

        self.user = User.objects.create_user(
            email="user@test.com",
            password="User12345",
            phone_number="09987654321"
        )

        self.category = Category.objects.create(
            category_name="Shoes"
        )

        self.product = Product.objects.create(
            name="Nike Shoes",
            description="Running shoes",
            price=55000,
            stock=10,
            category=self.category
        )
        
        self.laptop_category = Category.objects.create(
            category_name="Laptops"
        )

        self.product2 = Product.objects.create(
            name="Dell Laptop",
            description="Professional laptop",
            price=80000000,
            stock=5,
            category=self.laptop_category
        )

        self.product3 = Product.objects.create(
            name="Adidas Shoes",
            description="Running sports shoes",
            price=70000,
            stock=15,
            category=self.category
        )

    def test_product_list(self):
        response = self.client.get(
            reverse("products")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        ) 
    
    def test_product_detail(self):
        response = self.client.get(
            reverse(
                "product-detail",
                kwargs={"pk": self.product.id}
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            response.data["name"],
            "Nike Shoes"
        )

        self.assertEqual(
            response.data["stock"],
            10
        )
    
    
    def test_filter_products_by_category(self):
        response = self.client.get(
            reverse("products"),
            {"category": self.laptop_category.id}
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            len(response.data["results"]),
            1
        )

        self.assertEqual(
            response.data["results"][0]["name"],
            "Dell Laptop"
        )
             
    def test_search_products_by_name(self):
        response = self.client.get(
            reverse("products"),
            {"search": "Dell"}
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            len(response.data["results"]),
            1
        )

        self.assertEqual(
            response.data["results"][0]["name"],
            "Dell Laptop"
        )
    
    def test_search_products_by_description(self):
        response = self.client.get(
            reverse("products"),
            {"search": "Professional"}
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            len(response.data["results"]),
            1
        )

        self.assertEqual(
            response.data["results"][0]["name"],
            "Dell Laptop"
        )
       
    def test_order_products_by_price(self):
        response = self.client.get(
            reverse("products"),
            {"ordering": "price"}
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        prices = [
            float(product["price"])
            for product in response.data["results"]
        ]

        self.assertEqual(
            prices,
            sorted(prices)
        )
    
    def test_order_products_by_price_descending(self):
        response = self.client.get(
            reverse("products"),
            {"ordering": "-price"}
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        prices = [
            float(product["price"])
            for product in response.data["results"]
        ]

        self.assertEqual(
            prices,
            sorted(prices, reverse=True)
        )
       
    def test_order_products_by_created_at(self):
        response = self.client.get(
            reverse("products"),
            {"ordering": "-created_at"}
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        product_ids = [
            product["id"]
            for product in response.data["results"]
        ]

        self.assertEqual(
            product_ids,
            [
                self.product3.id,
                self.product2.id,
                self.product.id
            ]
        ) 
       
    def test_product_pagination(self):
        response = self.client.get(
            reverse("products")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertIn("count", response.data)
        self.assertIn("next", response.data)
        self.assertIn("previous", response.data)
        self.assertIn("results", response.data)
    
    def test_product_pagination_page_size(self):
        response = self.client.get(
            reverse("products")
        )

        self.assertLessEqual(
            len(response.data["results"]),
            10
        )
    
    
       
    def test_create_product_successful(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.post(
            reverse("products"),
            {
                "name": "Laptop",
                "description": "Gaming laptop",
                "price": 50000000,
                "stock": 5,
                "category_id": self.category.id
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        self.assertEqual(
            Product.objects.count(),
            4
        )

        product = Product.objects.get(
            name="Laptop"
        )

        self.assertEqual(
            product.price,
            50000000
        )

        self.assertEqual(
            product.stock,
            5
        )

        self.assertEqual(
            product.category,
            self.category
        )
        
    def test_create_product_unauthorized(self):
        response = self.client.post(
            reverse("products"),
            {
                "name": "Laptop",
                "description": "Gaming laptop",
                "price": 50000000,
                "stock": 5,
                "category_id": self.category.id
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )
        
    def test_create_product_by_user(self):
        self.client.force_authenticate(
            user=self.user
        )

        response = self.client.post(
            reverse("products"),
            {
                "name": "Laptop",
                "description": "Gaming laptop",
                "price": 50000000,
                "stock": 5,
                "category_id": self.category.id
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )
        
    def test_create_product_with_invalid_name(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.post(
            reverse("products"),
            {
                "name": "A",
                "description": "Gaming laptop",
                "price": 50000000,
                "stock": 5,
                "category_id": self.category.id
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )
        
    def test_create_product_without_name(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.post(
            reverse("products"),
            {
                "description": "Gaming laptop",
                "price": 50000000,
                "stock": 5,
                "category_id": self.category.id
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_create_product_with_invalid_price(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.post(
            reverse("products"),
            {
                "name": "Laptop",
                "description": "Gaming laptop",
                "price": 0,
                "stock": 5,
                "category_id": self.category.id
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )
        
    def test_create_product_with_negative_price(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.post(
            reverse("products"),
            {
                "name": "Laptop",
                "description": "Gaming laptop",
                "price": -5000,
                "stock": 5,
                "category_id": self.category.id
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )
        
    def test_create_product_with_negative_stock(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.post(
            reverse("products"),
            {
                "name": "Laptop",
                "description": "Gaming laptop",
                "price": 50000000,
                "stock": -5,
                "category_id": self.category.id
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )
        
    def test_create_product_with_invalid_category(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.post(
            reverse("products"),
            {
                "name": "Laptop",
                "description": "Gaming laptop",
                "price": 50000000,
                "stock": 5,
                "category_id": 9999
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )
        
    def test_create_product_without_description(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.post(
            reverse("products"),
            {
                "name": "Laptop",
                "price": 50000000,
                "stock": 5,
                "category_id": self.category.id
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )
        
        
    def test_update_product_successful(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.patch(
            reverse(
                "product-detail",
                kwargs={"pk": self.product.id}
            ),
            {
                "name": "Updated Shoes",
                "price": 75000,
                "stock": 20
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.name,
            "Updated Shoes"
        )

        self.assertEqual(
            self.product.price,
            75000
        )

        self.assertEqual(
            self.product.stock,
            20
        )
        
    def test_update_product_by_user(self):
        self.client.force_authenticate(
            user=self.user
        )

        response = self.client.patch(
            reverse(
                "product-detail",
                kwargs={"pk": self.product.id}
            ),
            {
                "name": "Updated Shoes"
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.name,
            "Nike Shoes"
        )
        
    def test_update_product_unauthorized(self):
        response = self.client.patch(
            reverse(
                "product-detail",
                kwargs={"pk": self.product.id}
            ),
            {
                "name": "Updated Shoes"
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )   
        
    def test_update_product_with_invalid_name(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.patch(
            reverse(
                "product-detail",
                kwargs={"pk": self.product.id}
            ),
            {
                "name": "A"
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.name,
            "Nike Shoes"
        )

    def test_update_product_with_invalid_price(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.patch(
            reverse(
                "product-detail",
                kwargs={"pk": self.product.id}
            ),
            {
                "price": 0
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.price,
            55000
        )

    def test_update_product_with_negative_price(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.patch(
            reverse(
                "product-detail",
                kwargs={"pk": self.product.id}
            ),
            {
                "price": -5000
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.price,
            55000
        )

    def test_update_product_with_negative_stock(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.patch(
            reverse(
                "product-detail",
                kwargs={"pk": self.product.id}
            ),
            {
                "stock": -5
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.stock,
            10
        )

    def test_update_product_with_invalid_category(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.patch(
            reverse(
                "product-detail",
                kwargs={"pk": self.product.id}
            ),
            {
                "category_id": 9999
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.product.refresh_from_db()

        self.assertEqual(
            self.product.category,
            self.category
        )
        
        
    def test_delete_product_successful(self):
        self.client.force_authenticate(
            user=self.admin
        )

        response = self.client.delete(
            reverse(
                "product-detail",
                kwargs={"pk": self.product.id}
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT
        )

        self.assertFalse(
            Product.objects.filter(
                id=self.product.id
            ).exists()
        )

    def test_delete_product_by_user(self):
        self.client.force_authenticate(
            user=self.user
        )

        response = self.client.delete(
            reverse(
                "product-detail",
                kwargs={"pk": self.product.id}
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

        self.assertTrue(
            Product.objects.filter(
                id=self.product.id
            ).exists()
        )

    def test_delete_product_unauthorized(self):
        response = self.client.delete(
            reverse(
                "product-detail",
                kwargs={"pk": self.product.id}
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )
    
        
class ProductImageAPITestCase(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@test.com",
            password="Admin12345",
            phone_number="09123456789",
            is_staff=True
        )

        self.user = User.objects.create_user(
            email="user@test.com",
            password="User12345",
            phone_number="09987654321"
        )

        self.category = Category.objects.create(
            category_name="Shoes"
        )

        self.product = Product.objects.create(
            name="Nike Shoes",
            description="Running shoes",
            price=55000,
            stock=10,
            category=self.category
        )

    def test_upload_product_image_successful(self):
        self.client.force_authenticate(
            user=self.admin
        )

        image_file = BytesIO()
        image = Image.new(
            "RGB",
            (100, 100),
            "red"
        )
        image.save(
            image_file,
            format="JPEG"
        )

        image_file.seek(0)
        uploaded_image = SimpleUploadedFile(
            "test.jpg",
            image_file.read(),
            content_type="image/jpeg"
        )

        response = self.client.post(
            reverse("product-images"),
            {
                "product": self.product.id,
                "image": uploaded_image,
                "is_primary": True
            },
            format="multipart"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )
        
        self.assertEqual(
            ProductImage.objects.count(),
            1
        )

        product_image = ProductImage.objects.first()

        self.assertEqual(
            product_image.product,
            self.product
        )

        self.assertTrue(
            product_image.is_primary
        )
        
    def test_upload_product_image_unauthorized(self):
        image_file = BytesIO()

        image = Image.new(
            "RGB",
            (100, 100),
            "red"
        )

        image.save(
            image_file,
            format="JPEG"
        )

        image_file.seek(0)

        uploaded_image = SimpleUploadedFile(
            "test.jpg",
            image_file.read(),
            content_type="image/jpeg"
        )

        response = self.client.post(
            reverse("product-images"),
            {
                "product": self.product.id,
                "image": uploaded_image,
                "is_primary": True
            },
            format="multipart"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )
        
    def test_upload_product_image_by_user(self):
        self.client.force_authenticate(
            user=self.user
        )

        image_file = BytesIO()

        image = Image.new(
            "RGB",
            (100, 100),
            "red"
        )

        image.save(
            image_file,
            format="JPEG"
        )

        image_file.seek(0)

        uploaded_image = SimpleUploadedFile(
            "test.jpg",
            image_file.read(),
            content_type="image/jpeg"
        )

        response = self.client.post(
            reverse("product-images"),
            {
                "product": self.product.id,
                "image": uploaded_image,
                "is_primary": True
            },
            format="multipart"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )
        
    def test_upload_product_image_with_invalid_product(self):
        self.client.force_authenticate(
            user=self.admin
        )

        image_file = BytesIO()

        image = Image.new(
            "RGB",
            (100, 100),
            "red"
        )

        image.save(
            image_file,
            format="JPEG"
        )

        image_file.seek(0)

        uploaded_image = SimpleUploadedFile(
            "test.jpg",
            image_file.read(),
            content_type="image/jpeg"
        )

        response = self.client.post(
            reverse("product-images"),
            {
                "product": 9999,
                "image": uploaded_image,
                "is_primary": True
            },
            format="multipart"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )
        
    def test_upload_second_primary_image(self):
        self.client.force_authenticate(
            user=self.admin
        )

        image_file = BytesIO()

        image = Image.new(
            "RGB",
            (100, 100),
            "red"
        )

        image.save(
            image_file,
            format="JPEG"
        )

        image_file.seek(0)

        uploaded_image = SimpleUploadedFile(
            "first.jpg",
            image_file.read(),
            content_type="image/jpeg"
        )

        response = self.client.post(
            reverse("product-images"),
            {
                "product": self.product.id,
                "image": uploaded_image,
                "is_primary": True
            },
            format="multipart"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        image_file = BytesIO()

        image = Image.new(
            "RGB",
            (100, 100),
            "blue"
        )

        image.save(
            image_file,
            format="JPEG"
        )

        image_file.seek(0)

        uploaded_image = SimpleUploadedFile(
            "second.jpg",
            image_file.read(),
            content_type="image/jpeg"
        )

        response2 = self.client.post(
            reverse("product-images"),
            {
                "product": self.product.id,
                "image": uploaded_image,
                "is_primary": True
            },
            format="multipart"
        )

        self.assertEqual(
            response2.status_code,
            status.HTTP_400_BAD_REQUEST
        )
        
        
    def test_product_image_list(self):
        response = self.client.get(
            reverse("product-images")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )
          
    def test_product_image_detail(self):
        product_image = ProductImage.objects.create(
            product=self.product,
            image="products/images/test.jpg",
            is_primary=True
        )

        response = self.client.get(
            reverse(
                "product-images-detail",
                kwargs={"pk": product_image.id}
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.assertEqual(
            response.data["id"],
            product_image.id
        )

        self.assertEqual(
            response.data["product"],
            self.product.id
        )

        self.assertTrue(
            response.data["is_primary"]
        )
        
        
    def test_delete_product_image_successful(self):
        self.client.force_authenticate(
            user=self.admin
        )

        product_image = ProductImage.objects.create(
            product=self.product,
            image="products/images/test.jpg",
            is_primary=True
        )

        response = self.client.delete(
            reverse(
                "product-images-detail",
                kwargs={"pk": product_image.id}
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT
        )

        self.assertFalse(
            ProductImage.objects.filter(
                id=product_image.id
            ).exists()
        )
         
    def test_delete_product_image_by_user(self):
        self.client.force_authenticate(
            user=self.user
        )

        product_image = ProductImage.objects.create(
            product=self.product,
            image="products/images/test.jpg",
            is_primary=True
        )

        response = self.client.delete(
            reverse(
                "product-images-detail",
                kwargs={"pk": product_image.id}
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

        self.assertTrue(
            ProductImage.objects.filter(
                id=product_image.id
            ).exists()
        )

    def test_delete_product_image_unauthorized(self):
        product_image = ProductImage.objects.create(
            product=self.product,
            image="products/images/test.jpg",
            is_primary=True
        )

        response = self.client.delete(
            reverse(
                "product-images-detail",
                kwargs={"pk": product_image.id}
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )
        
        
    def test_update_product_image_successful(self):
        self.client.force_authenticate(
            user=self.admin
        )

        product_image = ProductImage.objects.create(
            product=self.product,
            image="products/images/test.jpg",
            is_primary=False
        )

        response = self.client.patch(
            reverse(
                "product-images-detail",
                kwargs={"pk": product_image.id}
            ),
            {
                "is_primary": True
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        product_image.refresh_from_db()

        self.assertTrue(
            product_image.is_primary
        )
        
    def test_update_product_image_to_primary_when_primary_exists(self):
        self.client.force_authenticate(
            user=self.admin
        )

        primary_image = ProductImage.objects.create(
            product=self.product,
            image="products/images/primary.jpg",
            is_primary=True
        )

        second_image = ProductImage.objects.create(
            product=self.product,
            image="products/images/second.jpg",
            is_primary=False
        )

        response = self.client.patch(
            reverse(
                "product-images-detail",
                kwargs={"pk": second_image.id}
            ),
            {
                "is_primary": True
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        second_image.refresh_from_db()

        self.assertFalse(
            second_image.is_primary
        )

        primary_image.refresh_from_db()

        self.assertTrue(
            primary_image.is_primary
        )
        
    def test_update_product_image_by_user(self):
        self.client.force_authenticate(
            user=self.user
        )

        product_image = ProductImage.objects.create(
            product=self.product,
            image="products/images/test.jpg",
            is_primary=False
        )

        response = self.client.patch(
            reverse(
                "product-images-detail",
                kwargs={"pk": product_image.id}
            ),
            {
                "is_primary": True
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

        product_image.refresh_from_db()

        self.assertFalse(
            product_image.is_primary
        )
        
    def test_update_product_image_unauthorized(self):
        product_image = ProductImage.objects.create(
            product=self.product,
            image="products/images/test.jpg",
            is_primary=False
        )

        response = self.client.patch(
            reverse(
                "product-images-detail",
                kwargs={"pk": product_image.id}
            ),
            {
                "is_primary": True
            }
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

        product_image.refresh_from_db()

        self.assertFalse(
            product_image.is_primary
        )
        
class ProductPermissionTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="user@test.com",
            password="TestPassword123!",
            phone_number="09120000001",
        )

        self.admin = User.objects.create_user(
            email="admin@test.com",
            password="TestPassword123!",
            phone_number="09120000002",
            is_staff=True,
        )

        self.category = Category.objects.create(
            category_name="Electronics"
        )

        self.product = Product.objects.create(
            name="Laptop",
            description="Test laptop",
            price=1000,
            stock=5,
            category=self.category,
        )

        self.products_url = reverse("products")
        self.product_detail_url = reverse(
            "product-detail",
            kwargs={"pk": self.product.pk},
        )

    def test_anonymous_user_can_list_products(self):
        response = self.client.get(self.products_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_anonymous_user_cannot_create_product(self):
        response = self.client.post(
            self.products_url,
            {
                "name": "New Product",
                "description": "Test",
                "price": 100,
                "stock": 10,
                "category": self.category.pk,
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_normal_user_cannot_create_product(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            self.products_url,
            {
                "name": "New Product",
                "description": "Test",
                "price": 100,
                "stock": 10,
                "category": self.category.pk,
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_admin_can_create_product(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.products_url,
            {
                "name": "New Product",
                "description": "Test",
                "price": 100,
                "stock": 10,
                "category_id": self.category.pk,
            },
        )
        print(response.data)
        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

    def test_normal_user_cannot_update_product(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            self.product_detail_url,
            {"price": 1},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_admin_can_update_product(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.product_detail_url,
            {"price": 1500},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.product.refresh_from_db()
        self.assertEqual(self.product.price, 1500)

    def test_normal_user_cannot_delete_product(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.delete(self.product_detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_admin_can_delete_product(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.delete(self.product_detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )
        
class ProductPerformanceTests(TestCase):  
    def setUp(self):
        self.client = APIClient()
        self.category = Category.objects.create(
            category_name="Electronics"
        )

        Product.objects.create(
            name="Product 1",
            description="Performance test product",
            price=100,
            stock=10,
            category=self.category,
            is_active=True,
        )

    def test_product_list_query_count(self):
        url = reverse("products")

        # Measure queries with 1 product
        with CaptureQueriesContext(connection) as small_queries:
            response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        small_count = len(small_queries)
        Product.objects.bulk_create([
            Product(
                name=f"Extra Product {i}",
                description="Performance test product",
                price=100,
                stock=10,
                category=self.category,
                is_active=True,
            )
            for i in range(49)
        ])

        # Measure queries with 50 products
        with CaptureQueriesContext(connection) as large_queries:
            response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        large_count = len(large_queries)

        self.assertEqual(
            small_count,
            large_count,
            f"Query count increased: {small_count} -> {large_count}"
        )