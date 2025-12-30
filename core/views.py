from .serializers import *
from .models import *
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework import status, filters, renderers
from rest_framework.views import APIView
from rest_framework import mixins, generics, viewsets
from rest_framework.authentication import BasicAuthentication, TokenAuthentication
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.shortcuts import get_object_or_404,get_list_or_404

from django.contrib.auth import authenticate, login, logout
from rest_framework_simplejwt.views import TokenObtainPairView
from django.db import transaction
# Create your views here.






class CustomTokenObtainPairView(TokenObtainPairView):
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Retrieve user from validated data
        user = serializer.validated_data.get('user')
        if user:
            # Check if the user is already logged in
            if user.is_log:
                return Response({"error": "User already logged in on another device."}, status=status.HTTP_403_FORBIDDEN)

            # Login the user
            login(request, user)
            user.is_log = True
            user.save()

        # Continue with token generation
        return super().post(request, *args, **kwargs)


@api_view(['GET', 'POST'])
def create_auth(request):
    if request.method == 'GET':
        users = User.objects.all()
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    elif request.method == 'POST':
        serializer = UserSerializer(data=request.data)
        if serializer.is_valid():
            account = serializer.save()
            return Response({
                'message': 'Account created successfully',
                'username': account.username,
                'email': account.email
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



class DriverViewSet(viewsets.ModelViewSet):
    queryset = Driver.objects.all()
    serializer_class = DriverSerializer



@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def driver_list_create(request):
    if request.method == 'GET':
        drivers = Driver.objects.all()
        serializer = DriverSerializer(drivers, many=True)
        return Response(serializer.data)

    elif request.method == 'POST':

        serializer = DriverSerializer(data=request.data, context={'request': request})

        if serializer.is_valid():
            serializer.save()  # 'user' is now automatically handled

            return Response(serializer.data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)





@api_view(['GET'])
@permission_classes([IsAuthenticated])
def check_driver(request):
    if request.method == 'GET':
        user = request.user
        driver_exists = Driver.objects.filter(user=user).exists()

        # If `driver_exists` is a boolean, it should not be serialized directly
        if driver_exists:
            driver = Driver.objects.get(user=user)
            return Response({'accepted': driver.driver_accepted}, status=status.HTTP_200_OK)
        else:
            return Response(status=status.HTTP_404_NOT_FOUND)




class GetRestaurants(viewsets.ReadOnlyModelViewSet):
    queryset = Restaurant.objects.all()
    serializer_class = RestaurantSerializer
    lookup_field = 'name'


class GetMeals(viewsets.ReadOnlyModelViewSet):
    queryset = Meal.objects.all()
    serializer_class = MealSerializer
    lookup_field = 'name'


class GetCategories(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    lookup_field = 'name'


class FilterRestaurantsByCategory(viewsets.ReadOnlyModelViewSet):
    queryset = Restaurant.objects.all()
    serializer_class = RestaurantSerializer
    lookup_field = 'category'


class FilterMealsByCategory(viewsets.ReadOnlyModelViewSet):
    queryset = Meal.objects.all()
    serializer_class = MealSerializer
    lookup_field = 'category'




class GetRestautantMeals(viewsets.ReadOnlyModelViewSet):
    queryset = Meal.objects.all()
    serializer_class = MealSerializer
    lookup_field = 'slug'

    def get_queryset(self):
        queryset = super().get_queryset()
        restaurant_slug = self.kwargs.get('restaurant_slug')
        if restaurant_slug:
            queryset = queryset.filter(restaurant__slug=restaurant_slug)
        return queryset





from django.views.decorators.csrf import csrf_exempt



@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
@csrf_exempt

def create_order_offer(request, meal_slug, offer_code):
    if request.method == 'POST':
        meal = get_object_or_404(Meal, slug=meal_slug)
        serializer = OrderSerializer(data=request.data)

        if serializer.is_valid():
            if offer_code:
                code_obj = OfferCode.objects.filter(code=offer_code).first()
                if code_obj:
                    if code_obj.usage_times == 1:
                        code_obj.delete()  # Save the usage count decrement

                    elif code_obj.usage_times == 0:
                        code_obj.delete()  # Delete only after saving the order
                        return Response({'error': 'Invalid Offer Code'}, status=status.HTTP_400_BAD_REQUEST)
                    else:
                        code_obj.usage_times -= 1

                    total_price = meal.price * code_obj.offer_value
                    serializer.save(meal=meal, user=request.user, total_price=total_price)
                    return Response(serializer.data, status=status.HTTP_201_CREATED)

                return Response({'error': 'Invalid code'}, status=status.HTTP_400_BAD_REQUEST)
            else:

                serializer.save(meal=meal, user=request.user,total_price=meal.price)
                return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    return Response({'error': 'Invalid request method'}, status=status.HTTP_405_METHOD_NOT_ALLOWED)




# core/views.py

from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from .models import Meal, Restaurant, Rating
from .serializers import RatingSerializer


class RatingViewSet(viewsets.ModelViewSet):
    queryset = Rating.objects.all()
    serializer_class = RatingSerializer

    def create(self, request, *args, **kwargs):
        data = request.data
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)

        # Add user to the serializer's validated data
        validated_data = serializer.validated_data.copy()
        validated_data['user'] = request.user

        # Save the instance
        serializer.save(user=request.user)
        self.perform_create(serializer)

        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

class MealViewSet(viewsets.ModelViewSet):
    queryset = Meal.objects.all()
    serializer_class = MealSerializer
    permission_classes = [permissions.AllowAny]

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        data = serializer.data
        data['average_rating'] = instance.meal_ratings.aggregate(models.Avg('rating'))['rating__avg']
        return Response(data)

class RestaurantViewSet(viewsets.ModelViewSet):
    queryset = Restaurant.objects.all()
    serializer_class = RestaurantSerializer
    permission_classes = [permissions.AllowAny]

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        data = serializer.data
        data['average_rating'] = instance.restaurant_ratings.aggregate(models.Avg('rating'))['rating__avg']
        return Response(data)





class RatingViewSetSee(viewsets.ModelViewSet):
    queryset = Rating.objects.all()
    serializer_class = RatingSerializer


    def create(self, request, *args, **kwargs):
        data = request.data
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)

        # Add user to the serializer's validated data
        validated_data = serializer.validated_data.copy()
        validated_data['user'] = request.user

        # Save the instance
        serializer.save(user=request.user)
        self.perform_create(serializer)

        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def order_create(request, meal_slug):
    if request.method == 'POST':
        meal = get_object_or_404(Meal, slug=meal_slug)

        # Prepare the data for the serializer
        data = {
              # Pass the ID of the meal
            'quantity': request.data.get('quantity'),
            'note': request.data.get('note') or 'none',
            'total_price': meal.price
        }

        serializer = OrderSerializer(data=data)

        if serializer.is_valid():
            # Manually set the user
            order = serializer.save(user=request.user,meal=meal,total_price=meal.price)
            return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    return Response({'error': 'Invalid request method'}, status=status.HTTP_405_METHOD_NOT_ALLOWED)




@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_driver_orders(request):
    user = request.user
    order = get_list_or_404(Order,driver__user=user)
    serializer = OrderSerializer(order,many=True)
    return Response(serializer.data,status=status.HTTP_200_OK)












########################################
class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all()  # Adjust the queryset as needed
    serializer_class = OrderSerializer

    def create(self, request, *args, **kwargs):
        meal_slugs = request.data.get('meal', [])
        meals = Meal.objects.filter(slug__in=meal_slugs)
        mealsat = get_object_or_404(Meal,slug=meal_slugs)
        if not meals.exists():
            return Response({'error': 'Invalid meal slugs'}, status=status.HTTP_400_BAD_REQUEST)

        # Prepare the data for the serializer
        data = {
            'quantity': request.data.get('quantity'),
            'note': request.data.get('note') or 'none',
            'total_price': request.data.get('total_price')
        }

        print("Data being validated:", data)  # Debug line

        serializer = self.get_serializer(data=data)

        if serializer.is_valid():
            order = serializer.save(total_price=data['total_price'])
            order.meal.set(mealsat)  # Add multiple meals to the order
            return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)
        print(meal_slugs)
        print("Serializer errors:", serializer.errors)  # Debug line
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)










@api_view(['POST'])
def order_create_second(request):
    if request.method == 'POST':
        meal_slugs = request.data.get('meal', [])
        meals = Meal.objects.filter(slug__in=meal_slugs)
        mealses = get_object_or_404(Meal,slug=meal_slugs)


        if not meals.exists():
            return Response({'error': 'Invalid meal slugs'}, status=status.HTTP_400_BAD_REQUEST)

        # Prepare the data for the serializer
        data = {
            'quantity': request.data.get('quantity'),
            'note': request.data.get('note') or 'none',
            'total_price': request.data.get('total_price')
        }

        print("Data being validated:", data)  # Debug line

        serializer = OrderSerializer(data=data)

        if serializer.is_valid():
            order = serializer.save(total_price=data['total_price'])
            order.meal.set(meals)  # Use the queryset to add multiple meals to the order
            return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)

        print(mealses)
        print("Serializer errors:", serializer.errors)  # Debug line
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
