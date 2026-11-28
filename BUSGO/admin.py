from django.contrib import admin
from .models import Bus, Trip, Booking

admin.site.site_header = 'BUSGO Administration'
admin.site.site_title = 'BUSGO Admin'


@admin.register(Bus)
class BusAdmin(admin.ModelAdmin):
    list_display = ('name', 'bus_type', 'total_seats', 'registration_number')


@admin.register(Trip)
class TripAdmin(admin.ModelAdmin):
    list_display = ('origin', 'destination', 'travel_date', 'departure_time', 'bus', 'fare', 'is_active')
    list_filter = ('travel_date', 'origin', 'destination', 'is_active')


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('reference', 'passenger_name', 'phone', 'trip', 'seats', 'total_fare', 'status')
    list_filter = ('status', 'trip__travel_date')
    search_fields = ('reference', 'passenger_name', 'phone')
    list_editable = ('status',)