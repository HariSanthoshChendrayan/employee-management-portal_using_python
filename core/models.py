from django.db import models
from django.contrib.auth.models import AbstractUser

class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=10, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.code})"

    @property
    def employee_count(self):
        return self.employees.count()


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'Admin'
        HR = 'HR', 'HR'
        MANAGER = 'MANAGER', 'Manager'
        EMPLOYEE = 'EMPLOYEE', 'Employee'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.EMPLOYEE,
        help_text="Designated role for system permissions"
    )
    
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    emergency_contact = models.CharField(max_length=100, blank=True)
    emergency_phone = models.CharField(max_length=20, blank=True)
    bio = models.TextField(blank=True)

    # Professional & Organization details
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='employees'
    )
    designation = models.CharField(max_length=100, blank=True)
    manager = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='team_members'
    )
    salary = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    joining_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ['username']

    def __str__(self):
        full_name = self.get_full_name()
        display = full_name if full_name else self.username
        return f"{display} [{self.get_role_display()}]"

    @property
    def display_name(self):
        return self.get_full_name() or self.username

    @property
    def manager_name(self):
        if self.manager:
            return self.manager.get_full_name() or self.manager.username
        return "None"

    # Role check properties
    @property
    def is_admin_user(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    @property
    def is_hr_user(self):
        return self.role == self.Role.HR

    @property
    def is_manager_user(self):
        return self.role == self.Role.MANAGER

    @property
    def is_employee_user(self):
        return self.role == self.Role.EMPLOYEE

    # Object-level permission checker
    def can_manage_employee(self, target):
        """
        Admin: can manage all users.
        HR: can manage employee details across the organization (except Admin role).
        Manager: can manage ONLY employees in their direct team (where target.manager == self).
        Employee: can manage ONLY their own details (target.id == self.id).
        """
        if self.is_admin_user:
            return True
        if self.is_hr_user:
            return not target.is_admin_user
        if self.is_manager_user:
            return target.manager_id == self.id
        if self.is_employee_user:
            return target.id == self.id
        return False

    def can_view_employee(self, target):
        """
        Admin & HR: can view everyone.
        Manager: can view direct team members or themselves.
        Employee: can view only themselves.
        """
        if self.is_admin_user or self.is_hr_user:
            return True
        if self.is_manager_user:
            return target.id == self.id or target.manager_id == self.id
        return target.id == self.id

    def get_accessible_employees(self):
        """
        Returns QuerySet of employees this user is authorized to view/manage according to their role.
        """
        if self.is_admin_user or self.is_hr_user:
            return User.objects.all().select_related('department', 'manager')
        elif self.is_manager_user:
            # Manager sees direct reports
            return User.objects.filter(models.Q(manager=self) | models.Q(id=self.id)).select_related('department', 'manager')
        else:
            # Employee sees only their own profile
            return User.objects.filter(id=self.id).select_related('department', 'manager')


class LeaveRequest(models.Model):
    class LeaveType(models.TextChoices):
        SICK = 'SICK', 'Sick Leave'
        CASUAL = 'CASUAL', 'Casual Leave'
        ANNUAL = 'ANNUAL', 'Annual Paid Leave'
        EMERGENCY = 'EMERGENCY', 'Emergency Leave'

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending Review'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'

    employee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='leave_requests')
    leave_type = models.CharField(max_length=20, choices=LeaveType.choices, default=LeaveType.CASUAL)
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_leaves'
    )
    review_comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.employee.username} - {self.leave_type} ({self.status})"


class TaskAssignment(models.Model):
    class Priority(models.TextChoices):
        LOW = 'LOW', 'Low'
        MEDIUM = 'MEDIUM', 'Medium'
        HIGH = 'HIGH', 'High'
        URGENT = 'URGENT', 'Urgent'

    class Status(models.TextChoices):
        TODO = 'TODO', 'To Do'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        COMPLETED = 'COMPLETED', 'Completed'

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    assigned_to = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assigned_tasks')
    assigned_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_tasks')
    priority = models.CharField(max_length=20, choices=Priority.choices, default=Priority.MEDIUM)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.TODO)
    due_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} -> {self.assigned_to.username}"
