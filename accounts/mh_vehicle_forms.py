from django import forms
from django.core.exceptions import ValidationError

from accounts.models import CustomerVehicle
from main.plate_utils import normalize_plate
from main.widgets import PlateInputWidget


class CustomerVehicleForm(forms.ModelForm):
    class Meta:
        model = CustomerVehicle
        fields = (
            'plate', 'brand', 'model', 'year', 'fuel_type',
            'current_km', 'color', 'notes', 'is_primary',
        )
        widgets = {
            'plate': PlateInputWidget(),
            'brand': forms.TextInput(attrs={'class': 'mh-form-control', 'placeholder': 'مثلاً پژو'}),
            'model': forms.TextInput(attrs={'class': 'mh-form-control', 'placeholder': 'مثلاً ۲۰۶'}),
            'year': forms.NumberInput(attrs={'class': 'mh-form-control', 'min': 1350, 'max': 1410}),
            'fuel_type': forms.Select(attrs={'class': 'mh-form-control'}),
            'current_km': forms.NumberInput(attrs={'class': 'mh-form-control', 'min': 0}),
            'color': forms.TextInput(attrs={'class': 'mh-form-control'}),
            'notes': forms.Textarea(attrs={'class': 'mh-form-control', 'rows': 2}),
            'is_primary': forms.CheckboxInput(attrs={'class': 'mh-checkbox__input'}),
        }

    def clean_plate(self):
        plate = self.cleaned_data.get('plate')
        normalized, error = normalize_plate(plate)
        if error:
            raise ValidationError(error)
        return normalized
