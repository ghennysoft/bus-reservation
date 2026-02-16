# ReservationBilletBus (API Django)

Backend **Django + Django REST Framework** pour une application de **réservation de billets de bus** (agences, trajets, réservations, tickets, notifications) avec authentification **JWT**.

## Fonctionnalités

- Gestion des **agences** (créées par des clients)
- Gestion des **routes**, **bus** et **trips** (trajets planifiés)
- **Réservations** (booking) avec confirmation/annulation et gestion des places disponibles
- **Tickets** générés automatiquement à la confirmation (numéro + données QR)
- **Notifications** (email/sms) associées à un utilisateur (et optionnellement à une réservation)
- Authentification **JWT** (SimpleJWT)
- Admin Django activé

## Stack technique

- Python
- Django (projet généré avec Django 6.x)
- Django REST Framework
- `djangorestframework-simplejwt`
- Base de données: **SQLite** (fichier `db.sqlite3`)

## Prérequis

- Python 3.10+ (recommandé)
- `pip`

## Installation

### 1) Créer et activer un environnement virtuel

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2) Installer les dépendances

Le projet ne contient pas de `requirements.txt` dans ce repo. Installe au minimum:

```powershell
pip install "Django>=6,<7" djangorestframework djangorestframework-simplejwt
```

> Optionnel: si tu ajoutes plus tard un `requirements.txt`, tu pourras faire `pip install -r requirements.txt`.

### 3) Migrations

```powershell
python manage.py migrate
```

### 4) Lancer le serveur

```powershell
python manage.py runserver
```

- Admin: http://127.0.0.1:8000/admin/
- API: http://127.0.0.1:8000/api/

### 5) Créer un superuser (admin Django)

```powershell
python manage.py createsuperuser
```

## Authentification (JWT)

- Obtenir un token: `POST /api/auth/token/`
- Rafraîchir un token: `POST /api/auth/token/refresh/`
- Header à envoyer:

```
Authorization: Bearer <access_token>
```

### Exemple rapide (cURL)

Inscription:

```bash
curl -X POST http://127.0.0.1:8000/api/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{"username":"client1","email":"client1@example.com","password":"pass12345"}'
```

Token:

```bash
curl -X POST http://127.0.0.1:8000/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username":"client1","password":"pass12345"}'
```

## Modèle de données (résumé)

- **User** (custom `AUTH_USER_MODEL`)
  - rôles: `CLIENT` (défaut) / `ADMIN`
- **AgencyProfile**
  - `created_by` (propriétaire) + `clients` (membres)
  - `is_verified` (bool)
- **Route** (origine/destination) liée à une agence
- **Bus** lié à une agence (avec `seat_count`)
- **Trip** (route + bus + dates + prix)
  - initialise `seats_total` et `seats_available` depuis `bus.seat_count` à la création
- **Booking** (réservation) liée à un user + trip
  - `total_price` calculé automatiquement
  - actions: confirm/cancel
- **Ticket** (1-1 avec Booking)
  - généré à la confirmation, numéro unique + `qr_code_data`
- **Notification** (EMAIL/SMS)

## Règles métier importantes

- **Créer une agence**: uniquement un utilisateur avec rôle `CLIENT` (et **pas** `is_staff` / `is_superuser`).
- **Créer/modifier routes, bus, trips**: seulement pour **ses propres agences** (ou admin/staff).
- **Booking.confirm**:
  - vérifie les places disponibles
  - décrémente `trip.seats_available`
  - passe la réservation à `CONFIRMED`
  - crée un `Ticket` si absent
- **Booking.cancel**:
  - si la réservation était confirmée, ré-incrémente `trip.seats_available`
  - passe la réservation à `CANCELED`

## Endpoints API

Base: `/api/`

### Auth

- `POST /api/auth/register/` → créer un compte (rôle `CLIENT` par défaut)
- `POST /api/auth/token/` → obtenir `{access, refresh}`
- `POST /api/auth/token/refresh/` → rafraîchir un access token

### Ressources (DRF ViewSets)

- `GET/POST /api/agencies/`
- `GET/PUT/PATCH/DELETE /api/agencies/{id}/`

- `GET/POST /api/routes/`
- `GET/POST /api/buses/`
- `GET/POST /api/trips/`

- `GET/POST /api/bookings/`
- `GET/PUT/PATCH/DELETE /api/bookings/{id}/`
- `POST /api/bookings/{id}/confirm/`
- `POST /api/bookings/{id}/cancel/`

- `GET /api/tickets/` (read-only)
- `GET /api/tickets/{id}/`

- `GET/POST /api/notifications/`
- `GET/PUT/PATCH/DELETE /api/notifications/{id}/`

## Permissions (résumé)

- Par défaut: **IsAuthenticatedOrReadOnly** (lecture publique, écriture authentifiée)
- Pour agencies/routes/buses/trips: écriture autorisée au **propriétaire de l’agence** ou **admin/staff**
- Pour bookings/tickets/notifications: accès limité au **propriétaire** (user) ou **admin/staff**

## Tests

```powershell
python manage.py test
```

## Structure du projet

- `reservationBilletBus/` : settings + urls du projet Django
- `api/` : app principale (models, serializers, viewsets, permissions, urls, tests)
- `db.sqlite3` : base SQLite (dev)

## Notes pour GitHub / production

- `DEBUG=True` et une `SECRET_KEY` statique sont OK en dev mais **à sécuriser** en production (variables d’environnement, `ALLOWED_HOSTS`, etc.).
- Évite de versionner un environnement virtuel (`venv/`, `.venv/`) dans Git.
"# bus-reservation" 
