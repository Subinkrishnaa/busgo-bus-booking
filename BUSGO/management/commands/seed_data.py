import datetime
from django.core.management.base import BaseCommand
from BUSGO.models import Bus, Trip

BUSES = [
    ('Kerala Night Rider', 'AC Sleeper', 36, 'KL-07-AB-1001'),
    ('Malabar Express', 'AC Seater', 44, 'KL-11-CD-2002'),
    ('Blue Line Volvo', 'Volvo Multi-Axle', 40, 'KL-01-EF-3003'),
    ('Coastal Cruiser', 'Non-AC Seater', 48, 'KL-09-GH-4004'),
]

FARE_FACTOR = {'AC Sleeper': 1.0, 'AC Seater': 0.85, 'Volvo Multi-Axle': 1.15, 'Non-AC Seater': 0.6}

# origin, destination, departure, arrival, base fare
ROUTES = [
    ('Kochi', 'Bengaluru', '20:30', '05:30', 1150),
    ('Bengaluru', 'Kochi', '21:00', '06:00', 1150),
    ('Kochi', 'Chennai', '19:00', '06:30', 1300),
    ('Kochi', 'Thiruvananthapuram', '06:00', '10:00', 320),
    ('Thiruvananthapuram', 'Kochi', '15:00', '19:00', 320),
    ('Kozhikode', 'Bengaluru', '21:30', '05:00', 950),
    ('Kochi', 'Kozhikode', '07:00', '11:30', 280),
    ('Coimbatore', 'Kochi', '08:00', '12:30', 350),
]


def parse(t):
    h, m = t.split(':')
    return datetime.time(int(h), int(m))


def shift(t, minutes):
    dt = datetime.datetime.combine(datetime.date.today(), t) + datetime.timedelta(minutes=minutes)
    return dt.time()


class Command(BaseCommand):
    help = 'Adds sample buses and trips for the next 7 days'

    def handle(self, *args, **kwargs):
        buses = []
        for name, kind, seats, reg in BUSES:
            bus, _ = Bus.objects.get_or_create(
                registration_number=reg,
                defaults={'name': name, 'bus_type': kind, 'total_seats': seats})
            buses.append(bus)

        today = datetime.date.today()
        for i, (origin, dest, dep, arr, base) in enumerate(ROUTES):
            for offset, bus in enumerate([buses[i % 4], buses[(i + 1) % 4]]):
                dep_t = shift(parse(dep), 90 * offset)
                arr_t = shift(parse(arr), 90 * offset)
                fare = int(round(base * FARE_FACTOR[bus.bus_type], -1))
                for day in range(7):
                    Trip.objects.get_or_create(
                        bus=bus, origin=origin, destination=dest,
                        travel_date=today + datetime.timedelta(days=day),
                        departure_time=dep_t,
                        defaults={'arrival_time': arr_t, 'fare': fare})
        self.stdout.write(self.style.SUCCESS('Sample buses and trips added.'))