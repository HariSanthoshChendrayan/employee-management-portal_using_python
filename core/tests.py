from datetime import date, timedelta
from django.test import TestCase, Client
from django.urls import reverse
from core.models import User, Department, LeaveRequest, TaskAssignment

class RoleBasedAccessControlTests(TestCase):
    def setUp(self):
        self.client = Client()

        # Departments
        self.eng_dept = Department.objects.create(name="Engineering", code="ENG")
        self.mkt_dept = Department.objects.create(name="Marketing", code="MKT")

        # 1. Admin
        self.admin_user = User.objects.create_superuser(
            username="test_admin",
            email="admin@test.com",
            password="Password123!",
            role=User.Role.ADMIN,
            department=self.eng_dept
        )

        # 2. HR
        self.hr_user = User.objects.create_user(
            username="test_hr",
            email="hr@test.com",
            password="Password123!",
            role=User.Role.HR,
            department=self.eng_dept
        )

        # 3. Manager
        self.manager_user = User.objects.create_user(
            username="test_manager",
            email="manager@test.com",
            password="Password123!",
            role=User.Role.MANAGER,
            department=self.eng_dept
        )

        # 4. Employee in Manager's team
        self.team_emp = User.objects.create_user(
            username="test_team_emp",
            email="team_emp@test.com",
            password="Password123!",
            role=User.Role.EMPLOYEE,
            department=self.eng_dept,
            manager=self.manager_user,
            salary=80000.00
        )

        # 5. Employee outside Manager's team
        self.other_emp = User.objects.create_user(
            username="test_other_emp",
            email="other_emp@test.com",
            password="Password123!",
            role=User.Role.EMPLOYEE,
            department=self.mkt_dept,
            manager=None,
            salary=70000.00
        )

        # Leaves
        self.team_emp_leave = LeaveRequest.objects.create(
            employee=self.team_emp,
            leave_type=LeaveRequest.LeaveType.CASUAL,
            start_date=date.today() + timedelta(days=1),
            end_date=date.today() + timedelta(days=2),
            reason="Family event",
            status=LeaveRequest.Status.PENDING
        )

        self.other_emp_leave = LeaveRequest.objects.create(
            employee=self.other_emp,
            leave_type=LeaveRequest.LeaveType.SICK,
            start_date=date.today() + timedelta(days=1),
            end_date=date.today() + timedelta(days=2),
            reason="Flu",
            status=LeaveRequest.Status.PENDING
        )

    # -------------------------------------------------------------
    # AUTHENTICATION TESTS
    # -------------------------------------------------------------
    def test_signin_success(self):
        response = self.client.post(reverse('signin'), {
            'username': 'test_admin',
            'password': 'Password123!'
        })
        self.assertRedirects(response, reverse('dashboard'))

    def test_signin_invalid(self):
        response = self.client.post(reverse('signin'), {
            'username': 'test_admin',
            'password': 'WrongPassword'
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Invalid username or password")

    def test_signup_creates_account(self):
        response = self.client.post(reverse('signup'), {
            'username': 'new_user',
            'email': 'new@test.com',
            'first_name': 'New',
            'last_name': 'User',
            'role': User.Role.EMPLOYEE,
            'department': self.eng_dept.id,
            'phone': '1234567890',
            'password': 'Password123!',
            'confirm_password': 'Password123!'
        })
        self.assertRedirects(response, reverse('dashboard'))
        self.assertTrue(User.objects.filter(username='new_user').exists())

    # -------------------------------------------------------------
    # ADMIN PERMISSION TESTS (Manage everything)
    # -------------------------------------------------------------
    def test_admin_can_access_all_employees(self):
        self.client.login(username='test_admin', password='Password123!')
        response = self.client.get(reverse('employee_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'test_team_emp')
        self.assertContains(response, 'test_other_emp')

    def test_admin_can_manage_departments(self):
        self.client.login(username='test_admin', password='Password123!')
        response = self.client.post(reverse('department_create'), {
            'name': 'Finance',
            'code': 'FIN',
            'description': 'Finance and accounting.'
        })
        self.assertRedirects(response, reverse('department_list'))
        self.assertTrue(Department.objects.filter(code='FIN').exists())

    def test_admin_can_approve_any_leave(self):
        self.client.login(username='test_admin', password='Password123!')
        response = self.client.post(reverse('leave_action', args=[self.other_emp_leave.id]), {
            'action': 'APPROVE',
            'review_comment': 'Approved by admin'
        })
        self.assertRedirects(response, reverse('leave_list'))
        self.other_emp_leave.refresh_from_db()
        self.assertEqual(self.other_emp_leave.status, LeaveRequest.Status.APPROVED)

    # -------------------------------------------------------------
    # HR PERMISSION TESTS (Manage employee details)
    # -------------------------------------------------------------
    def test_hr_can_view_all_employees(self):
        self.client.login(username='test_hr', password='Password123!')
        response = self.client.get(reverse('employee_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'test_team_emp')
        self.assertContains(response, 'test_other_emp')

    def test_hr_can_edit_employee_details(self):
        self.client.login(username='test_hr', password='Password123!')
        response = self.client.post(reverse('employee_edit', args=[self.team_emp.id]), {
            'first_name': 'UpdatedAlex',
            'last_name': 'UpdatedCarter',
            'email': 'team_emp@test.com',
            'department': self.eng_dept.id,
            'designation': 'Staff Software Engineer',
            'salary': 105000.00,
            'phone': '555-9999'
        })
        self.assertRedirects(response, reverse('employee_detail', args=[self.team_emp.id]))
        self.team_emp.refresh_from_db()
        self.assertEqual(self.team_emp.first_name, 'UpdatedAlex')
        self.assertEqual(self.team_emp.designation, 'Staff Software Engineer')

    def test_hr_cannot_manage_admin(self):
        self.client.login(username='test_hr', password='Password123!')
        response = self.client.get(reverse('employee_edit', args=[self.admin_user.id]))
        # HR cannot manage Admin
        self.assertRedirects(response, reverse('dashboard'))

    # -------------------------------------------------------------
    # MANAGER PERMISSION TESTS (Manage ONLY their team)
    # -------------------------------------------------------------
    def test_manager_sees_only_their_team_in_roster(self):
        self.client.login(username='test_manager', password='Password123!')
        response = self.client.get(reverse('employee_list'))
        self.assertEqual(response.status_code, 200)
        # Should see their direct team member
        self.assertContains(response, 'test_team_emp')
        # Should NOT see employee from other team
        self.assertNotContains(response, 'test_other_emp')

    def test_manager_cannot_view_or_edit_outside_team(self):
        self.client.login(username='test_manager', password='Password123!')
        # Attempt to access outside team member detail
        response = self.client.get(reverse('employee_detail', args=[self.other_emp.id]))
        self.assertRedirects(response, reverse('dashboard'))

        # Attempt to edit outside team member
        response = self.client.get(reverse('employee_edit', args=[self.other_emp.id]))
        self.assertRedirects(response, reverse('dashboard'))

    def test_manager_can_approve_team_leave_only(self):
        self.client.login(username='test_manager', password='Password123!')
        # Can approve team member leave
        response = self.client.post(reverse('leave_action', args=[self.team_emp_leave.id]), {
            'action': 'APPROVE',
            'review_comment': 'Approved by your manager'
        })
        self.assertRedirects(response, reverse('leave_list'))
        self.team_emp_leave.refresh_from_db()
        self.assertEqual(self.team_emp_leave.status, LeaveRequest.Status.APPROVED)

        # Cannot approve non-team member leave
        response = self.client.post(reverse('leave_action', args=[self.other_emp_leave.id]), {
            'action': 'APPROVE',
            'review_comment': 'Hacked approval'
        })
        self.assertRedirects(response, reverse('leave_list'))
        self.other_emp_leave.refresh_from_db()
        self.assertEqual(self.other_emp_leave.status, LeaveRequest.Status.PENDING)

    # -------------------------------------------------------------
    # EMPLOYEE PERMISSION TESTS (View and manage ONLY their own details)
    # -------------------------------------------------------------
    def test_employee_cannot_view_other_employees_details(self):
        self.client.login(username='test_team_emp', password='Password123!')
        # Attempt to view other employee's detail
        response = self.client.get(reverse('employee_detail', args=[self.other_emp.id]))
        self.assertRedirects(response, reverse('dashboard'))

        # Attempt to edit other employee
        response = self.client.get(reverse('employee_edit', args=[self.other_emp.id]))
        self.assertRedirects(response, reverse('dashboard'))

    def test_employee_cannot_access_full_roster(self):
        self.client.login(username='test_team_emp', password='Password123!')
        response = self.client.get(reverse('employee_list'))
        # Should redirect to their own profile
        self.assertRedirects(response, reverse('employee_detail', args=[self.team_emp.id]))

    def test_employee_can_manage_only_own_details(self):
        self.client.login(username='test_team_emp', password='Password123!')
        response = self.client.post(reverse('employee_edit', args=[self.team_emp.id]), {
            'phone': '+1 555-7777',
            'address': 'New Home Address 101',
            'emergency_contact': 'Jane Carter (Mom)',
            'emergency_phone': '+1 555-8888',
            'bio': 'Updated personal bio.'
        })
        self.assertRedirects(response, reverse('employee_detail', args=[self.team_emp.id]))
        self.team_emp.refresh_from_db()
        self.assertEqual(self.team_emp.phone, '+1 555-7777')
        self.assertEqual(self.team_emp.emergency_contact, 'Jane Carter (Mom)')
        # Salary and role should be untouched
        self.assertEqual(float(self.team_emp.salary), 80000.00)
        self.assertEqual(self.team_emp.role, User.Role.EMPLOYEE)
