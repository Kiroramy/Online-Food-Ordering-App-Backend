from django.urls import path,include
from .views import *
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
router = DefaultRouter()
router.register('meals',GetMeals)
router.register('categories',GetCategories)
router.register('restaurants',GetRestaurants)
router.register('restaurantss', RestaurantViewSet,basename='notrest')
router.register('drivers', DriverViewSet)
router.register('mealss', MealViewSet,basename='notmeals')
router.register('ratings', RatingViewSet)
router.register('seeratings', RatingViewSetSee,basename='seerates')

router.register('orders', OrderViewSet)

urlpatterns = [
    path('order/', order_create_second),

    path('register/',create_auth),
    path('',include(router.urls)),
    path('drivers/', driver_list_create, name='driver-list-create'),
    path('check-driver/', check_driver, name='driver-list-check'),
    path('driver-orders/', get_driver_orders, name='driver-list-order'),

    path('order/<slug:meal_slug>/<slug:offer_code>/', create_order_offer ,name='order_offer'),
    path('order/<slug:meal_slug>/', order_create ,name='order'),
    path('restaurant/<slug:restaurant_slug>/', GetRestautantMeals.as_view({'get': 'list'}), name='meals-by-restaurant'),
    path('api/token/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]