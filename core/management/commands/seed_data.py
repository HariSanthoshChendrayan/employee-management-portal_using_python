from datetime import date, timedelta
from django.core.management.base import BaseCommand
from core.models import User, Department, LeaveRequest, TaskAssignment

class Command(BaseCommand):
    help = "Seeds database with demo departments, users for each role, leaves, and tasks"

    def handle(self, *args, **options):
        self.stdout.write("Starting database seeding...")

        # Clear existing demo objects
        TaskAssignment.objects.all().delete()
        LeaveRequest.objects.all().delete()
        User.objects.all().delete()
        Department.objects.all().delete()

        # 1. Departments
        eng = Department.objects.create(
            name="Engineering & Technology",
            code="ENG",
            description="Software engineering, infrastructure, and technical architecture."
        )
        hr_dept = Department.objects.create(
            name="People Operations & HR",
            code="HR",
            description="Talent acquisition, employee welfare, compensation, and onboarding."
        )
        mkt = Department.objects.create(
            name="Marketing & Communications",
            code="MKT",
            description="Brand awareness, performance marketing, and client communications."
        )
        prd = Department.objects.create(
            name="Product & Design",
            code="PRD",
            description="User research, product strategy, and UI/UX design."
        )

        # 2. Users
        # ADMIN
        admin = User.objects.create_superuser(
            username="admin",
            email="admin@company.com",
            password="Password123!",
            first_name="Arthur",
            last_name="Admin",
            role=User.Role.ADMIN,
            department=eng,
            designation="Chief Technology Officer & Admin",
            phone="+1 555-0101",
            address="100 Enterprise Way, Suite 400",
            emergency_contact="Claire Admin (Spouse)",
            emergency_phone="+1 555-0199",
            salary=150000.00,
            joining_date=date(2022, 1, 10),
            bio="System administrator and technology head with full operational authority."
        )

        # HR
        hr_sarah = User.objects.create_user(
            username="hr_sarah",
            email="sarah.hr@company.com",
            password="Password123!",
            first_name="Sarah",
            last_name="Jenkins",
            role=User.Role.HR,
            department=hr_dept,
            designation="HR Business Partner",
            phone="+1 555-0102",
            address="250 Maple Street, Apt 3B",
            emergency_contact="Mark Jenkins (Brother)",
            emergency_phone="+1 555-0198",
            salary=92000.00,
            joining_date=date(2023, 3, 15),
            bio="Lead HR specialist managing onboarding, policies, and employee records."
        )

        # MANAGER
        mgr_david = User.objects.create_user(
            username="mgr_david",
            email="david.mgr@company.com",
            password="Password123!",
            first_name="David",
            last_name="Miller",
            role=User.Role.MANAGER,
            department=eng,
            designation="Engineering Team Lead",
            phone="+1 555-0103",
            address="742 Evergreen Terrace",
            emergency_contact="Linda Miller (Mother)",
            emergency_phone="+1 555-0197",
            salary=115000.00,
            joining_date=date(2023, 6, 1),
            bio="Engineering team lead overseeing core application development and team deliverables."
        )

        # EMPLOYEE 1 (In David's team)
        emp_alex = User.objects.create_user(
            username="emp_alex",
            email="alex.emp@company.com",
            password="Password123!",
            first_name="Alex",
            last_name="Carter",
            role=User.Role.EMPLOYEE,
            department=eng,
            manager=mgr_david,  # Managed by David!
            designation="Senior Backend Engineer",
            phone="+1 555-0104",
            address="88 Silicon Boulevard, Apt 12",
            emergency_contact="Rachel Carter (Sister)",
            emergency_phone="+1 555-0196",
            salary=98000.00,
            joining_date=date(2024, 1, 15),
            bio="Specializing in Django, distributed APIs, and database performance optimization."
        )

        # EMPLOYEE 2 (In David's team)
        emp_emma = User.objects.create_user(
            username="emp_emma",
            email="emma.emp@company.com",
            password="Password123!",
            first_name="Emma",
            last_name="Watson",
            role=User.Role.EMPLOYEE,
            department=eng,
            manager=mgr_david,  # Managed by David!
            designation="Frontend Developer",
            phone="+1 555-0105",
            address="15 Riverdale Avenue",
            emergency_contact="George Watson (Father)",
            emergency_phone="+1 555-0195",
            salary=84000.00,
            joining_date=date(2024, 4, 10),
            bio="Passionate about UI/UX design systems and responsive web applications."
        )

        # EMPLOYEE 3 (NOT in David's team - in Marketing)
        emp_john = User.objects.create_user(
            username="emp_john",
            email="john.emp@company.com",
            password="Password123!",
            first_name="John",
            last_name="Doe",
            role=User.Role.EMPLOYEE,
            department=mkt,
            manager=None,  # Outside David's team!
            designation="Digital Marketing Specialist",
            phone="+1 555-0106",
            address="404 Elm Street",
            emergency_contact="Alice Doe (Spouse)",
            emergency_phone="+1 555-0194",
            salary=72000.00,
            joining_date=date(2024, 5, 20),
            bio="Running performance campaigns, content strategy, and SEO optimization."
        )

        # 3. Leave Requests
        today = date.today()
        # Alex (David's team) - Pending Sick Leave
        LeaveRequest.objects.create(
            employee=emp_alex,
            leave_type=LeaveRequest.LeaveType.SICK,
            start_date=today + timedelta(days=2),
            end_date=today + timedelta(days=3),
            reason="Recovering from viral flu and fever.",
            status=LeaveRequest.Status.PENDING
        )

        # Emma (David's team) - Approved Annual Leave
        LeaveRequest.objects.create(
            employee=emp_emma,
            leave_type=LeaveRequest.LeaveType.ANNUAL,
            start_date=today + timedelta(days=14),
            end_date=today + timedelta(days=20),
            reason="Annual family vacation planned in advance.",
            status=LeaveRequest.Status.APPROVED,
            reviewed_by=mgr_david,
            review_comment="Approved. Have a great vacation with family!"
        )

        # John (Marketing team) - Pending Casual Leave (David CANNOT approve this, only Admin or HR!)
        LeaveRequest.objects.create(
            employee=emp_john,
            leave_type=LeaveRequest.LeaveType.CASUAL,
            start_date=today + timedelta(days=5),
            end_date=today + timedelta(days=6),
            reason="Attending my cousin's wedding ceremony.",
            status=LeaveRequest.Status.PENDING
        )

        # 4. Tasks
        TaskAssignment.objects.create(
            title="Implement OAuth2 Single Sign-On",
            description="Integrate Google & GitHub OAuth2 providers for employee sign-in.",
            assigned_to=emp_alex,
            assigned_by=mgr_david,
            priority=TaskAssignment.Priority.HIGH,
            status=TaskAssignment.Status.IN_PROGRESS,
            due_date=today + timedelta(days=7)
        )

        TaskAssignment.objects.create(
            title="Design System Component Audit",
            description="Review all buttons, modals, and input fields to ensure consistency across the application.",
            assigned_to=emp_emma,
            assigned_by=mgr_david,
            priority=TaskAssignment.Priority.MEDIUM,
            status=TaskAssignment.Status.TODO,
            due_date=today + timedelta(days=10)
        )

        TaskAssignment.objects.create(
            title="Q4 Product Launch Campaign",
            description="Prepare promotional email sequences, landing page copy, and social media announcements.",
            assigned_to=emp_john,
            assigned_by=admin,
            priority=TaskAssignment.Priority.URGENT,
            status=TaskAssignment.Status.IN_PROGRESS,
            due_date=today + timedelta(days=4)
        )

        self.stdout.write(self.style.SUCCESS("Demo database successfully seeded with all 4 roles!"))
