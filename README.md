Hospital Management System

A simple and efficient web-based hospital management system built with Flask.

FEATURES
Admin Dashboard
 Manage doctors (add, edit, delete)
 Manage patients (edit, delete)
 View and manage all appointments
 View system statistics

Doctor Portal
 View assigned patients
 Manage appointments
 Add treatment records
 Mark appointments as completed

Patient Portal
 Register new account
 Search and view doctors by specialization
 Book appointments
 View appointment history
 Update profile information

TECHNOLOGIES USED
 Backend: Flask (Python)
 Database: SQLite with SQLAlchemy ORM
 Frontend: HTML, CSS, Jinja2 Templates

Default Admin Credentials
 Username: admin
 Password: admin123
 Role: admin

DATABASEMODELS
 User: Authentication (username, password, role)
 Doctor: Doctor information and specialization
 Patient: Patient demographics and contact info
 Appointment: Booking between patient and doctor
 Treatment: Medical records for appointments