from django.contrib import admin
from django.utils.html import format_html
from .models import Patient, Staff


@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    list_display = ['get_staff_name', 'role', 'department', 'is_active', 'date_joined']
    list_filter = ['role', 'is_active', 'date_joined']
    search_fields = ['user__first_name', 'user__last_name', 'user__username', 'department']
    
    fieldsets = (
        ('User Information', {
            'fields': ('user', 'role', 'department', 'is_active')
        }),
        ('Timestamps', {
            'fields': ('date_joined',),
            'classes': ('collapse',)
        }),
    )

    def get_staff_name(self, obj):
        return obj.user.get_full_name() or obj.user.username
    get_staff_name.short_description = 'Staff Name'


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = [
        'ticket_number',
        'name',
        'phone',
        'queue_number',
        'status_badge',
        'priority',
        'is_emergency_badge',
        'served_by',
        'get_wait_time_display',
        'time_joined'
    ]
    
    list_filter = [
        'status',
        'is_emergency',
        'time_joined',
        'priority',
        'served_by'
    ]
    
    search_fields = [
        'name',
        'phone',
        'ticket_number',
        'email',
        'insurance_id'
    ]
    
    readonly_fields = [
        'ticket_number',
        'queue_number',
        'time_joined',
        'time_served',
        'time_completed',
        'get_wait_time_display',
        'served_by'
    ]
    
    fieldsets = (
        ('Personal Information', {
            'fields': ('name', 'phone', 'email', 'age', 'insurance_id')
        }),
        ('Queue Information', {
            'fields': ('ticket_number', 'queue_number', 'priority', 'is_emergency')
        }),
        ('Medical Information', {
            'fields': ('problem', 'notes')
        }),
        ('Status & Timeline', {
            'fields': ('status', 'served_by', 'time_joined', 'time_served', 'time_completed', 'get_wait_time_display'),
        }),
    )
    
    actions = [
        'mark_as_served',
        'mark_as_completed',
        'mark_as_no_show',
        'set_as_emergency',
        'unset_as_emergency'
    ]
    
    ordering = ['-time_joined']
    
    def status_badge(self, obj):
        """Display status as colored badge"""
        colors = {
            'Waiting': '#FFC107',
            'Served': '#17A2B8',
            'Completed': '#28A745',
            'No-Show': '#DC3545'
        }
        color = colors.get(obj.status, '#6C757D')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 5px 10px; border-radius: 4px; font-weight: bold;">{}</span>',
            color,
            obj.status
        )
    status_badge.short_description = 'Status'
    
    def is_emergency_badge(self, obj):
        """Display emergency status"""
        if obj.is_emergency:
            return format_html(
                '<span style="background-color: #DC3545; color: white; padding: 5px 10px; border-radius: 4px; font-weight: bold;">⚠ EMERGENCY</span>'
            )
        return '—'
    is_emergency_badge.short_description = 'Emergency'
    
    def get_wait_time_display(self, obj):
        """Display wait time"""
        wait_time = obj.get_wait_time()
        return f"{wait_time} minutes"
    get_wait_time_display.short_description = 'Wait Time'
    
    def mark_as_served(self, request, queryset):
        """Action to mark patients as served"""
        updated = 0
        for patient in queryset:
            if patient.status == 'Waiting':
                patient.mark_as_served()
                patient.served_by = request.user
                patient.save()
                updated += 1
        self.message_user(request, f'{updated} patient(s) marked as served.')
    mark_as_served.short_description = 'Mark selected as Served'
    
    def mark_as_completed(self, request, queryset):
        """Action to mark patients as completed"""
        updated = 0
        for patient in queryset:
            patient.mark_as_completed()
            updated += 1
        self.message_user(request, f'{updated} patient(s) marked as completed.')
    mark_as_completed.short_description = 'Mark selected as Completed'
    
    def mark_as_no_show(self, request, queryset):
        """Action to mark patients as no-show"""
        updated = 0
        for patient in queryset:
            if patient.status == 'Waiting':
                patient.mark_as_no_show()
                updated += 1
        self.message_user(request, f'{updated} patient(s) marked as no-show.')
    mark_as_no_show.short_description = 'Mark selected as No-Show'
    
    def set_as_emergency(self, request, queryset):
        """Action to mark patients as emergency"""
        updated = queryset.update(is_emergency=True)
        self.message_user(request, f'{updated} patient(s) marked as emergency.')
    set_as_emergency.short_description = 'Mark as Emergency'
    
    def unset_as_emergency(self, request, queryset):
        """Action to unmark patients as emergency"""
        updated = queryset.update(is_emergency=False)
        self.message_user(request, f'{updated} patient(s) unmarked as emergency.')
    unset_as_emergency.short_description = 'Unmark as Emergency'