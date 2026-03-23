from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User


class Staff(models.Model):
    """Staff/Admin users managing the queue"""
    ROLE_CHOICES = [
        ('Receptionist', 'Receptionist'),
        ('Nurse', 'Nurse'),
        ('Doctor', 'Doctor'),
        ('Administrator', 'Administrator'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='staff_profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='Receptionist')
    department = models.CharField(max_length=50, blank=True)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Staff'
        ordering = ['user__first_name']

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} - {self.role}"


class Patient(models.Model):
    STATUS_CHOICES = [
        ('Waiting', 'Waiting'),
        ('Served', 'Served'),
        ('Completed', 'Completed'),
        ('No-Show', 'No-Show'),
    ]

    # Personal Information
    name = models.CharField(max_length=100, db_index=True)
    phone = models.CharField(max_length=20, unique=True)
    email = models.EmailField(blank=True, null=True)
    age = models.IntegerField(blank=True, null=True)
    
    # Queue Information
    queue_number = models.IntegerField(unique=True, db_index=True)
    ticket_number = models.CharField(max_length=20, unique=True, db_index=True, null=True, blank=True, default=None)
    
    # Medical Information
    problem = models.TextField()
    notes = models.TextField(blank=True)
    
    # Status Management
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='Waiting', db_index=True)
    priority = models.IntegerField(default=0, help_text="Higher number = Higher priority")
    served_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='patients_served')
    
    # Timestamps
    time_joined = models.DateTimeField(auto_now_add=True, db_index=True)
    time_served = models.DateTimeField(null=True, blank=True)
    time_completed = models.DateTimeField(null=True, blank=True)
    
    # Additional Info
    is_emergency = models.BooleanField(default=False)
    insurance_id = models.CharField(max_length=50, blank=True)
    
    class Meta:
        ordering = ['queue_number']
        verbose_name = 'Patient'
        verbose_name_plural = 'Patients'
        indexes = [
            models.Index(fields=['status', 'time_joined']),
            models.Index(fields=['queue_number', 'status']),
        ]

    def __str__(self):
        return f"#{self.ticket_number} - {self.name} ({self.status})"

    def get_wait_time(self):
        """Calculate wait time in minutes"""
        if self.time_served:
            wait_duration = self.time_served - self.time_joined
        else:
            wait_duration = timezone.now() - self.time_joined
        return int(wait_duration.total_seconds() / 60)

    def mark_as_served(self):
        """Mark patient as served"""
        self.status = 'Served'
        self.time_served = timezone.now()
        self.save()

    def mark_as_completed(self):
        """Mark patient as completed"""
        self.status = 'Completed'
        self.time_completed = timezone.now()
        self.save()

    def mark_as_no_show(self):
        """Mark patient as no-show"""
        self.status = 'No-Show'
        self.time_completed = timezone.now()
        self.save()

    @staticmethod
    def get_average_wait_time():
        """Calculate average wait time for served patients"""
        served_patients = Patient.objects.filter(
            status__in=['Served', 'Completed'],
            time_served__isnull=False
        )
        
        if not served_patients.exists():
            return 0
        
        total_wait_time = sum([
            (patient.time_served - patient.time_joined).total_seconds() 
            for patient in served_patients
        ])
        
        average_seconds = total_wait_time / served_patients.count()
        return int(average_seconds / 60)

    @staticmethod
    def get_current_waiting_count():
        """Get count of waiting patients"""
        return Patient.objects.filter(status='Waiting').count()
