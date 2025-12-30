from rest_framework import serializers
from .models import User, Driver, Category, Restaurant, Meal, Rating, OfferCode, Order
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            'pk', 'email', 'username', 'first_name', 'last_name','is_driver',
             'phone_num', 'slug', 'password'
        ]
        extra_kwargs = {
            'password': {'write_only': True}
        }

    def create(self, validated_data):
        if User.objects.filter(email=validated_data['email']).exists():
            raise serializers.ValidationError({'ERROR': 'Email already exists'})
        account = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password']
        )
        return account

class DriverSerializer(serializers.ModelSerializer):
    class Meta:
        model = Driver
        fields = ['pk','phone_num', 'id_front', 'id_back', 'vehicles_img','driver_accepted']  # Exclude 'user'

    def create(self, validated_data):
        request = self.context.get('request')
        user = request.user
        driver = Driver.objects.create(user=user, **validated_data)
        return driver



class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['pk', 'name', 'logo']

class RatingSerializer(serializers.ModelSerializer):
    user = UserSerializer()
    class Meta:
        model = Rating
        fields = ['id', 'user', 'meal', 'restaurant', 'rating', 'comment', 'created_at']
        read_only_fields = ['id', 'user', 'created_at']

class RestaurantSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True, many=True)

    class Meta:
        model = Restaurant
        fields = ['pk', 'name', 'logo', 'category', 'slug','location']

class MealSerializer(serializers.ModelSerializer):
    restaurant = RestaurantSerializer(read_only=True)
    category = CategorySerializer(read_only=True, many=True)
    meal_ratings = RatingSerializer(many=True, read_only=True)  # Include ratings

    class Meta:
        model = Meal
        fields = ['pk', 'name', 'photo', 'restaurant', 'desc', 'price', 'img1', 'img2', 'img3', 'category', 'slug', 'meal_ratings']




class OfferCodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = OfferCode
        fields = ['pk', 'code', 'usage_times']

class OrderSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    driver = DriverSerializer(read_only=True)

    class Meta:
        model = Order
        fields = [
            'pk', 'code', 'user', 'driver', 'address', 'status',
            'offer_code', 'description', 'created_at'
        ]

class MyTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['slug'] = user.slug  # Assuming `slug` is the attribute you want to include
        return token
