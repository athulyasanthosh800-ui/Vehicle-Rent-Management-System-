from celery import shared_task
from .models import Booking
import datetime

@shared_task
def cancel_expired_bookings():
    expired_bookings = Booking.objects.filter(expiration_time__lte=datetime.datetime.now())
    for booking in expired_bookings:
        booking.delete()

