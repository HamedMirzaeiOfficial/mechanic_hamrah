from django import forms


class IconCheckboxSelectMultiple(forms.CheckboxSelectMultiple):
    template_name = 'workshop/widgets/icon_checkbox_select.html'
    option_template_name = 'workshop/widgets/icon_checkbox_option.html'

    def __init__(self, *args, icon_map=None, **kwargs):
        self.icon_map = icon_map or {}
        super().__init__(*args, **kwargs)

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(
            name, value, label, selected, index, subindex=subindex, attrs=attrs,
        )
        option['wrap_label'] = False
        key = getattr(value, 'value', value)
        try:
            key = int(key)
        except (TypeError, ValueError):
            pass
        icon = self.icon_map.get(key) or 'fa-store'
        if icon.startswith('fa-'):
            icon = f'fas {icon}'
        elif not icon.startswith('fas ') and not icon.startswith('far '):
            icon = f'fas fa-{icon}'
        option['icon'] = icon
        return option
