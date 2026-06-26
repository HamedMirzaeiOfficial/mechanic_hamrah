from django import forms

from .models import GpsProduct, GpsOrder


class GpsOrderForm(forms.Form):
    product = forms.ModelChoiceField(
        queryset=GpsProduct.objects.filter(is_active=True),
        widget=forms.Select(attrs={'class': 'mh-form-control'}),
        label='محصول',
    )
    vehicle_choice = forms.ChoiceField(
        choices=[],
        required=False,
        widget=forms.Select(attrs={'class': 'mh-form-control'}),
        label='خودرو (اختیاری)',
    )
    quantity = forms.IntegerField(
        min_value=1,
        max_value=10,
        initial=1,
        widget=forms.NumberInput(attrs={'class': 'mh-form-control', 'min': 1}),
        label='تعداد',
    )
    contact_name = forms.CharField(
        max_length=120,
        widget=forms.TextInput(attrs={'class': 'mh-form-control'}),
        label='نام گیرنده',
    )
    contact_phone = forms.CharField(
        max_length=11,
        widget=forms.TextInput(attrs={'class': 'mh-form-control', 'dir': 'ltr'}),
        label='تلفن تماس',
    )
    delivery_address = forms.CharField(
        widget=forms.Textarea(attrs={'class': 'mh-form-control', 'rows': 2}),
        label='آدرس تحویل',
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'mh-form-control', 'rows': 2, 'placeholder': 'توضیحات اضافی'}),
        label='توضیحات',
    )

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .services import get_user_vehicle_choices

        self.user = user
        customer_vehicles, workshop_vehicles = get_user_vehicle_choices(user)
        choices = [('', 'بدون انتخاب / بعداً')]
        for pk, plate, brand, model in customer_vehicles:
            choices.append((f'c:{pk}', f'{brand} {model} — {plate}'))
        for pk, plate, brand, model in workshop_vehicles:
            choices.append((f'w:{pk}', f'{brand} {model} — {plate} (کارگاه)'))
        self.fields['vehicle_choice'].choices = choices

        if not self.initial.get('contact_name'):
            self.fields['contact_name'].initial = user.first_name or ''
        if not self.initial.get('contact_phone'):
            self.fields['contact_phone'].initial = user.phone or ''

    def clean_vehicle_choice(self):
        return self.cleaned_data.get('vehicle_choice') or ''

    def clean(self):
        cleaned = super().clean()
        value = cleaned.get('vehicle_choice') or ''
        customer_vehicle = None
        workshop_vehicle = None
        if value:
            prefix, pk = value.split(':', 1)
            if prefix == 'c':
                from accounts.models import CustomerVehicle
                customer_vehicle = CustomerVehicle.objects.filter(owner=self.user, pk=pk).first()
            elif prefix == 'w':
                from workshop.models import Vehicle
                from workshop.services import get_user_workshop
                workshop = get_user_workshop(self.user)
                if workshop:
                    workshop_vehicle = Vehicle.objects.filter(customer__workshop=workshop, pk=pk).first()
        cleaned['customer_vehicle'] = customer_vehicle
        cleaned['workshop_vehicle'] = workshop_vehicle
        return cleaned
