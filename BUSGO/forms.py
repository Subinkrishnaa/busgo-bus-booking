import datetime
from django import forms
from .models import Booking


def clean_phone_number(value):
    phone = value.replace(' ', '').replace('-', '')
    if not phone.lstrip('+').isdigit() or len(phone) < 10:
        raise forms.ValidationError('Enter a valid phone number with at least 10 digits.')
    return phone


class SearchForm(forms.Form):
    origin = forms.CharField(max_length=60, label='From', widget=forms.TextInput(
        attrs={'list': 'cities', 'placeholder': 'Leaving from', 'autocomplete': 'off'}))
    destination = forms.CharField(max_length=60, label='To', widget=forms.TextInput(
        attrs={'list': 'cities', 'placeholder': 'Going to', 'autocomplete': 'off'}))
    date = forms.DateField(label='Travel date',
                           widget=forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['date'].widget.attrs['min'] = datetime.date.today().isoformat()

    def clean(self):
        data = super().clean()
        o, d = data.get('origin'), data.get('destination')
        if o and d and o.strip().lower() == d.strip().lower():
            raise forms.ValidationError('From and To cities must be different.')
        date = data.get('date')
        if date and date < datetime.date.today():
            self.add_error('date', 'Choose today or a future date.')
        return data


class BookingForm(forms.ModelForm):
    seats = forms.CharField(widget=forms.HiddenInput)

    class Meta:
        model = Booking
        fields = ['passenger_name', 'phone', 'email', 'seats']
        widgets = {
            'passenger_name': forms.TextInput(attrs={'placeholder': 'Full name'}),
            'phone': forms.TextInput(attrs={'placeholder': '10-digit mobile number'}),
            'email': forms.EmailInput(attrs={'placeholder': 'name@example.com (optional)'}),
        }

    def __init__(self, *args, trip=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.trip = trip
        self.seat_list = []

    def clean_phone(self):
        return clean_phone_number(self.cleaned_data['phone'])

    def clean_seats(self):
        raw = self.cleaned_data['seats']
        try:
            seats = sorted({int(x) for x in raw.split(',') if x.strip()})
        except ValueError:
            raise forms.ValidationError('Please select valid seats.')
        if not seats:
            raise forms.ValidationError('Select at least one seat.')
        if len(seats) > 6:
            raise forms.ValidationError('You can book up to 6 seats at a time.')
        if any(s < 1 or s > self.trip.bus.total_seats for s in seats):
            raise forms.ValidationError('Please select valid seats.')
        taken = self.trip.booked_seats()
        clash = [str(s) for s in seats if s in taken]
        if clash:
            raise forms.ValidationError(
                f'Seat {", ".join(clash)} was just booked by someone else. Please choose again.')
        self.seat_list = seats
        return ','.join(str(s) for s in seats)


class TrackForm(forms.Form):
    reference = forms.CharField(max_length=8, label='Booking reference',
                                widget=forms.TextInput(attrs={'placeholder': 'e.g. 3F9A1C2B'}))
    phone = forms.CharField(max_length=15, label='Phone number used for booking')

    def clean_phone(self):
        return clean_phone_number(self.cleaned_data['phone'])