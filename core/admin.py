from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Department, LeaveRequest, TaskAssignment

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'created_at')
    search_fields = ('name', 'code')

@admin.register(User)
class CustomUserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'get_full_name', 'role', 'department', 'designation', 'manager', 'is_active')
    list_filter = ('role', 'department', 'is_active')
    search_fields = ('username', 'first_name', 'last_name', 'email', 'designation')
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('EMS Role & Organization', {
            'fields': ('role', 'department', 'designation', 'manager', 'salary', 'joining_date')
        }),
        ('Personal Details', {
            'fields': ('phone', 'address', 'emergency_contact', 'emergency_phone', 'bio')
        }),
    )

@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ('employee', 'leave_type', 'start_date', 'end_date', 'status', 'reviewed_by')
    list_filter = ('status', 'leave_type')
    search_fields = ('employee__username', 'reason')

@admin.register(TaskAssignment)
class TaskAssignmentAdmin(admin.ModelAdmin):
    list_display = ('title', 'assigned_to', 'assigned_by', 'priority', 'status', 'due_date')
    list_filter = ('priority', 'status')
    search_fields = ('title', 'assigned_to__username')
