from django.contrib.auth import get_user_model
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError

from .models import AgencyProfile, Booking, Bus, Notification, Route, Ticket, Trip
from .permissions import IsAgencyOrAdminOrReadOnly, IsOwnerOrAdmin
from .serializers import (
	AgencyProfileSerializer,
	BookingSerializer,
	BusSerializer,
	NotificationSerializer,
	RegisterSerializer,
	RouteSerializer,
	TicketSerializer,
	TripSerializer,
	UserSerializer,
)

User = get_user_model()

# La vue RegisterView permet aux utilisateurs de s'inscrire en créant un nouvel utilisateur avec les données fournies dans la requête POST. Elle utilise le serializer RegisterSerializer pour valider les données d'entrée et créer l'utilisateur, puis retourne les données de l'utilisateur créé avec le serializer UserSerializer. Cette vue est accessible à tous les utilisateurs, même ceux qui ne sont pas authentifiés, grâce à la permission AllowAny.
class RegisterView(APIView):
	permission_classes = [AllowAny]

	def post(self, request):
		serializer = RegisterSerializer(data=request.data)
		serializer.is_valid(raise_exception=True)
		user = serializer.save()
		return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class AgencyProfileViewSet(viewsets.ModelViewSet):
	queryset = AgencyProfile.objects.select_related('created_by').prefetch_related('clients').all()
	serializer_class = AgencyProfileSerializer
	permission_classes = [IsAgencyOrAdminOrReadOnly]

	def perform_create(self, serializer):
		# Règle métier: seule un utilisateur avec le rôle CLIENT peut créer une agence.
		# Les admins/staff/superusers ne peuvent pas créer d'agence via l'API.
		if (
			getattr(self.request.user, 'role', None) != getattr(User, 'ROLE_CLIENT', 'CLIENT')
			or self.request.user.is_staff
			or self.request.user.is_superuser
		):
			raise ValidationError("Seuls les clients peuvent créer une agence.")
		agency = serializer.save(created_by=self.request.user)
		agency.clients.add(self.request.user)


class RouteViewSet(viewsets.ModelViewSet):
	queryset = Route.objects.select_related('agency').all()
	serializer_class = RouteSerializer
	permission_classes = [IsAgencyOrAdminOrReadOnly]

	def perform_create(self, serializer):
		agency = serializer.validated_data.get('agency')
		if agency.created_by != self.request.user and not (self.request.user.is_staff or self.request.user.is_superuser):
			raise ValidationError("Vous ne pouvez créer des routes que pour vos agences.")
		serializer.save()


class BusViewSet(viewsets.ModelViewSet):
	queryset = Bus.objects.select_related('agency').all()
	serializer_class = BusSerializer
	permission_classes = [IsAgencyOrAdminOrReadOnly]

	def perform_create(self, serializer):
		agency = serializer.validated_data.get('agency')
		if agency.created_by != self.request.user and not (self.request.user.is_staff or self.request.user.is_superuser):
			raise ValidationError("Vous ne pouvez créer des bus que pour vos agences.")
		serializer.save()


class TripViewSet(viewsets.ModelViewSet):
	queryset = Trip.objects.select_related('route', 'bus', 'route__agency').all()
	serializer_class = TripSerializer
	permission_classes = [IsAgencyOrAdminOrReadOnly]

	def perform_create(self, serializer):
		route = serializer.validated_data.get('route')
		bus = serializer.validated_data.get('bus')
		if route.agency.created_by != self.request.user and not (self.request.user.is_staff or self.request.user.is_superuser):
			raise ValidationError("Vous ne pouvez créer des trajets que pour vos agences.")
		if bus.agency != route.agency:
			raise ValidationError('Bus and route must belong to the same agency.')
		serializer.save()


class BookingViewSet(viewsets.ModelViewSet):
	serializer_class = BookingSerializer
	permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

	def get_queryset(self):
		queryset = Booking.objects.select_related('user', 'trip', 'trip__route').all()
		if self.request.user.is_staff:
			return queryset
		return queryset.filter(user=self.request.user)

	def perform_create(self, serializer):
		serializer.save(user=self.request.user)

	@action(detail=True, methods=['post'])
	def confirm(self, request, pk=None):
		booking = self.get_object()
		if booking.status == Booking.STATUS_CONFIRMED:
			return Response({'detail': 'Booking already confirmed.'}, status=status.HTTP_200_OK)
		if booking.status == Booking.STATUS_CANCELED:
			return Response({'detail': 'Canceled booking cannot be confirmed.'}, status=status.HTTP_400_BAD_REQUEST)
		trip = booking.trip
		if booking.seats_count > trip.seats_available:
			return Response({'detail': 'Not enough seats available.'}, status=status.HTTP_400_BAD_REQUEST)
		trip.seats_available -= booking.seats_count
		trip.save()
		booking.status = Booking.STATUS_CONFIRMED
		booking.save()
		Ticket.objects.get_or_create(booking=booking)
		return Response(BookingSerializer(booking).data)

	@action(detail=True, methods=['post'])
	def cancel(self, request, pk=None):
		booking = self.get_object()
		if booking.status == Booking.STATUS_CANCELED:
			return Response({'detail': 'Booking already canceled.'}, status=status.HTTP_200_OK)
		if booking.status == Booking.STATUS_CONFIRMED:
			trip = booking.trip
			trip.seats_available += booking.seats_count
			trip.save()
		booking.status = Booking.STATUS_CANCELED
		booking.save()
		return Response(BookingSerializer(booking).data)


class TicketViewSet(viewsets.ReadOnlyModelViewSet):
	serializer_class = TicketSerializer
	permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

	def get_queryset(self):
		queryset = Ticket.objects.select_related('booking', 'booking__user').all()
		if self.request.user.is_staff:
			return queryset
		return queryset.filter(booking__user=self.request.user)


class NotificationViewSet(viewsets.ModelViewSet):
	serializer_class = NotificationSerializer
	permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

	def get_queryset(self):
		queryset = Notification.objects.select_related('user', 'booking').all()
		if self.request.user.is_staff:
			return queryset
		return queryset.filter(user=self.request.user)

	def perform_create(self, serializer):
		serializer.save(user=self.request.user)
