from django.contrib import admin

from .models import AgencyProfile, Booking, Bus, Notification, Route, Ticket, Trip, User

admin.site.register(User)
admin.site.register(AgencyProfile)
admin.site.register(Route)
admin.site.register(Bus)
admin.site.register(Trip)
admin.site.register(Booking)
admin.site.register(Ticket)
admin.site.register(Notification)
