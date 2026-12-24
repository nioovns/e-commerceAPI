from rest_framework import generics
from .serializers import ProductSerializer, CategorySerializer, ProductImageSerializer, ProductImageUploadSerializer
from users.permissions import IsAdminOrReadOnly
from .models import Product, Category, ProductImage
from rest_framework.parsers import MultiPartParser, FormParser
from drf_spectacular.utils import extend_schema
from rest_framework.filters import SearchFilter, OrderingFilter
from django_filters.rest_framework import DjangoFilterBackend


class ProductView(generics.ListCreateAPIView):
    queryset = (
        Product.objects
        .select_related("category")
        .prefetch_related("images")
        .order_by("id")
    )
    serializer_class = ProductSerializer
    permission_classes = [IsAdminOrReadOnly]

    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter,
    ]

    filterset_fields = ["category"]
    search_fields = ["name", "description"]
    ordering_fields = ["price", "created_at"]
    ordering = ["-created_at"]
    
          
class ProductDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = (
        Product.objects
        .select_related("category")
        .prefetch_related("images")
    )
    serializer_class = ProductSerializer
    permission_classes = [IsAdminOrReadOnly]
    
class CategoryView(generics.ListCreateAPIView):
    queryset = Category.objects.all().order_by("id")
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]

class CategoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]   
     
     
@extend_schema(
    request=ProductImageUploadSerializer
)
class ProductImageView(generics.ListCreateAPIView):
    queryset = ProductImage.objects.all().order_by("id")
    serializer_class = ProductImageSerializer
    permission_classes = [IsAdminOrReadOnly]
    parser_classes = [MultiPartParser, FormParser]
    
    
class ProductImageDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = ProductImage.objects.all()
    serializer_class = ProductImageSerializer
    permission_classes = [IsAdminOrReadOnly]