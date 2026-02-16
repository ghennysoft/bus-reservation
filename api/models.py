import uuid

from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models


# l'utilisateur peut être un client ou un admin
class User(AbstractUser):
	ROLE_CLIENT = 'CLIENT'
	ROLE_ADMIN = 'ADMIN'

	# les rôles possibles pour un utilisateur, avec une valeur par défaut de CLIENT
	ROLE_CHOICES = [
		(ROLE_CLIENT, 'Client'),
		(ROLE_ADMIN, 'Admin'),
	]

	role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_CLIENT)

	def __str__(self) -> str:
		return f"{self.username} ({self.role})"



# Agence créée par un client. Une agence peut avoir plusieurs clients,
# et un client peut appartenir à plusieurs agences.
class AgencyProfile(models.Model):
	created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_agencies')
	clients = models.ManyToManyField(User, related_name='agencies', blank=True)
	name = models.CharField(max_length=150)
	phone = models.CharField(max_length=30)
	address = models.CharField(max_length=255, blank=True)

	# un champ pour indiquer si l'agence est vérifiée par un admin, par exemple après vérification de ses documents
	is_verified = models.BooleanField(default=False)
	created_at = models.DateTimeField(auto_now_add=True)

	def clean(self) -> None:
		if self.created_by and self.created_by.role != User.ROLE_CLIENT:
			raise ValidationError("L'agence doit être créée par un client (rôle CLIENT).")

	def save(self, *args, **kwargs):
		self.full_clean()
		return super().save(*args, **kwargs)

	def __str__(self) -> str:
		return self.name


# Trajet proposé par une agence, avec une origine, une destination et une distance
class Route(models.Model):
	agency = models.ForeignKey(AgencyProfile, on_delete=models.CASCADE, related_name='routes')
	origin = models.CharField(max_length=120)
	destination = models.CharField(max_length=120)
	distance_km = models.PositiveIntegerField(null=True, blank=True)
	is_active = models.BooleanField(default=True)

	def __str__(self) -> str:
		return f"{self.origin} -> {self.destination}"



# Bus appartenant à une agence, avec un nom, un numéro de plaque et un nombre de sièges
class Bus(models.Model):
	agency = models.ForeignKey(AgencyProfile, on_delete=models.CASCADE, related_name='buses')
	name = models.CharField(max_length=80)
	plate_number = models.CharField(max_length=30, unique=True)

	# nombre de sièges total du bus, utilisé pour initialiser les sièges disponibles d'un trajet
	seat_count = models.PositiveIntegerField()

	def __str__(self) -> str:
		return f"{self.name} ({self.plate_number})"


# Un trajet spécifique d'un bus sur une route à une date et heure donnée, avec un prix et un nombre de sièges disponibles
class Trip(models.Model):
	route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name='trips')
	bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name='trips')
	departure_time = models.DateTimeField()
	arrival_time = models.DateTimeField()
	price = models.DecimalField(max_digits=10, decimal_places=2)
	seats_total = models.PositiveIntegerField(default=0)
	seats_available = models.PositiveIntegerField(default=0)
	created_at = models.DateTimeField(auto_now_add=True)


	# On s'assure que seats_available ne dépasse pas seats_total, et on initialise seats_total et seats_available à seat_count du bus lors de la création d'un nouveau trip
	def clean(self) -> None:
		if self.seats_available > self.seats_total:
			raise ValidationError('les sièges disponibles ne peuvent pas dépasser le nombre total de sièges')
			
	# Lors de la sauvegarde d'un trip, si c'est une création (self._state.adding), on initialise seats_total et seats_available à seat_count du bus si elles ne sont pas déjà définies. Ensuite, on appelle clean() pour valider les données avant de sauvegarder.
	def save(self, *args, **kwargs):
		if self._state.adding:
			if not self.seats_total:
				self.seats_total = self.bus.seat_count
			if not self.seats_available:
				self.seats_available = self.seats_total
		self.clean()
		return super().save(*args, **kwargs)

	def __str__(self) -> str:
		return f"{self.route} @ {self.departure_time}"


# Une réservation faite par un utilisateur pour un trip donné, avec un nombre de sièges réservés, un statut et un prix total calculé
class Booking(models.Model):
	# Statuts possibles pour une réservation : en attente, confirmée ou annulée
	STATUS_PENDING = 'PENDING'
	STATUS_CONFIRMED = 'CONFIRMED'
	STATUS_CANCELED = 'CANCELED'

	STATUS_CHOICES = [
		(STATUS_PENDING, 'En attente'),
		(STATUS_CONFIRMED, 'Confirmé'),
		(STATUS_CANCELED, 'Annulé'),
	]

	user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
	trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name='bookings')
	# nombre de sièges réservés, avec une validation pour s'assurer qu'il est au moins de 1
	seats_count = models.PositiveIntegerField(default=1)
	# les numéros de sièges réservés, stockés sous forme de chaîne de caractères 
	seat_numbers = models.CharField(max_length=120, blank=True)
	status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
	total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
	created_at = models.DateTimeField(auto_now_add=True)

	# Validation pour s'assurer que le nombre de sièges réservés est au moins de 1
	def clean(self) -> None:
		if self.seats_count < 1:
			raise ValidationError('le nombre de sièges réservés doit être au moins 1')

	# Lors de la sauvegarde d'une réservation, on calcule le prix total en multipliant le nombre de sièges réservés par le prix du trip, après avoir validé les données avec clean()
	def save(self, *args, **kwargs):
		self.clean()
		self.total_price = self.seats_count * self.trip.price
		return super().save(*args, **kwargs)

	
	def __str__(self) -> str:
		return f"Réservation #{self.id} - {self.user}"


# Un ticket généré pour une réservation donnée, avec un numéro unique, des données de code QR et une date d'émission
class Ticket(models.Model):
	booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='ticket')
	ticket_number = models.CharField(max_length=50, unique=True, editable=False)
	qr_code_data = models.CharField(max_length=200, blank=True)
	issued_at = models.DateTimeField(auto_now_add=True)

	# Lors de la sauvegarde d'un ticket, si le ticket_number n'est pas déjà défini, on génère un numéro de ticket unique en utilisant uuid4. Ensuite, on définit les données du code QR en utilisant le numéro de ticket. Enfin, on sauvegarde le ticket.
	def save(self, *args, **kwargs):
		if not self.ticket_number:
			self.ticket_number = uuid.uuid4().hex[:12].upper()
		if not self.qr_code_data:
			self.qr_code_data = f"TICKET:{self.ticket_number}"
		return super().save(*args, **kwargs)

	def __str__(self) -> str:
		return self.ticket_number


class Notification(models.Model):
	CHANNEL_EMAIL = 'EMAIL'
	CHANNEL_SMS = 'SMS'

	CHANNEL_CHOICES = [
		(CHANNEL_EMAIL, 'Email'),
		(CHANNEL_SMS, 'SMS'),
	]

	user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
	booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='notifications', null=True, blank=True)
	# canal de notification choisi (email ou SMS)
	channel = models.CharField(max_length=10, choices=CHANNEL_CHOICES)
	message = models.TextField()
	# date et heure prévues pour l'envoi de la notification, qui peuvent être nulles ou laissées vides si la notification doit être envoyée immédiatement
	scheduled_for = models.DateTimeField(null=True, blank=True)
	# date et heure d'envoi de la notification, qui peuvent être nulles ou laissées vides si la notification n'a pas encore été envoyée
	sent_at = models.DateTimeField(null=True, blank=True)

	def __str__(self) -> str:
		return f"{self.channel} to {self.user}"
