from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.db.models import Q 
from .models import Booking, Vehicle, Employe 
from .forms import BookingForm
from datetime import datetime
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .vehicle_forms import VehicleForm
from .forms import EmployeForm
from django.core.mail import send_mail
import random
import smtplib
from email.mime.text import MIMEText
from django.contrib.auth import logout
from django.conf import settings
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
import razorpay
from django.contrib import messages  # Add this line
from razorpay import Client
from django.conf import settings
from .models import BookingApproval
from django.shortcuts import render, get_object_or_404
from .models import Booking
from .models import Booking, Payment 
from django.utils import timezone
from .models import Feedback
from .forms import FeedbackForm
from django.middleware.csrf import get_token
from django.db import transaction

def front_page(request):
    feedbacks = Feedback.objects.all().order_by('-created_at')  # Show latest first
    return render(request, 'front.html', {'feedbacks': feedbacks})


@csrf_exempt
def approve_booking(request, booking_id):
    if request.method == "POST":
        booking = get_object_or_404(BookingApproval, id=booking_id)
        with transaction.atomic():
            booking.approved = True
            booking.rejected = False
            booking.save()
        return JsonResponse({'status': 'approved'})
    return JsonResponse({'error': 'Invalid request method'}, status=400)


@csrf_exempt
def reject_booking(request, booking_id):
    if request.method == "POST":
        booking = get_object_or_404(BookingApproval, id=booking_id)
        with transaction.atomic():
            # Delete the related booking from Booking table
            if Booking.objects.filter(id=booking.booking_id.id).exists():
                Booking.objects.filter(id=booking.booking_id.id).delete()
            # Optionally delete from BookingApproval table too
            booking.delete()
        return JsonResponse({'status': 'rejected'})
    return JsonResponse({'error': 'Invalid request method'}, status=400)


def customer_feedback(request):
    if not request.session.get('email_verified'):
        return redirect('send_verification_code')

    email = request.session.get('email')

    if request.method == 'POST':
        form = FeedbackForm(request.POST)
        if form.is_valid():
            feedback = form.save(commit=False)
            feedback.customer_email = email
            feedback.save()
            return redirect('customer_feedback')  # Redirect after submission

    else:
        form = FeedbackForm()

    feedbacks = Feedback.objects.filter(customer_email=email)

    return render(request, 'customer_feedback.html', {'form': form, 'feedbacks': feedbacks})

def feedback_list(request):
    feedbacks = Feedback.objects.all().order_by('-created_at')  # Fetch all feedback
    return render(request, 'feedback.html', {'feedbacks': feedbacks})


client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

def payment(request, booking_id):
    """Render the payment page with Razorpay key and booking details"""
    booking = get_object_or_404(Booking, id=booking_id)
    return render(request, 'payment.html', {
        'razorpay_key_id': settings.RAZORPAY_KEY_ID,
        'booking': booking
    })

@require_http_methods(['POST'])
@csrf_exempt
def payment_capture(request):
    """Handle Razorpay Payment Response"""
    if request.method == 'POST':
        booking_id = request.POST.get('booking_id')
        payment_id = request.POST.get('razorpay_payment_id')

        print(f"🔹 Payment Capture Started")
        print(f"🔹 Received Data: Booking ID={booking_id}, Payment ID={payment_id}")

        if not booking_id or not payment_id:
            print("❌ Missing Payment Information")
            messages.error(request, "Invalid Booking ID or Payment ID.")
            return redirect('payment_failure')

        try:
            # Fetch the booking details
            booking = get_object_or_404(Booking, id=booking_id)

            # Fetch Razorpay payment details
            payment_details = client.payment.fetch(payment_id)
            amount_final = float(payment_details.get('amount', 0)) / 100  # Convert from paisa to INR

            print(f"✅ Payment Details: {payment_details}")

            # Check if payment is authorized
            if payment_details.get('status') == 'authorized':
                print("🔹 Payment is Authorized, Capturing Now...")

                # Capture the payment
                client.payment.capture(payment_id, payment_details['amount'])

                # Fetch updated payment details after capture
                updated_payment_details = client.payment.fetch(payment_id)

                if updated_payment_details.get('status') == 'captured':
                    payment_status = 'Success'

                    # Insert successful payment details into the database
                    payment = Payment.objects.create(
                        booking=booking,
                        amount_paid=amount_final,
                        total_amount=amount_final,  # Fallback to payment amount
                        payment_status=payment_status,
                        payment_date=timezone.now()  # ✅ Corrected timezone issue
                    )

                    print(f"✅ Payment Captured & Recorded: {payment}")
                    messages.success(request, f"Payment Successful! ₹{amount_final} received for Booking ID {booking.id}.")
                    return redirect('payment_success', booking_id=booking.id)

                else:
                    print("❌ Payment Capture Failed")
                    messages.error(request, "Payment Capture Failed. Please try again.")
                    return redirect('payment_failure')

            else:
                print("❌ Payment Not Captured")
                messages.error(request, "Payment Failed. Please try again.")
                return redirect('payment_failure')

        except Exception as e:
            print(f"❌ Error: {str(e)}")
            messages.error(request, f"An error occurred: {str(e)}")
            return redirect('payment_failure')

    return redirect('payment_failure')


def payment_success(request, booking_id):
    """Render success page"""
    booking = get_object_or_404(Booking, id=booking_id)
    payment = Payment.objects.filter(booking=booking, payment_status='Success').first()
    return render(request, 'payment_success.html', {'booking': booking, 'payment': payment})

def payment_failure(request):
    """Render failure page"""
    return render(request, 'payment_failure.html')

def customer(request):
    # Get the verified email from the session
    email = request.session.get('email')

    if not email:
        # If no email is found in session, redirect to verification page
        return redirect('send_verification_code')

    if not request.session.get('email_verified'):
        # If email is not verified, ask them to verify
        return redirect('verify_email_code')

    # Fetch bookings for the verified email
    previous_bookings = Booking.objects.filter(customer_email=email)
    booking = previous_bookings.first()  # Get the latest booking

    return render(request, 'customer.html', {
        'booking': booking, 
        'previous_bookings': previous_bookings
    })

def new_booking(request):
    # Check if the email is verified
    if not request.session.get('email_verified'):
        return redirect('send_verification_code')

    return render(request, 'new_booking.html')

def previous_bookings(request):
    # Check if the email is verified
    if not request.session.get('email_verified'):
        return redirect('send_verification_code')

    email = request.session.get('email')  # Get the verified email

    if not email:
        return redirect('send_verification_code')

    # Fetch all previous bookings for the verified email
    previous_bookings = Booking.objects.filter(customer_email=email)
    return render(request, 'previous_bookings.html', {'previous_bookings': previous_bookings})

def previous_payment(request):
    # Check if the email is verified
    if not request.session.get('email_verified'):
        return redirect('send_verification_code')

    email = request.session.get('email')  # Get the verified email

    if not email:
        return redirect('send_verification_code')

    # Fetch payment history related to the user's bookings
    previous_payments = Payment.objects.filter(booking__customer_email=email)

    return render(request, 'previous_payment.html', {
        'previous_payments': previous_payments
    })

def verify_email_code(request):
    if request.method == 'POST':
        verification_code = request.POST['verification_code']
        email = request.session.get('email')
        if verification_code == str(request.session.get('verification_code')):
            # Email verified, create a new session variable
            request.session['email_verified'] = True
            return redirect('customer')
        else:
            return render(request, 'verify_email_code.html', {'error': 'Invalid verification code'})
    else:
        return render(request, 'verify_email_code.html')

def send_verification_code(request):
    if request.method == 'POST':
        email = request.POST['email']
        # Generate a random verification code
        verification_code = random.randint(100000, 999999)
        # Store the verification code in the session
        request.session['verification_code'] = verification_code
        request.session['email'] = email
        # Send the verification code to the customer's email
        subject = 'Email Verification'
        message = f'Dear Customer,\n\nYour verification code is: {verification_code}\n\nPlease enter this code on the email verification page to verify your email address.\n\nBest regards,\n[Your Name]'
        from_email = 'athulyasanthosh800@gmail.com'
        to_email = email
        try:
            # Use Gmail's SMTP server
            server = smtplib.SMTP('smtp.gmail.com', 587)
            server.starttls()
            server.login(from_email, 'qzsrinrxhikxkqhf')  # Replace with your actual App Password
            # Send the email
            server.sendmail(from_email, to_email, f'Subject: {subject}\n\n{message}')
            server.quit()
            return redirect('verify_email_code')
        except Exception as e:
            return render(request, 'send_verification_code.html', {'error': 'Failed to send verification code. Please try again.'})
    return render(request, 'send_verification_code.html')

def vehicle_search(request):
    if request.method == 'GET':
        query = request.GET.get('q')
        if query:
            vehicles = Vehicle.objects.filter(vehicleno__icontains=query) | Vehicle.objects.filter(type__icontains=query)
            return render(request, 'vehicle_list.html', {'vehicles': vehicles})
        else:
            return render(request, 'vehicle_list.html', {'vehicles': Vehicle.objects.all()})
    return render(request, 'vehicle_list.html', {'vehicles': Vehicle.objects.all()})

def employee_search(request):
    if request.method == 'GET':
        query = request.GET.get('q', '').strip()
        print("🔍 Search Query:", query)  # Debugging
        if query:
            employees = Employe.objects.filter(
                Q(emp_id__icontains=query) |  
                Q(emp_name__icontains=query) | 
                Q(address__icontains=query)
            )
        else:
            employees = Employe.objects.all()

        print("👥 Employees Found:", employees)  # Debugging
        return render(request, 'emp_list.html', {'employees': employees})

    return render(request, 'emp_list.html', {'employees': Employe.objects.all()})

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        try:
            employee = Employe.objects.get(emp_name=username)
            if employee.password == password:
                return redirect('admi')
            else:
                return HttpResponse("Invalid password")
        except Employe.DoesNotExist:
            return HttpResponse("Invalid username")
    return HttpResponse("Invalid request")

def admin(request):
    return render(request, 'admin.html')

def about_us(request):
    return render(request, 'about_us.html')

def book_vehicle(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT id FROM polls_vehicle")
        vehicle_ids = cursor.fetchall()
    return render(request, 'book_vehicle.html', {'vehicle_ids': vehicle_ids})

def book_vehicle(request):
    vehicles = Vehicle.objects.all()
    return render(request, 'book_vehicle.html', {'vehicles': vehicles})

def front(request):
    return redirect('add_booking')

def available_vehicles(request):
    vehicles = Vehicle.objects.all()
    return render(request, 'available_vehicles.html', {'vehicles': vehicles})

def admin_views(request):
    return render(request, 'admi.html')

def front_views(request):
    return render(request, 'front.html')

def emp_views(request):
    return render(request, 'emp.html')
    
def co_view(request):
    if request.method == 'POST':
        emp_id = request.POST.get('empid')
        emp_name = request.POST.get('empname')
        address = request.POST.get('address')
        licence_no = request.POST.get('licence_no')
        password = request.POST.get('password')
        role = request.POST.get('role')
        licence_img = request.FILES.get('license_img')  # Corrected line
        employe = Employe(
            emp_id=emp_id,
            emp_name=emp_name,
            address=address,
            licence_no=licence_no,
            licence_img=licence_img,
            password=password,
            role=role
        )
        employe.save()
        return redirect('emp_list')

    return render(request, 'polls/emp.html')

def add_vehicle(request):
    if request.method == 'POST':
        vehicleno = request.POST.get('vehicleno')
        type = request.POST.get('type')
        price = request.POST.get('price')
        status = request.POST.get('status')
        capacity = request.POST.get('capacity')
        img = request.FILES.get('img')
        vehicle = Vehicle(
            vehicleno=vehicleno,
            type=type,
            price=price,
            status=status,
            capacity=capacity,
            img=img
        )
        vehicle.save()
        return redirect('vehicle_list')
    return render(request, 'add_vehicle.html')

def vehicle_list(request):
    vehicles = Vehicle.objects.all()
    return render(request, 'vehicle_list.html', {'vehicles': vehicles})

def booking_details(request):
    bookings = Booking.objects.all()
    return render(request, 'booking_details.html', {'bookings': bookings})

def edit_vehicle(request, vehicle_id):
    vehicle = get_object_or_404(Vehicle, pk=vehicle_id)
    if request.method == 'POST':
        form = VehicleForm(request.POST, request.FILES, instance=vehicle)
        if form.is_valid():
            form.save()
            return redirect('vehicle_list')
    else:
        form = VehicleForm(instance=vehicle)
    return render(request, 'edit_vehicle.html', {'form': form})

def delete_vehicle(request, pk):
    vehicle = Vehicle.objects.get(pk=pk)
    if request.method == 'POST':
        vehicle.delete()
        return redirect('vehicle_list')
    return render(request, 'delete_vehicle.html', {'vehicle': vehicle})

def emp_list(request):
    employees = Employe.objects.all()
    return render(request, 'emp_list.html', {'employees': employees})

def edit_employee(request, pk):
    employee = Employe.objects.get(pk=pk)
    if request.method == 'POST':
        form = EmployeForm(request.POST, request.FILES, instance=employee)
        if form.is_valid():
            form.save()
            return redirect('emp_list')
    else:
        form = EmployeForm(instance=employee)
    print(request.FILES)  # Check if the image is being uploaded
    return render(request, 'edit_employee.html', {'form': form})

def delete_employee(request, pk):
    employee = Employe.objects.get(pk=pk)
    if request.method == 'POST':
        employee.delete()
        return redirect('emp_list')
    return render(request, 'delete_employee.html', {'employee': employee})

def book_vehicle(request):
    available_vehicles = None
    if request.method == 'POST':
        pickup_date = request.POST.get('pickup_date')
        pickup_time = request.POST.get('pickup_time')
        dropoff_date = request.POST.get('dropoff_date')
        dropoff_time = request.POST.get('dropoff_time')
        # Query to get booked vehicle IDs during the selected period
        booked_vehicle_ids = Booking.objects.filter(
            (Q(pickup_date__lte=pickup_date, pickup_time__lte=pickup_time) &
             Q(dropoff_date__gte=pickup_date, dropoff_time__gte=pickup_time)) |
            (Q(pickup_date__lte=dropoff_date, pickup_time__lte=dropoff_time) &
             Q(dropoff_date__gte=dropoff_date, dropoff_time__gte=pickup_time)) |
            (Q(pickup_date__gte=pickup_date, pickup_time__gte=pickup_time) &
             Q(dropoff_date__lte=dropoff_date, dropoff_time__lte=dropoff_time))
        ).values_list('vehicle_id', flat=True)
        # Exclude booked vehicles from available vehicles
        available_vehicles = Vehicle.objects.exclude(id__in=booked_vehicle_ids)
        context = {
            'pickup_date': pickup_date,
            'pickup_time': pickup_time,
            'dropoff_date': dropoff_date,
            'dropoff_time': dropoff_time,
            'available_vehicles': available_vehicles,
        }
        return render(request, 'book_vehicle.html', context)
    # Return a rendered template or an HttpResponse object
    return render(request, 'book_vehicle.html')

def book_vehicle_view(request):
    vehicles = Vehicle.objects.all()
    booked_vehicles = Booking.objects.values_list('vehicle_id', flat=True)
    return render(request, 'book_vehicle.html', {'vehicles': vehicles, 'booked_vehicles': booked_vehicles})

def check_availability(request):
    if request.method == 'POST':
        pickup_date = request.POST.get('pickup_date')
        pickup_time = request.POST.get('pickup_time')
        dropoff_date = request.POST.get('dropoff_date')
        dropoff_time = request.POST.get('dropoff_time')

        # Combine into datetime objects
        pickup_datetime = datetime.strptime(f"{pickup_date} {pickup_time}", "%Y-%m-%d %H:%M:%S")
        dropoff_datetime = datetime.strptime(f"{dropoff_date} {dropoff_time}", "%Y-%m-%d %H:%M:%S")

        # Get vehicle IDs that are already booked for *any* overlapping time
        overlapping_bookings = Booking.objects.filter(
            Q(pickup_date__lte=dropoff_date) & Q(dropoff_date__gte=pickup_date)
        )

        booked_vehicle_ids = overlapping_bookings.values_list('vehicle_id', flat=True)

        # Now get vehicles that are NOT booked and are available in the given period
        available_vehicles = Vehicle.objects.exclude(id__in=booked_vehicle_ids).filter(
            available_from__lte=pickup_date,
            available_to__gte=dropoff_date
        )

        context = {
            'pickup_date': pickup_date,
            'pickup_time': pickup_time,
            'dropoff_date': dropoff_date,
            'dropoff_time': dropoff_time,
            'available_vehicles': available_vehicles,
        }

        return render(request, 'book_vehicle.html', context)

    return HttpResponse("Invalid request method. Please use POST.")

def email_verified(request):
    try:
        booking = Booking.objects.latest('id')
        email = booking.customer_email

        # Generate a random verification code
        verification_code = random.randint(100000, 999999)

        # Store the verification code in the session
        request.session['verification_code'] = verification_code
        request.session['email'] = email  

        # Send the verification code to the customer's email
        subject = 'Email Verification'
        message = f'Dear Customer,\n\nYour verification code is: {verification_code}\n\nPlease enter this code on the email verification page to verify your email address.\n\nBest regards,\n[Your Name]'
        from_email = 'athulyasanthosh800@gmail.com'
        to_email = email

        # Use Gmail's SMTP server
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(from_email, 'qzsr inrx hikx kqhf')  # Replace with your actual App Password

        msg = MIMEText(message)
        msg['Subject'] = subject
        msg['From'] = from_email
        msg['To'] = to_email

        server.sendmail(from_email, to_email, msg.as_string())
        server.quit()

        print("Email sent successfully")

        return render(request, 'email_verified.html', {'email': email, 'verification_code': verification_code})
    except Booking.DoesNotExist:
        return HttpResponse("Booking not found")
    
def verify_email(request):
    if request.method == 'POST':
        verification_code = request.POST.get('verification_code')

        stored_code = request.session.get('verification_code')
        email = request.session.get('email')

        if verification_code == str(stored_code):  
            booking = Booking.objects.filter(customer_email=email).order_by('-id').first()

            if booking:  # Ensure booking exists
                booking.status = 'verified'
                booking.save()
                return redirect('booking_success', booking_id=booking.id)  # ✅ Correctly pass booking_id
            else:
                return HttpResponse("No booking found for this email.")

        else:
            return render(request, 'email_verified.html', {'error': 'Invalid verification code', 'email': email})

    return HttpResponse("Invalid request method. Please use POST.")

def booking_success(request, booking_id):  # ✅ Accepts booking_id correctly
    booking = get_object_or_404(Booking, id=booking_id)
    fixed_amount = 500

    return render(request, 'booking_success.html', {
        'booking': booking,
        'fixed_amount': fixed_amount,
    })

def front_page(request):
    return render(request, 'front.html')

def front_view(request):
    front(request)
    return redirect('front')

def process_booking(request):
    if request.method == 'POST':
        vehicle_ids = request.POST.getlist('vehicle_ids')
        customer_name = request.POST.get('customer_name')
        customer_contact = request.POST.get('customer_contact')
        customer_email = request.POST.get('customer_email')
        number_of_passengers = request.POST.get('number_of_passengers')
        pickup_location = request.POST.get('pickup_location')
        dropoff_location = request.POST.get('dropoff_location')
        pickup_date = request.POST.get('pickup_date')
        pickup_time = request.POST.get('pickup_time')
        dropoff_date = request.POST.get('dropoff_date')
        dropoff_time = request.POST.get('dropoff_time')

        # Check if the vehicle is already booked for the same date and time
        for vehicle_id in vehicle_ids:
            if Booking.objects.filter(vehicle_id=vehicle_id, pickup_date=pickup_date, pickup_time=pickup_time, dropoff_date=dropoff_date, dropoff_time=dropoff_time).exists():
                return JsonResponse({'message': 'Vehicle is already booked for the same date and time.'}, status=400)

        try:
            for vehicle_id in vehicle_ids:
                vehicle = Vehicle.objects.get(id=vehicle_id)
                booking = Booking(
                    vehicle=vehicle,
                    customer_name=customer_name,
                    customer_contact=customer_contact,
                    customer_email=customer_email,
                    number_of_passengers=number_of_passengers,
                    pickup_location=pickup_location,
                    dropoff_location=dropoff_location,
                    pickup_date=pickup_date,
                    pickup_time=pickup_time,
                    dropoff_date=dropoff_date,
                    dropoff_time=dropoff_time,
                )
                booking.save()

                # Insert booking details into BookingApproval table
                booking_approval = BookingApproval(
                    booking_id=booking,
                    approved=False,
                    rejected=False,
                    admin_comment=""
                )
                booking_approval.save()

            return redirect('email_verified')

        except Vehicle.DoesNotExist:
            return JsonResponse({'message': 'Vehicle not found'}, status=404)

        except Exception as e:
            return JsonResponse({'message': 'Booking failed', 'error': str(e)}, status=500)

    return HttpResponse("Invalid request method. Please use POST.")

def payment_details(request):
    payments = Payment.objects.all()  # Fetch all payment records
    return render(request, 'payment_details.html', {'payments': payments})


def approve_booking_list(request):
    """ Retrieves bookings pending approval. """
    bookings = BookingApproval.objects.filter(approved=False, rejected=False).select_related('booking_id')
    return render(request, 'approve_booking.html', {'bookings': bookings, 'csrf_token': get_token(request)})

