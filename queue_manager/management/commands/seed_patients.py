from django.core.management.base import BaseCommand
from django.utils import timezone
from queue_manager.models import Patient
import random


class Command(BaseCommand):
    help = 'Seed the database with sample patient data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--count',
            type=int,
            default=10,
            help='Number of sample patients to create'
        )

    def handle(self, *args, **options):
        count = options['count']
        
        # Clear existing data
        Patient.objects.all().delete()
        
        first_names = ['John', 'Mary', 'James', 'Patricia', 'Michael', 'Jennifer', 
                      'David', 'Linda', 'Robert', 'Barbara', 'Ali', 'Fatima',
                      'Ahmed', 'Aisha', 'Mohamed', 'Zainab']
        last_names = ['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia',
                     'Miller', 'Davis', 'Rodriguez', 'Martinez', 'Mwangi', 'Kipchoge',
                     'Hassan', 'Okafor', 'Koech', 'Wanjiru']
        
        problems = [
            'Fever and cough',
            'Headache and dizziness',
            'Back pain',
            'General checkup',
            'Flu symptoms',
            'Stomach pain',
            'Allergies',
            'Blood pressure check',
            'Consultation'
        ]
        
        statuses = ['Waiting', 'Served', 'Completed']
        
        for i in range(count):
            name = f"{random.choice(first_names)} {random.choice(last_names)}"
            phone = f"07{random.randint(10000000, 99999999)}"
            queue_number = i + 1
            ticket_number = f"TKT-2026-{queue_number:05d}"
            problem = random.choice(problems)
            status = random.choice(statuses)
            priority = random.randint(0, 3)
            is_emergency = random.choice([True, False]) if priority == 3 else False
            
            patient = Patient.objects.create(
                name=name,
                phone=phone,
                email=f"{name.lower().replace(' ', '.')}@example.com",
                age=random.randint(18, 85),
                queue_number=queue_number,
                ticket_number=ticket_number,
                problem=problem,
                status=status,
                priority=priority,
                is_emergency=is_emergency,
                insurance_id=f"INS-{random.randint(100000, 999999)}" if random.choice([True, False]) else '',
            )
            
            # Add some randomness to timestamps for past data
            if status in ['Served', 'Completed']:
                time_joined = timezone.now() - timezone.timedelta(hours=random.randint(1, 24))
                time_served = time_joined + timezone.timedelta(minutes=random.randint(5, 60))
                
                patient.time_joined = time_joined
                patient.time_served = time_served
                
                if status == 'Completed':
                    patient.time_completed = time_served + timezone.timedelta(minutes=random.randint(1, 30))
                
                patient.save()
            
            self.stdout.write(self.style.SUCCESS(f'Created patient: {patient}'))
        
        self.stdout.write(self.style.SUCCESS(f'\nSuccessfully created {count} sample patients!'))
