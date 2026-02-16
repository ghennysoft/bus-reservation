from rest_framework.permissions import BasePermission, SAFE_METHODS

# La permission IsAdminOrReadOnly permet aux utilisateurs non authentifiés de lire les données, mais restreint les actions de modification (POST, PUT, DELETE) aux utilisateurs administrateurs uniquement.
class IsAdminOrReadOnly(BasePermission):
    # La méthode has_permission vérifie d'abord si la requête est une méthode sûre (GET, HEAD, OPTIONS), auquel cas elle autorise l'accès à tous les utilisateurs. Si la méthode n'est pas sûre, elle vérifie si l'utilisateur est authentifié et s'il est un administrateur (is_staff). Si l'utilisateur n'est pas un administrateur, l'accès est refusé.  
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)

# La permission IsAgencyOrAdminOrReadOnly permet aux utilisateurs non authentifiés de lire les données,
# mais restreint les actions de modification (POST, PUT, DELETE) aux utilisateurs qui sont soit
# des administrateurs, soit les créateurs de l'agence (owner) à laquelle appartient l'objet.
class IsAgencyOrAdminOrReadOnly(BasePermission):
    # Pour les méthodes non sûres, l'utilisateur doit être authentifié.
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated)


    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if request.user.is_staff or getattr(request.user, 'role', None) == 'ADMIN':
            return True
        agency = getattr(obj, 'agency', None)
        if agency is None and hasattr(obj, 'route'):
            agency = obj.route.agency
        if agency is None and hasattr(obj, 'bus'):
            agency = obj.bus.agency
        if agency is None and hasattr(obj, 'user'):
            return obj.user == request.user
        return bool(agency and getattr(agency, 'created_by_id', None) == request.user.id)


# La permission IsOwnerOrAdmin permet aux utilisateurs de modifier uniquement les objets qu'ils possèdent, tandis que les administrateurs peuvent modifier tous les objets. Les utilisateurs non authentifiés n'ont aucune permission de modification.
class IsOwnerOrAdmin(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.user and request.user.is_staff:
            return True
        owner = getattr(obj, 'user', None)
        if owner is None and hasattr(obj, 'booking'):
            owner = obj.booking.user
        return owner == request.user
