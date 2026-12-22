from django.db import models
from django.utils import timezone
import datetime

class Employe(models.Model):
    emp_id = models.CharField(max_length=255)
    emp_name = models.CharField(max_length=255)
    address = models.CharField(max_length=255)
    licence_no = models.CharField(max_length=255)
    licence_img = models.ImageField(upload_to='license_images/')
    password = models.CharField(max_length=255)
    role = models.CharField(max_length=255)

class Vehicle(models.Model):
    VEHICLE_STATUS = [
        ('Available', 'Available'),
        ('Rented', 'Rented'),
        ('Sold', 'Sold'),
    ]

    vehicleno = models.CharField(max_length=50)
    type = models.CharField(max_length=50)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=50, choices=VEHICLE_STATUS)
    capacity = models.IntegerField()
    img = models.ImageField(upload_to='vehicle_images/')

    def __str__(self):
        return self.vehicleno

class Booking(models.Model):
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE)
    pickup_date = models.DateField()
    dropoff_date = models.DateField()
    pickup_time = models.TimeField()
    dropoff_time = models.TimeField()
    customer_name = models.CharField(max_length=255)
    customer_contact = models.CharField(max_length=255)
    customer_email = models.EmailField()
    number_of_passengers = models.IntegerField()
    pickup_location = models.CharField(max_length=255)  # Added field
    dropoff_location = models.CharField(max_length=255)
    def __str__(self):
        return self.customer_name

class User(models.Model):
    email = models.EmailField(unique=True)
    verification_code = models.CharField(max_length=6, blank=True)
    is_verified = models.BooleanField(default=False)

class BookingApproval(models.Model):
    booking_id = models.ForeignKey(Booking, on_delete=models.CASCADE)
    approved = models.BooleanField(default=False)
    rejected = models.BooleanField(default=False)
    admin_comment = models.TextField(blank=True)

class Payment(models.Model):
    payment_id = models.AutoField(primary_key=True)
    booking = models.ForeignKey('Booking', on_delete=models.CASCADE)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, null=False)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, null=False)
    payment_status = models.CharField(max_length=20, null=False)
    payment_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Payment ID: {self.payment_id}, Booking ID: {self.booking.id}"

class Feedback(models.Model):
    customer_email = models.EmailField()
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Feedback from {self.customer_email}"