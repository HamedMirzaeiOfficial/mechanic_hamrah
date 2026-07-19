from django import forms


class PriceEstimateForm(forms.Form):
    VEHICLE_CHOICES = [
        ('sedan', 'سدان'),
        ('hatchback', 'هاچ‌بک'),
        ('suv', 'شاسی‌بلند'),
        ('pickup', 'وانت / پیکاپ'),
    ]
    SERVICE_CHOICES = [
        ('oil', 'تعویض روغن و فیلتر'),
        ('brake', 'لنت ترمز'),
        ('filter', 'فیلتر هوا'),
        ('spark', 'شمع و وایر'),
    ]
    vehicle_type = forms.ChoiceField(label='نوع خودرو', choices=VEHICLE_CHOICES, widget=forms.Select(attrs={'class': 'mh-form-control'}))
    service_type = forms.ChoiceField(label='نوع سرویس', choices=SERVICE_CHOICES, widget=forms.Select(attrs={'class': 'mh-form-control'}))


class OilIntervalForm(forms.Form):
    current_km = forms.IntegerField(label='کیلومتر فعلی', min_value=0, widget=forms.NumberInput(attrs={'class': 'mh-form-control', 'placeholder': 'مثلاً ۸۵۰۰۰'}))
    last_oil_km = forms.IntegerField(label='کیلومتر آخرین تعویض روغن', min_value=0, widget=forms.NumberInput(attrs={'class': 'mh-form-control', 'placeholder': 'مثلاً ۸۰۰۰۰'}))
    interval_km = forms.IntegerField(label='فاصله تعویض (کیلومتر)', min_value=1000, initial=5000, widget=forms.NumberInput(attrs={'class': 'mh-form-control'}))


class TirePressureForm(forms.Form):
    VEHICLE_CHOICES = PriceEstimateForm.VEHICLE_CHOICES
    vehicle_type = forms.ChoiceField(label='نوع خودرو', choices=VEHICLE_CHOICES, widget=forms.Select(attrs={'class': 'mh-form-control'}))
    load_heavy = forms.BooleanField(label='بار سنگین (مسافرت / بار)', required=False, widget=forms.CheckboxInput(attrs={'class': 'mh-checkbox__input'}))


class FuelConsumptionForm(forms.Form):
    distance_km = forms.FloatField(label='مسافت طی‌شده (کیلومتر)', min_value=0.1, widget=forms.NumberInput(attrs={'class': 'mh-form-control', 'placeholder': 'مثلاً ۴۵۰'}))
    fuel_liters = forms.FloatField(label='سوخت مصرفی (لیتر)', min_value=0.1, widget=forms.NumberInput(attrs={'class': 'mh-form-control', 'placeholder': 'مثلاً ۳۵'}))
    fuel_price = forms.IntegerField(label='قیمت هر لیتر (تومان)', min_value=1, initial=12000, widget=forms.NumberInput(attrs={'class': 'mh-form-control'}))


class UnitConverterForm(forms.Form):
    CONVERSION_CHOICES = [
        ('psi_to_bar', 'PSI به bar'),
        ('bar_to_psi', 'bar به PSI'),
        ('km_to_mile', 'کیلومتر به مایل'),
        ('mile_to_km', 'مایل به کیلومتر'),
        ('liter_to_gallon', 'لیتر به گالن'),
        ('gallon_to_liter', 'گالن به لیتر'),
        ('c_to_f', 'سلسیوس به فارنهایت'),
        ('f_to_c', 'فارنهایت به سلسیوس'),
    ]
    conversion = forms.ChoiceField(label='نوع تبدیل', choices=CONVERSION_CHOICES, widget=forms.Select(attrs={'class': 'mh-form-control'}))
    value = forms.FloatField(label='مقدار', widget=forms.NumberInput(attrs={'class': 'mh-form-control', 'placeholder': 'مقدار را وارد کنید', 'dir': 'ltr'}))


class PartsMarkupForm(forms.Form):
    cost = forms.IntegerField(label='قیمت خرید قطعه (تومان)', min_value=0, widget=forms.NumberInput(attrs={'class': 'mh-form-control', 'placeholder': 'مثلاً ۸۵۰۰۰۰'}))
    markup_percent = forms.FloatField(label='درصد سود (%)', min_value=0, initial=25, widget=forms.NumberInput(attrs={'class': 'mh-form-control'}))
    discount_percent = forms.FloatField(label='تخفیف مشتری (%)', min_value=0, max_value=100, initial=0, required=False, widget=forms.NumberInput(attrs={'class': 'mh-form-control'}))


class LaborCostForm(forms.Form):
    labor_hours = forms.FloatField(label='ساعت کار', min_value=0, widget=forms.NumberInput(attrs={'class': 'mh-form-control', 'placeholder': 'مثلاً ۱.۵', 'step': '0.25'}))
    hourly_rate = forms.IntegerField(label='نرخ ساعتی (تومان)', min_value=0, initial=350000, widget=forms.NumberInput(attrs={'class': 'mh-form-control'}))
    parts_total = forms.IntegerField(label='جمع قطعات (تومان)', min_value=0, initial=0, required=False, widget=forms.NumberInput(attrs={'class': 'mh-form-control'}))
    tax_percent = forms.FloatField(label='مالیات / ارزش افزوده (%)', min_value=0, max_value=100, initial=0, required=False, widget=forms.NumberInput(attrs={'class': 'mh-form-control'}))


class OilViscosityForm(forms.Form):
    CLIMATE_CHOICES = [('cold', 'سرد'), ('mild', 'معتدل'), ('hot', 'گرم')]
    ENGINE_CHOICES = [('petrol', 'بنزینی'), ('diesel', 'دیزل')]
    climate = forms.ChoiceField(label='آب‌وهوا', choices=CLIMATE_CHOICES, widget=forms.Select(attrs={'class': 'mh-form-control'}))
    engine_type = forms.ChoiceField(label='نوع موتور', choices=ENGINE_CHOICES, widget=forms.Select(attrs={'class': 'mh-form-control'}))


class SymptomAssistantForm(forms.Form):
    symptom = forms.CharField(
        label='علائم خودرو',
        min_length=4,
        max_length=500,
        widget=forms.Textarea(attrs={
            'class': 'mh-form-control',
            'rows': 3,
            'placeholder': 'مثلاً صدای تق‌تق موقع ترمز یا روشن شدن چراغ چک',
        }),
    )
    brand = forms.CharField(
        label='برند',
        required=False,
        max_length=60,
        widget=forms.TextInput(attrs={'class': 'mh-form-control', 'placeholder': 'پژو'}),
    )
    model = forms.CharField(
        label='مدل',
        required=False,
        max_length=60,
        widget=forms.TextInput(attrs={'class': 'mh-form-control', 'placeholder': '۲۰۶'}),
    )
    year = forms.CharField(
        label='سال',
        required=False,
        max_length=10,
        widget=forms.TextInput(attrs={'class': 'mh-form-control', 'placeholder': '۱۳۹۸', 'dir': 'ltr'}),
    )


class ObdGuideForm(forms.Form):
    query = forms.CharField(
        label='کد OBD یا چراغ هشدار',
        min_length=2,
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'mh-form-control',
            'placeholder': 'مثلاً P0300 یا چراغ روغن',
            'autocomplete': 'off',
        }),
    )
