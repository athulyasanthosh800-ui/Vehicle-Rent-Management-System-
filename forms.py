from django import forms
from .models import Booking
from .models import User
from .models import Employe
from .models import Feedback

class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ['message']
        widgets = {
            'message': forms.Textarea(attrs={'rows': 4, 'cols': 50}),
        }

class EmployeForm(forms.ModelForm):
    class Meta:
        model = Employe
        fields = ('emp_id', 'emp_name', 'address', 'licence_no', 'licence_img', 'password', 'role')

class UserForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('email',)

class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = [
            'vehicle', 'pickup_date', 'dropoff_date', 'pickup_time', 'dropoff_time',
            'customer_name', 'customer_contact', 'customer_email', 'number_of_passengers',
            'pickup_location', 'dropoff_location'
        ]
        
class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['vehicle', 'pickup_date', 'pickup_time', 'dropoff_date', 'dropoff_time']

from .models import Payment

class paymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ['booking', 'amount_paid', 'total_amount']
