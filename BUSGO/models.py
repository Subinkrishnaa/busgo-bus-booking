import datetime
import uuid
from django.db import models


class Bus(models.Model):
    TYPES = [
        ('AC Sleeper', 'AC Sleeper'),
        ('AC Seater', 'AC Seater'),
        ('Volvo Multi-Axle', 'Volvo Multi-Axle'),
        ('Non-AC Seater', 'Non-AC Seater'),
    ]
    name = models.CharField(max_length=80)
    bus_type = models.CharField(max_length=30, choices=TYPES)
    total_seats = models.PositiveIntegerField(default=40)
    registration_number = models.CharField(max_length=20, unique=True)

    class Meta:
        verbose_name_plural = 'buses'

    def __str__(self):
        return f'{self.name} ({self.bus_type})'


class Trip(models.Model):
    bus = models.ForeignKey(Bus, on_delete=models.PROTECT, related_name='trips')
    origin = models.CharField(max_length=60)
    destination = models.CharField(max_length=60)
    travel_date = models.DateField()
    departure_time = models.TimeField()
    arrival_time = models.TimeField()
    fare = models.PositiveIntegerField(help_text='Fare per seat in rupees')
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['travel_date', 'departure_time']

    def __str__(self):
        return f'{self.origin} to {self.destination} on {self.travel_date} at {self.departure_time:%H:%M}'

    @property
    def duration(self):
        today = datetime.date.today()
        start = datetime.datetime.combine(today, self.departure_time)
        end = datetime.datetime.combine(today, self.arrival_time)
        if end <= start:
            end += datetime.timedelta(days=1)
        minutes = int((end - start).total_seconds() // 60)
        return f'{minutes // 60}h {minutes % 60:02d}m'

    def booked_seats(self):
        taken = set()
        for raw in self.bookings.exclude(status='cancelled').values_list('seats', flat=True):
            taken.update(int(x) for x in raw.split(',') if x)
        return taken

    @property
    def seats_left(self):
        return self.bus.total_seats - len(self.booked_seats())


class Booking(models.Model):
    STATUS = [('confirmed', 'Confirmed'), ('cancelled', 'Cancelled')]

    reference = models.CharField(max_length=8, unique=True, editable=False)
    trip = models.ForeignKey(Trip, on_delete=models.PROTECT, related_name='bookings')
    passenger_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    email = models.EmailField(blank=True)
    seats = models.CharField(max_length=60, help_text='Comma separated seat numbers')
    total_fare = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=10, choices=STATUS, default='confirmed')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = uuid.uuid4().hex[:8].upper()
        super().save(*args, **kwargs)

    @property
    def seat_count(self):
        return len([s for s in self.seats.split(',') if s])

    def __str__(self):
        return f'{self.reference} - {self.passenger_name}'