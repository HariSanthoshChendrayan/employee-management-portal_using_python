from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q

from .models import User, Department, LeaveRequest, TaskAssignment
from .forms import (
    SignUpForm, SignInForm, AdminEmployeeForm, HREmployeeForm,
    EmployeeSelfUpdateForm, LeaveRequestForm, LeaveActionForm,
    TaskForm, DepartmentForm
)
from .permissions import role_required, admin_only, hr_or_admin, manager_or_admin


# ==========================================================
# AUTHENTICATION VIEWS
# ==========================================================

def signin_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = SignInForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user is not None:
                if user.is_active:
                    login(request, user)
                    messages.success(request, f"Welcome back, {user.get_full_name() or user.username}! Logged in as {user.get_role_display()}.")
                    return redirect('dashboard')
                else:
                    messages.error(request, "This account is inactive. Please contact your administrator.")
            else:
                messages.error(request, "Invalid username or password.")
    else:
        form = SignInForm()

    return render(request, 'auth/signin.html', {'form': form})


def signup_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Account created successfully! Welcome to EMS as {user.get_role_display()}.")
            return redirect('dashboard')
        else:
            messages.error(request, "Please correct the errors in the form below.")
    else:
        form = SignUpForm()

    departments = Department.objects.all()
    return render(request, 'auth/signup.html', {'form': form, 'departments': departments})


def signout_view(request):
    logout(request)
    messages.info(request, "You have been logged out safely.")
    return redirect('signin')


# ==========================================================
# DASHBOARD
# ==========================================================

@login_required
def dashboard_view(request):
    user = request.user
    context = {'user': user}

    if user.is_admin_user:
        context['role_title'] = "Admin Console"
        context['stats'] = {
            'total_employees': User.objects.count(),
            'total_departments': Department.objects.count(),
            'pending_leaves': LeaveRequest.objects.filter(status=LeaveRequest.Status.PENDING).count(),
            'total_tasks': TaskAssignment.objects.count(),
            'role_counts': {
                'Admin': User.objects.filter(role=User.Role.ADMIN).count(),
                'HR': User.objects.filter(role=User.Role.HR).count(),
                'Manager': User.objects.filter(role=User.Role.MANAGER).count(),
                'Employee': User.objects.filter(role=User.Role.EMPLOYEE).count(),
            }
        }
        context['recent_employees'] = User.objects.select_related('department', 'manager').order_by('-date_joined')[:6]
        context['pending_leaves_list'] = LeaveRequest.objects.filter(status=LeaveRequest.Status.PENDING).select_related('employee')[:5]
        context['recent_tasks'] = TaskAssignment.objects.select_related('assigned_to', 'assigned_by').order_by('-created_at')[:5]

    elif user.is_hr_user:
        context['role_title'] = "HR Management Portal"
        context['stats'] = {
            'total_employees': User.objects.count(),
            'departments_count': Department.objects.count(),
            'pending_leaves': LeaveRequest.objects.filter(status=LeaveRequest.Status.PENDING).count(),
        }
        context['employees'] = User.objects.select_related('department', 'manager').order_by('first_name', 'last_name')[:10]
        context['pending_leaves_list'] = LeaveRequest.objects.filter(status=LeaveRequest.Status.PENDING).select_related('employee')[:8]

    elif user.is_manager_user:
        context['role_title'] = "Manager Team Portal"
        team_members = User.objects.filter(manager=user).select_related('department')
        team_member_ids = team_members.values_list('id', flat=True)

        context['team_members'] = team_members
        context['stats'] = {
            'team_size': team_members.count(),
            'team_pending_leaves': LeaveRequest.objects.filter(employee_id__in=team_member_ids, status=LeaveRequest.Status.PENDING).count(),
            'team_active_tasks': TaskAssignment.objects.filter(assigned_to_id__in=team_member_ids).exclude(status=TaskAssignment.Status.COMPLETED).count(),
        }
        context['team_pending_leaves_list'] = LeaveRequest.objects.filter(employee_id__in=team_member_ids, status=LeaveRequest.Status.PENDING).select_related('employee')[:6]
        context['team_tasks'] = TaskAssignment.objects.filter(assigned_to_id__in=team_member_ids).select_related('assigned_to')[:6]

    else:  # Employee
        context['role_title'] = "My Employee Workspace"
        context['my_leaves'] = LeaveRequest.objects.filter(employee=user).order_by('-created_at')[:5]
        context['my_tasks'] = TaskAssignment.objects.filter(assigned_to=user).order_by('-created_at')[:6]
        context['stats'] = {
            'pending_leaves': LeaveRequest.objects.filter(employee=user, status=LeaveRequest.Status.PENDING).count(),
            'approved_leaves': LeaveRequest.objects.filter(employee=user, status=LeaveRequest.Status.APPROVED).count(),
            'active_tasks': TaskAssignment.objects.filter(assigned_to=user).exclude(status=TaskAssignment.Status.COMPLETED).count(),
        }

    return render(request, 'dashboard/index.html', context)


# ==========================================================
# EMPLOYEE MANAGEMENT (RBAC ENFORCED)
# ==========================================================

@login_required
def employee_list_view(request):
    user = request.user
    
    # Permission check: Employees cannot view full roster
    if user.is_employee_user:
        messages.info(request, "Employees can only view and manage their own details.")
        return redirect('employee_detail', pk=user.id)

    # Scoped QuerySet based on Role
    if user.is_admin_user or user.is_hr_user:
        employees = User.objects.all().select_related('department', 'manager')
    elif user.is_manager_user:
        # Manager can ONLY see direct team members
        employees = User.objects.filter(manager=user).select_related('department', 'manager')
    else:
        employees = User.objects.filter(id=user.id)

    # Search & filters
    search_query = request.GET.get('q', '').strip()
    if search_query:
        employees = employees.filter(
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(designation__icontains=search_query) |
            Q(email__icontains=search_query)
        )

    dept_filter = request.GET.get('department')
    if dept_filter:
        employees = employees.filter(department_id=dept_filter)

    role_filter = request.GET.get('role')
    if role_filter:
        employees = employees.filter(role=role_filter)

    departments = Department.objects.all()

    return render(request, 'employees/list.html', {
        'employees': employees,
        'departments': departments,
        'search_query': search_query,
        'dept_filter': dept_filter,
        'role_filter': role_filter,
        'roles': User.Role.choices,
    })


@login_required
def employee_detail_view(request, pk):
    target = get_object_or_404(User.objects.select_related('department', 'manager'), pk=pk)
    user = request.user

    # STRICT RBAC CHECK: Can current user view this employee?
    if not user.can_view_employee(target):
        messages.error(request, "Security Restriction: You do not have permission to view other employees' records.")
        return redirect('dashboard')

    leaves = LeaveRequest.objects.filter(employee=target).order_by('-created_at')[:5]
    tasks = TaskAssignment.objects.filter(assigned_to=target).order_by('-created_at')[:5]

    can_edit = user.can_manage_employee(target)

    return render(request, 'employees/detail.html', {
        'target': target,
        'leaves': leaves,
        'tasks': tasks,
        'can_edit': can_edit,
    })


@login_required
def employee_edit_view(request, pk):
    target = get_object_or_404(User, pk=pk)
    user = request.user

    # STRICT RBAC CHECK: Can current user manage this employee?
    if not user.can_manage_employee(target):
        messages.error(request, f"Access Denied: Your role ({user.get_role_display()}) cannot edit details for {target.get_full_name() or target.username}.")
        return redirect('dashboard')

    # Select appropriate form based on user's role
    if user.is_admin_user:
        FormClass = AdminEmployeeForm
    elif user.is_hr_user:
        FormClass = HREmployeeForm
    elif user.is_manager_user:
        # Manager can update designated fields for team members
        FormClass = HREmployeeForm
    else:
        # Employee can only update own personal details
        FormClass = EmployeeSelfUpdateForm

    if request.method == 'POST':
        form = FormClass(request.POST, instance=target)
        if form.is_valid():
            form.save()
            messages.success(request, f"Details for {target.get_full_name() or target.username} successfully updated!")
            return redirect('employee_detail', pk=target.pk)
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = FormClass(instance=target)

    return render(request, 'employees/edit.html', {
        'form': form,
        'target': target,
        'is_self': (target.id == user.id)
    })


@login_required
@hr_or_admin
def employee_create_view(request):
    user = request.user
    
    if request.method == 'POST':
        if user.is_admin_user:
            form = AdminEmployeeForm(request.POST)
        else:
            form = HREmployeeForm(request.POST)

        if form.is_valid():
            new_emp = form.save(commit=False)
            # Default password for newly created employees
            new_emp.set_password('Password123!')
            if not user.is_admin_user:
                new_emp.role = User.Role.EMPLOYEE
            new_emp.save()
            messages.success(request, f"Employee {new_emp.get_full_name() or new_emp.username} created! Default password: Password123!")
            return redirect('employee_detail', pk=new_emp.pk)
        else:
            messages.error(request, "Failed to create employee. Please review form inputs.")
    else:
        if user.is_admin_user:
            form = AdminEmployeeForm()
        else:
            form = HREmployeeForm()

    return render(request, 'employees/create.html', {'form': form})


@login_required
@admin_only
def employee_delete_view(request, pk):
    target = get_object_or_404(User, pk=pk)
    if target.id == request.user.id:
        messages.error(request, "You cannot delete your own admin account.")
        return redirect('employee_list')

    if request.method == 'POST':
        name = target.get_full_name() or target.username
        target.delete()
        messages.success(request, f"Employee account {name} has been removed.")
        return redirect('employee_list')

    return render(request, 'employees/delete_confirm.html', {'target': target})


# ==========================================================
# LEAVE MANAGEMENT (RBAC ENFORCED)
# ==========================================================

@login_required
def leave_list_view(request):
    user = request.user

    if user.is_admin_user or user.is_hr_user:
        # Full company leaves
        leaves = LeaveRequest.objects.all().select_related('employee', 'reviewed_by')
    elif user.is_manager_user:
        # Direct reports' leaves only
        team_ids = User.objects.filter(manager=user).values_list('id', flat=True)
        leaves = LeaveRequest.objects.filter(Q(employee_id__in=team_ids) | Q(employee=user)).select_related('employee', 'reviewed_by')
    else:
        # Employee: only own leaves
        leaves = LeaveRequest.objects.filter(employee=user).select_related('employee', 'reviewed_by')

    status_filter = request.GET.get('status')
    if status_filter:
        leaves = leaves.filter(status=status_filter)

    return render(request, 'leaves/list.html', {
        'leaves': leaves,
        'status_filter': status_filter,
        'statuses': LeaveRequest.Status.choices,
    })


@login_required
def leave_create_view(request):
    user = request.user
    if request.method == 'POST':
        form = LeaveRequestForm(request.POST)
        if form.is_valid():
            leave = form.save(commit=False)
            leave.employee = user
            leave.status = LeaveRequest.Status.PENDING
            leave.save()
            messages.success(request, "Leave request submitted successfully!")
            return redirect('leave_list')
    else:
        form = LeaveRequestForm()

    return render(request, 'leaves/create.html', {'form': form})


@login_required
def leave_action_view(request, pk):
    leave = get_object_or_404(LeaveRequest.objects.select_related('employee'), pk=pk)
    user = request.user

    # RBAC Check: Who can approve/reject?
    can_review = False
    if user.is_admin_user or user.is_hr_user:
        can_review = True
    elif user.is_manager_user and leave.employee.manager_id == user.id:
        can_review = True

    if not can_review:
        messages.error(request, "Security Restriction: You do not have permission to approve/reject this leave request.")
        return redirect('leave_list')

    if request.method == 'POST':
        action = request.POST.get('action')
        comment = request.POST.get('review_comment', '')
        if action in ['APPROVE', 'REJECT']:
            leave.status = LeaveRequest.Status.APPROVED if action == 'APPROVE' else LeaveRequest.Status.REJECTED
            leave.reviewed_by = user
            leave.review_comment = comment
            leave.save()
            messages.success(request, f"Leave request marked as {leave.get_status_display()}.")
            return redirect('leave_list')

    return render(request, 'leaves/action.html', {'leave': leave})


# ==========================================================
# TASKS MANAGEMENT (RBAC ENFORCED)
# ==========================================================

@login_required
def task_list_view(request):
    user = request.user

    if user.is_admin_user:
        tasks = TaskAssignment.objects.all().select_related('assigned_to', 'assigned_by')
    elif user.is_manager_user:
        team_ids = User.objects.filter(manager=user).values_list('id', flat=True)
        tasks = TaskAssignment.objects.filter(Q(assigned_to_id__in=team_ids) | Q(assigned_by=user)).select_related('assigned_to', 'assigned_by')
    else:
        tasks = TaskAssignment.objects.filter(assigned_to=user).select_related('assigned_to', 'assigned_by')

    return render(request, 'tasks/list.html', {'tasks': tasks})


@login_required
def task_create_view(request):
    user = request.user
    if user.is_employee_user and not user.is_manager_user and not user.is_admin_user:
        messages.error(request, "Employees cannot assign tasks.")
        return redirect('task_list')

    if request.method == 'POST':
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.assigned_by = user
            
            # Managers can only assign to their team members
            if user.is_manager_user and not user.is_admin_user:
                if task.assigned_to.manager_id != user.id:
                    messages.error(request, "Managers can only assign tasks to their direct team members.")
                    return render(request, 'tasks/create.html', {'form': form})

            task.save()
            messages.success(request, "Task created and assigned!")
            return redirect('task_list')
    else:
        form = TaskForm()
        # Limit assignee choices if manager
        if user.is_manager_user and not user.is_admin_user:
            form.fields['assigned_to'].queryset = User.objects.filter(manager=user)

    return render(request, 'tasks/create.html', {'form': form})


@login_required
def task_status_update_view(request, pk):
    task = get_object_or_404(TaskAssignment, pk=pk)
    user = request.user

    # Assigned user, assigning manager, or admin can update status
    can_update = (
        task.assigned_to_id == user.id or
        task.assigned_by_id == user.id or
        user.is_admin_user or
        (user.is_manager_user and task.assigned_to.manager_id == user.id)
    )

    if not can_update:
        messages.error(request, "Permission denied for this task.")
        return redirect('task_list')

    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in TaskAssignment.Status.values:
            task.status = new_status
            task.save()
            messages.success(request, f"Task status updated to {task.get_status_display()}.")

    return redirect('task_list')


# ==========================================================
# DEPARTMENTS (ADMIN ONLY)
# ==========================================================

@login_required
@admin_only
def department_list_view(request):
    departments = Department.objects.annotate(emp_count=Count('employees'))
    return render(request, 'departments/list.html', {'departments': departments})


@login_required
@admin_only
def department_create_view(request):
    if request.method == 'POST':
        form = DepartmentForm(request.POST)
        if form.is_valid():
            dept = form.save()
            messages.success(request, f"Department '{dept.name}' created successfully!")
            return redirect('department_list')
    else:
        form = DepartmentForm()

    return render(request, 'departments/create.html', {'form': form})
