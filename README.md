# Employee Management System (EMS) with Role-Based Access Control (RBAC)

A modern full-stack Employee Management System built with Django and Tailwind CSS featuring strict Role-Based Access Control across 4 distinct organizational roles.

---

## 🔐 Role-Based Access Control Hierarchy

| Role | Scope | Key Permissions & Capabilities |
| :--- | :--- | :--- |
| **👑 Admin** | **Manage Everything** | • Full system and organizational authority<br>• View, edit, promote, and delete all staff records<br>• Create and configure company departments<br>• Approve or reject any company leave request<br>• Assign tasks across all departments<br>• Access Django administration console (`/admin/`) |
| **💼 HR** | **Manage Employee Details** | • Full company-wide staff directory visibility<br>• Onboard new employees & manage professional details<br>• Update departments, designations, joining dates, and salaries<br>• Review company leave requests<br>• *Security restriction*: Cannot delete or alter Admin credentials |
| **👥 Manager** | **Manage Only Their Team** | • View roster exclusively composed of their direct reports (`manager == self`)<br>• Review and approve/reject leave requests from their direct reports<br>• Assign and track tasks for their team members<br>• *Security restriction*: Strictly blocked from viewing or managing employees outside their team |
| **👤 Employee** | **View & Manage Only Own Details** | • Personal dashboard with profile card, leave tracker, and task list<br>• Update personal contact, address, emergency contact, and bio<br>• Apply for leaves (Casual, Sick, Annual, Emergency) and track status<br>• Update status of assigned tasks (To Do &rarr; In Progress &rarr; Completed)<br>• *Security restriction*: Blocked from viewing other employee profiles or changing salary/role/department |

---

## 🚀 Quick Start

### 1. Run the Development Server
```bash
python manage.py runserver
```
Then navigate in your browser to: **http://127.0.0.1:8000/**

---

## 👥 Pre-Configured Demo Accounts

The database comes pre-seeded with realistic test accounts for every role:

| Role | Username | Password | Purpose / Team |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `Password123!` | System administrator with full control |
| **HR** | `hr_sarah` | `Password123!` | HR Lead managing staff details |
| **Manager** | `mgr_david` | `Password123!` | Engineering Lead managing Alex & Emma |
| **Employee** | `emp_alex` | `Password123!` | Senior Engineer in David's team |
| **Employee** | `emp_emma` | `Password123!` | Frontend Developer in David's team |
| **Employee** | `emp_john` | `Password123!` | Marketing Specialist (Outside David's team) |

> **Tip:** The sign-in page (`/signin/`) has **one-click demo login buttons** that automatically populate credentials for each role!

---

## 🔒 Security & RBAC Enforcement Architecture

1. **Custom User Model (`core.models.User`)**:
   - Built on `AbstractUser` with typed choices `Role.ADMIN`, `Role.HR`, `Role.MANAGER`, `Role.EMPLOYEE`.
   - Object-level permission checker `can_manage_employee(target)` and `can_view_employee(target)`.
   - Dynamic query scope resolver `get_accessible_employees()`.

2. **View-Level Protection (`core.permissions`)**:
   - `@role_required(*allowed_roles)`: Decorator protecting routes by role tier.
   - Unauthorized attempts redirect safely to `/dashboard/` with an alert message.

3. **Contextual UI Adaptation**:
   - Navigation links adapt automatically to the logged-in user's role.
   - Status indicators clearly display current role and scope of permissions.
   - Forms selectively render permitted fields (e.g., self-service form vs. HR form vs. Admin form).

---

## 🧪 Running the Automated Test Suite

A comprehensive test suite with 15 test cases validates all RBAC boundaries and authentication flows:
```bash
python manage.py test
```
All tests verify role-based restrictions, object-level isolation, and access control policies.
