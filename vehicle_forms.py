from django import forms
from .models import Vehicle
class VehicleForm(forms.ModelForm):
    class Meta:
        model = Vehicle
        fields = ('vehicleno', 'type', 'price', 'status', 'capacity', 'img')

