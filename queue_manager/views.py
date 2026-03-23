from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse
from .models import Patient, Staff
from .forms import PatientRegistrationForm, StaffRegistrationForm, StaffProfileForm, StaffLoginForm
from .utils import generate_qr_for_patient


def home(request):
    return render(request, 'home.html')


def register_patient(request):
    if request.method == "POST":
        form = PatientRegistrationForm(request.POST)
        if form.is_valid():
            # Check if phone already exists in waiting queue
            phone = form.cleaned_data.get('phone')
            if Patient.objects.filter(phone=phone, status='Waiting').exists():
                messages.error(request, 'A patient with this phone number is already waiting.')
                return render(request, 'register_patient.html', {'form': form})
            
            # Get next queue and ticket numbers
            last_patient = Patient.objects.order_by('queue_number').last()
            queue_number = (last_patient.queue_number + 1) if last_patient else 1
            ticket_number = f"TKT-2026-{queue_number:05d}"
            
            # Create patient
            patient = form.save(commit=False)
            patient.queue_number = queue_number
            patient.ticket_number = ticket_number
            patient.status = 'Waiting'
            patient.save()
            
            messages.success(request, f'Successfully registered! Your ticket number is {ticket_number}')
            return redirect('patient_ticket', patient_id=patient.id)
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    else:
        form = PatientRegistrationForm()
    
    return render(request, 'register_patient.html', {'form': form})


def staff_login(request):
    if request.user.is_authenticated and hasattr(request.user, 'staff_profile'):
        return redirect('staff_dashboard')
    
    if request.method == 'POST':
        form = StaffLoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                # Check if user is staff
                if hasattr(user, 'staff_profile'):
                    auth_login(request, user)
                    messages.success(request, f'Welcome {user.get_full_name() or username}!')
                    return redirect('staff_dashboard')
                else:
                    messages.error(request, 'User account is not registered as staff.')
            else:
                messages.error(request, 'Invalid username or password.')
    else:
        form = StaffLoginForm()
    
    return render(request, 'staff_login.html', {'form': form})


def staff_register(request):
    if request.user.is_authenticated and hasattr(request.user, 'staff_profile'):
        return redirect('staff_dashboard')
    
    if request.method == 'POST':
        user_form = StaffRegistrationForm(request.POST)
        if user_form.is_valid():
            user = user_form.save()
            # Create staff profile (default role is Receptionist)
            Staff.objects.create(user=user, role='Receptionist')
            messages.success(request, 'Staff account created successfully! Please log in.')
            return redirect('staff_login')
    else:
        user_form = StaffRegistrationForm()
    
    return render(request, 'staff_register.html', {'form': user_form})


@login_required(login_url='staff_login')
def staff_dashboard(request):
    if not hasattr(request.user, 'staff_profile'):
        messages.error(request, 'You do not have staff access.')
        return redirect('home')
    
    staff = request.user.staff_profile
    patients_served = Patient.objects.filter(served_by=request.user)
    waiting_patients = Patient.objects.filter(status='Waiting').order_by('priority', '-time_joined')
    
    context = {
        'staff': staff,
        'patients_served': patients_served.count(),
        'waiting_patients': waiting_patients,
    }
    
    return render(request, 'staff_dashboard.html', context)


def queue_list(request):
    patients = Patient.objects.all().order_by('queue_number')
    current = Patient.objects.filter(status="Waiting").first()

    context = {
        "patients": patients,
        "current": current.queue_number if current else "None"
    }

    return render(request, 'queue_list.html', context)


def next_patient(request):
    patient = Patient.objects.filter(status="Waiting").first()

    if patient:
        patient.mark_as_served()
        patient.save()
        messages.success(request, f'Patient {patient.name} called.')

    return redirect('queue')


@login_required(login_url='staff_login')
def complete_patient(request, patient_id):
    if not hasattr(request.user, 'staff_profile'):
        messages.error(request, 'Only staff can complete patient.')
        return redirect('queue')
    
    try:
        patient = Patient.objects.get(id=patient_id)
        patient.mark_as_completed()
        messages.success(request, f'Patient {patient.name} marked as completed.')
    except Patient.DoesNotExist:
        messages.error(request, 'Patient not found.')
    
    return redirect('queue')


def staff_logout(request):
    auth_logout(request)
    messages.success(request, 'You have been logged out.')
    return redirect('home')


def patient_ticket(request, patient_id):
    """Display patient ticket with QR code"""
    patient = get_object_or_404(Patient, id=patient_id)
    
    # Check if patient's status is not waiting anymore (served/completed)
    if patient.status != 'Waiting' and patient.status != 'Served':
        messages.info(request, f'Your service has been {patient.status.lower()}.')
        return redirect('home')
    
    # Generate QR code
    qr_code = generate_qr_for_patient(patient)
    
    # Get current patient being served (if any)
    current_patient = Patient.objects.filter(status="Served").first()
    
    # Get queue position and patients ahead
    waiting_patients = Patient.objects.filter(status='Waiting').order_by('queue_number')
    queue_position = list(waiting_patients.values_list('id', flat=True)).index(patient.id) + 1 if patient.id in waiting_patients.values_list('id', flat=True) else None
    patients_ahead = queue_position - 1 if queue_position else 0
    
    context = {
        'patient': patient,
        'qr_code': qr_code,
        'current_patient': current_patient,
        'queue_position': queue_position,
        'patients_ahead': patients_ahead,
        'total_waiting': waiting_patients.count(),
    }
    
    return render(request, 'patient_ticket.html', context)


def queue_status_api(request, patient_id):
    """API endpoint for real-time queue status updates"""
    try:
        patient = Patient.objects.get(id=patient_id)
        
        # Get current queue info
        current_patient = Patient.objects.filter(status="Served").first()
        waiting_patients = Patient.objects.filter(status='Waiting').order_by('queue_number')
        
        # Calculate queue position
        queue_position = list(waiting_patients.values_list('id', flat=True)).index(patient.id) + 1 if patient.id in waiting_patients.values_list('id', flat=True) else 0
        patients_ahead = queue_position - 1 if queue_position > 0 else 0
        
        data = {
            'status': patient.status,
            'queue_position': queue_position,
            'patients_ahead': patients_ahead,
            'total_waiting': waiting_patients.count(),
            'current_patient_name': current_patient.name if current_patient else None,
            'current_patient_ticket': current_patient.ticket_number if current_patient else None,
        }
        
        return JsonResponse(data)
    except Patient.DoesNotExist:
        return JsonResponse({'error': 'Patient not found'}, status=404)


@login_required(login_url='staff_login')
def call_next_patient_with_audio(request):
    """Call next patient and generate audio announcement"""
    if not hasattr(request.user, 'staff_profile'):
        return JsonResponse({'error': 'Only staff can call next patient'}, status=403)
    
    patient = Patient.objects.filter(status="Waiting").first()
    
    if patient:
        patient.mark_as_served()
        patient.served_by = request.user
        patient.save()
        
        # Return response with patient info for audio
        return JsonResponse({
            'success': True,
            'ticket_number': patient.ticket_number,
            'patient_name': patient.name,
        })
    
    return JsonResponse({'success': False, 'message': 'No patients waiting'}, status=400)