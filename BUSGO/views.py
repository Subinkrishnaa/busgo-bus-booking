import datetime
from django.contrib import messages
from django.db import transaction
from django.db.models import Min
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from .forms import SearchForm, BookingForm, TrackForm
from .models import Trip, Booking


def _cities():
    names = set(Trip.objects.values_list('origin', flat=True))
    names |= set(Trip.objects.values_list('destination', flat=True))
    return sorted(names)


def _seat_rows(trip, taken):
    seats = list(range(1, trip.bus.total_seats + 1))
    rows = []
    for i in range(0, len(seats), 4):
        chunk = seats[i:i + 4]
        chunk += [None] * (4 - len(chunk))
        rows.append([{'no': n, 'taken': n in taken} if n else None for n in chunk])
    return rows


def index(request):
    today = datetime.date.today()
    routes = (Trip.objects.filter(is_active=True, travel_date__gte=today)
              .values('origin', 'destination')
              .annotate(from_fare=Min('fare'))
              .order_by('origin', 'destination')[:6])
    return render(request, 'BUSGO/index.html', {
        'form': SearchForm(initial={'date': today}),
        'routes': routes,
        'cities': _cities(),
        'today': today,
    })


def search(request):
    form = SearchForm(request.GET or None)
    trips = None
    if form.is_valid():
        cd = form.cleaned_data
        trips = (Trip.objects.filter(is_active=True,
                                     origin__iexact=cd['origin'].strip(),
                                     destination__iexact=cd['destination'].strip(),
                                     travel_date=cd['date'])
                 .select_related('bus'))
    return render(request, 'BUSGO/search.html', {'form': form, 'trips': trips, 'cities': _cities()})


def book(request, trip_id):
    trip = get_object_or_404(Trip.objects.select_related('bus'), pk=trip_id, is_active=True)
    if trip.travel_date < datetime.date.today():
        messages.error(request, 'This trip has already departed. Please search again.')
        return redirect('index')

    if request.method == 'POST':
        with transaction.atomic():
            trip = Trip.objects.select_related('bus').select_for_update().get(pk=trip_id)
            form = BookingForm(request.POST, trip=trip)
            if form.is_valid():
                booking = form.save(commit=False)
                booking.trip = trip
                booking.total_fare = trip.fare * len(form.seat_list)
                booking.save()
                return redirect('ticket', reference=booking.reference)
    else:
        form = BookingForm(trip=trip)

    return render(request, 'BUSGO/book.html', {
        'trip': trip,
        'form': form,
        'rows': _seat_rows(trip, trip.booked_seats()),
    })


def ticket(request, reference):
    booking = get_object_or_404(Booking.objects.select_related('trip__bus'), reference=reference)
    can_cancel = booking.status == 'confirmed' and booking.trip.travel_date >= datetime.date.today()
    return render(request, 'BUSGO/ticket.html', {'booking': booking, 'can_cancel': can_cancel})


@require_POST
def cancel(request, reference):
    booking = get_object_or_404(Booking, reference=reference)
    if booking.status != 'cancelled':
        booking.status = 'cancelled'
        booking.save(update_fields=['status'])
        messages.success(request, 'Your booking has been cancelled and the seats are free again.')
    return redirect('ticket', reference=booking.reference)


def track(request):
    form = TrackForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        booking = Booking.objects.filter(
            reference=form.cleaned_data['reference'].strip().upper(),
            phone=form.cleaned_data['phone'],
        ).first()
        if booking:
            return redirect('ticket', reference=booking.reference)
        form.add_error(None, 'No booking found. Check the reference and phone number.')
    return render(request, 'BUSGO/track.html', {'form': form})