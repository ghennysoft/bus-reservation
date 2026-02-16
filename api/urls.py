from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import (
    AgencyProfileViewSet,
    BookingViewSet,
    BusViewSet,
    NotificationViewSet,
    RegisterView,
    RouteViewSet,
    TicketViewSet,
    TripViewSet,
)

router = DefaultRouter()
router.register('agencies', AgencyProfileViewSet)
router.register('routes', RouteViewSet)
router.register('buses', BusViewSet)
router.register('trips', TripViewSet)
router.register('bookings', BookingViewSet, basename='bookings')
router.register('tickets', TicketViewSet, basename='tickets')
router.register('notifications', NotificationViewSet, basename='notifications')

urlpatterns = [
    path('', include(router.urls)),
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]
