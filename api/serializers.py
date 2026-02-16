from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import AgencyProfile, Booking, Bus, Notification, Route, Ticket, Trip

# Serializer pour l'utilisateur, avec les champs id, username, email, first_name, last_name et role
User = get_user_model()

# Serializer pour l'enregistrement d'un nouvel utilisateur, avec un champ de mot de passe en écriture seule et une validation pour s'assurer que le mot de passe a au moins 8 caractères
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role']

# Serializer pour l'enregistrement d'un nouvel utilisateur, avec un champ de mot de passe en écriture seule et une validation pour s'assurer que le mot de passe a au moins 8 caractères
class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password', 'first_name', 'last_name']

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.role = getattr(User, 'ROLE_CLIENT', 'CLIENT')
        user.save()
        return user


class AgencyProfileSerializer(serializers.ModelSerializer):
    created_by = UserSerializer(read_only=True)
    clients = serializers.PrimaryKeyRelatedField(many=True, queryset=User.objects.all(), required=False)

    class Meta:
        model = AgencyProfile
        fields = ['id', 'created_by', 'clients', 'name', 'phone', 'address', 'is_verified', 'created_at']
        read_only_fields = ['created_by', 'is_verified', 'created_at']

    def validate_clients(self, value):
        for user in value:
            if getattr(user, 'role', None) != getattr(User, 'ROLE_CLIENT', 'CLIENT') and not (user.is_staff or user.is_superuser):
                raise serializers.ValidationError("Tous les clients d'une agence doivent avoir le rôle CLIENT.")
        return value


class RouteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Route
        fields = ['id', 'agency', 'origin', 'destination', 'distance_km', 'is_active']


class BusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Bus
        fields = ['id', 'agency', 'name', 'plate_number', 'seat_count']


class TripSerializer(serializers.ModelSerializer):
    class Meta:
        model = Trip
        fields = [
            'id',
            'route',
            'bus',
            'departure_time',
            'arrival_time',
            'price',
            'seats_total',
            'seats_available',
            'created_at',
        ]
        read_only_fields = ['created_at']


class BookingSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = Booking
        fields = [
            'id',
            'user',
            'trip',
            'seats_count',
            'seat_numbers',
            'status',
            'total_price',
            'created_at',
        ]
        read_only_fields = ['status', 'total_price', 'created_at']

    def validate(self, attrs):
        trip = attrs.get('trip')
        # On vérifie que le nombre de sièges demandés est disponible pour le trajet sélectionné. 
        # Si le nombre de sièges demandés dépasse le nombre de sièges disponibles, une ValidationError est levée avec un message d'erreur approprié.
        seats_count = attrs.get('seats_count', 1)
        if trip and seats_count > trip.seats_available:
            raise serializers.ValidationError("Pas assez de places disponibles pour ce trajet.")
        return attrs


class TicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = ['id', 'booking', 'ticket_number', 'qr_code_data', 'issued_at']
        read_only_fields = ['ticket_number', 'qr_code_data', 'issued_at']


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ['id', 'user', 'booking', 'channel', 'message', 'scheduled_for', 'sent_at']
        read_only_fields = ['sent_at']
