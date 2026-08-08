from flask import Flask, render_template, request, redirect, url_for, session, flash
from models import db, User, Doctor, Patient, Appointment, Treatment
from datetime import datetime, date

app = Flask(__name__)

app.config['SECRET_KEY'] = 'secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hospital.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

def init_db():
    with app.app_context():
        db.create_all()
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(username='admin', password='admin123', role='admin')
            db.session.add(admin)
            db.session.commit()
            print("Admin user created: username=admin, password=admin123")

# Helper function to check login
def login_required(role=None):
    def decorator(f):
        def wrapper(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please login first', 'error')
                return redirect(url_for('login'))
            if role and session.get('role') != role:
                flash('Unauthorized access', 'error')
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        wrapper.__name__ = f.__name__
        return wrapper
    return decorator

# Authentication Routes
@app.route('/')
def index():
    if 'user_id' in session:
        role = session.get('role')
        if role == 'admin':
            return redirect(url_for('admin_dashboard'))
        elif role == 'doctor':
            return redirect(url_for('doctor_dashboard'))
        elif role == 'patient':
            return redirect(url_for('patient_dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')
        
        user = User.query.filter_by(username=username, role=role).first()
        
        if user and user.password == password:
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            flash(f'Welcome {username}!', 'success')
            
            if role == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif role == 'doctor':
                return redirect(url_for('doctor_dashboard'))
            elif role == 'patient':
                return redirect(url_for('patient_dashboard'))
        else:
            flash('Invalid credentials or role', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        name = request.form.get('name')
        age = request.form.get('age')
        gender = request.form.get('gender')
        phone = request.form.get('phone')
        email = request.form.get('email')
        address = request.form.get('address')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'error')
            return redirect(url_for('register'))
        
        user = User(username=username, password=password, role='patient')
        db.session.add(user)
        db.session.flush()
        
        patient = Patient(
            user_id=user.id,
            name=name,
            age=age,
            gender=gender,
            phone=phone,
            email=email,
            address=address
        )
        db.session.add(patient)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully', 'success')
    return redirect(url_for('login'))

# Admin Routes
@app.route('/admin/dashboard')
@login_required(role='admin')
def admin_dashboard():
    total_doctors = Doctor.query.filter_by(is_active=True).count()
    total_patients = Patient.query.count()
    total_appointments = Appointment.query.count()
    
    return render_template('admin_dashboard.html', 
                         total_doctors=total_doctors,
                         total_patients=total_patients,
                         total_appointments=total_appointments)

@app.route('/admin/doctors', methods=['GET', 'POST'])
@login_required(role='admin')
def admin_doctors():
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'add':
            username = request.form.get('username')
            password = request.form.get('password')
            name = request.form.get('name')
            specialization = request.form.get('specialization')
            phone = request.form.get('phone')
            email = request.form.get('email')
            
            if User.query.filter_by(username=username).first():
                flash('Username already exists', 'error')
                return redirect(url_for('admin_doctors'))
            
            user = User(username=username, password=password, role='doctor')
            db.session.add(user)
            db.session.flush()
            
            doctor = Doctor(
                user_id=user.id,
                name=name,
                specialization=specialization,
                phone=phone,
                email=email
            )
            db.session.add(doctor)
            db.session.commit()
            
            flash('Doctor added successfully', 'success')
            return redirect(url_for('admin_doctors'))
        
        elif action == 'edit':
            doctor_id = request.form.get('doctor_id')
            doctor = Doctor.query.get(doctor_id)
            if doctor:
                doctor.name = request.form.get('name')
                doctor.specialization = request.form.get('specialization')
                doctor.phone = request.form.get('phone')
                doctor.email = request.form.get('email')
                db.session.commit()
                flash('Doctor updated successfully', 'success')
            return redirect(url_for('admin_doctors'))
        
        elif action == 'delete':
            doctor_id = request.form.get('doctor_id')
            doctor = Doctor.query.get(doctor_id)
            if doctor:
                appointments = Appointment.query.filter_by(doctor_id=doctor.id).all()
                for appointment in appointments:
                    treatment = Treatment.query.filter_by(appointment_id=appointment.id).first()
                    if treatment:
                        db.session.delete(treatment)
                    db.session.delete(appointment)
                
                user = User.query.get(doctor.user_id)
                
                db.session.delete(doctor)
                
                if user:
                    db.session.delete(user)
                
                db.session.commit()
                flash('Doctor and all related data removed successfully', 'success')
            return redirect(url_for('admin_doctors'))
    
    search = request.args.get('search', '')
    if search:
        doctors = Doctor.query.filter(
            (Doctor.name.contains(search)) | (Doctor.specialization.contains(search)),
            Doctor.is_active == True
        ).all()
    else:
        doctors = Doctor.query.filter_by(is_active=True).all()
    
    return render_template('admin_doctors.html', doctors=doctors)

@app.route('/admin/patients', methods=['GET', 'POST'])
@login_required(role='admin')
def admin_patients():
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'edit':
            patient_id = request.form.get('patient_id')
            patient = Patient.query.get(patient_id)
            if patient:
                patient.name = request.form.get('name')
                patient.age = request.form.get('age')
                patient.gender = request.form.get('gender')
                patient.phone = request.form.get('phone')
                patient.email = request.form.get('email')
                patient.address = request.form.get('address')
                db.session.commit()
                flash('Patient updated successfully', 'success')
            return redirect(url_for('admin_patients'))
        
        elif action == 'delete':
            patient_id = request.form.get('patient_id')
            patient = Patient.query.get(patient_id)
            if patient:
                appointments = Appointment.query.filter_by(patient_id=patient.id).all()
                for appointment in appointments:
                    treatment = Treatment.query.filter_by(appointment_id=appointment.id).first()
                    if treatment:
                        db.session.delete(treatment)
                    db.session.delete(appointment)
                
                user = User.query.get(patient.user_id)
            
                db.session.delete(patient)
                
                if user:
                    db.session.delete(user)
                
                db.session.commit()
                flash('Patient and all related data removed successfully', 'success')
            return redirect(url_for('admin_patients'))
    
    search = request.args.get('search', '')
    if search:
        patients = Patient.query.filter(
            (Patient.name.contains(search)) | (Patient.phone.contains(search))
        ).all()
    else:
        patients = Patient.query.all()
    
    return render_template('admin_patients.html', patients=patients)

@app.route('/admin/appointments', methods=['GET', 'POST'])
def admin_appointments():
    if 'user_id' not in session:
        flash('Please login first', 'error')
        return redirect(url_for('login'))
    if session.get('role') != 'admin':
        flash('Unauthorized access', 'error')
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        action = request.form.get('action')
        appointment_id = request.form.get('appointment_id')
        appointment = Appointment.query.get(appointment_id)
        
        if appointment:
            if action == 'cancel':
                appointment.status = 'Cancelled'
                db.session.commit()
                flash('Appointment cancelled successfully', 'success')
            elif action == 'delete':
                treatment = Treatment.query.filter_by(appointment_id=appointment.id).first()
                if treatment:
                    db.session.delete(treatment)
                db.session.delete(appointment)
                db.session.commit()
                flash('Appointment deleted successfully', 'success')
        
        return redirect(url_for('admin_appointments'))
    
    appointments = Appointment.query.order_by(Appointment.date.desc(), Appointment.time.desc()).all()
    return render_template('admin_appointments.html', appointments=appointments)

# Doctor Rou
@app.route('/doctor/dashboard')
@login_required(role='doctor')
def doctor_dashboard():
    doctor = Doctor.query.filter_by(user_id=session['user_id']).first()
    if not doctor:
        flash('Doctor profile not found', 'error')
        return redirect(url_for('logout'))
    
    today = date.today()
    upcoming = Appointment.query.filter(
        Appointment.doctor_id == doctor.id,
        Appointment.date >= today,
        Appointment.status == 'Booked'
    ).order_by(Appointment.date, Appointment.time).limit(10).all()
    
    patient_ids = db.session.query(Appointment.patient_id).filter(
        Appointment.doctor_id == doctor.id
    ).distinct().all()
    patient_ids = [p[0] for p in patient_ids]
    patients = Patient.query.filter(Patient.id.in_(patient_ids)).all()
    
    return render_template('doctor_dashboard.html', 
                         doctor=doctor,
                         upcoming_appointments=upcoming,
                         patients=patients)

@app.route('/doctor/appointments', methods=['GET', 'POST'])
@login_required(role='doctor')
def doctor_appointments():
    doctor = Doctor.query.filter_by(user_id=session['user_id']).first()
    if request.method == 'POST':
        action = request.form.get('action')
        appointment_id = request.form.get('appointment_id')
        appointment = Appointment.query.get(appointment_id)
        
        if appointment and appointment.doctor_id == doctor.id:
            if action == 'complete':
                appointment.status = 'Completed'
                db.session.commit()
                flash('Appointment marked as completed', 'success')
            elif action == 'cancel':
                appointment.status = 'Cancelled'
                db.session.commit()
                flash('Appointment cancelled', 'success')
        return redirect(url_for('doctor_appointments'))
    appointments = Appointment.query.filter_by(doctor_id=doctor.id).order_by(
        Appointment.date.desc(), Appointment.time.desc()
    ).all()
    return render_template('doctor_appointments.html', appointments=appointments)

@app.route('/doctor/treatment/<int:appointment_id>', methods=['GET', 'POST'])
@login_required(role='doctor')
def doctor_treatment(appointment_id):
    doctor = Doctor.query.filter_by(user_id=session['user_id']).first()
    appointment = Appointment.query.get_or_404(appointment_id)
    if appointment.doctor_id != doctor.id:
        flash('Unauthorized access', 'error')
        return redirect(url_for('doctor_appointments'))
    
    if request.method == 'POST':
        diagnosis = request.form.get('diagnosis')
        prescription = request.form.get('prescription')
        notes = request.form.get('notes')
        
        treatment = Treatment.query.filter_by(appointment_id=appointment_id).first()
        if treatment:
            treatment.diagnosis = diagnosis
            treatment.prescription = prescription
            treatment.notes = notes
        else:
            treatment = Treatment(
                appointment_id=appointment_id,
                diagnosis=diagnosis,
                prescription=prescription,
                notes=notes
            )
            db.session.add(treatment)
        
        appointment.status = 'Completed'
        db.session.commit()
        
        flash('Treatment record saved successfully', 'success')
        return redirect(url_for('doctor_appointments'))
    
    treatment = Treatment.query.filter_by(appointment_id=appointment_id).first()
    return render_template('doctor_treatment.html', appointment=appointment, treatment=treatment)

# Patint Routes
@app.route('/patient/dashboard')
@login_required(role='patient')
def patient_dashboard():
    patient = Patient.query.filter_by(user_id=session['user_id']).first()
    if not patient:
        flash('Patient profile not found', 'error')
        return redirect(url_for('logout'))
    
    specializations = db.session.query(Doctor.specialization).filter(
        Doctor.is_active == True
    ).distinct().all()
    specializations = [s[0] for s in specializations]
    
    today = date.today()
    upcoming = Appointment.query.filter(
        Appointment.patient_id == patient.id,
        Appointment.date >= today
    ).order_by(Appointment.date, Appointment.time).all()

    past = Appointment.query.filter(
        Appointment.patient_id == patient.id,
        Appointment.status == 'Completed'
    ).order_by(Appointment.date.desc(), Appointment.time.desc()).limit(5).all()
    
    return render_template('patient_dashboard.html',
                         patient=patient,
                         specializations=specializations,
                         upcoming_appointments=upcoming,
                         past_appointments=past)

@app.route('/patient/doctors')
@login_required(role='patient')
def patient_doctors():
    specialization = request.args.get('specialization', '')
    if specialization:
        doctors = Doctor.query.filter_by(specialization=specialization, is_active=True).all()
    else:
        doctors = Doctor.query.filter_by(is_active=True).all()
    
    specializations = db.session.query(Doctor.specialization).filter(
        Doctor.is_active == True
    ).distinct().all()
    specializations = [s[0] for s in specializations]
    
    return render_template('patient_doctors.html', 
                         doctors=doctors, 
                         specializations=specializations,
                         selected_specialization=specialization)

@app.route('/patient/book/<int:doctor_id>', methods=['GET', 'POST'])
@login_required(role='patient')
def patient_book(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    patient = Patient.query.filter_by(user_id=session['user_id']).first()
    
    if request.method == 'POST':
        appointment_date = request.form.get('date')
        appointment_time = request.form.get('time')
        
        appointment_date = datetime.strptime(appointment_date, '%Y-%m-%d').date()
        appointment_time = datetime.strptime(appointment_time, '%H:%M').time()

        conflict = Appointment.query.filter_by(
            doctor_id=doctor_id,
            date=appointment_date,
            time=appointment_time
        ).filter(Appointment.status != 'Cancelled').first()
        
        if conflict:
            flash('This time slot is already booked. Please choose another time.', 'error')
            return redirect(url_for('patient_book', doctor_id=doctor_id))
        
        appointment = Appointment(
            patient_id=patient.id,
            doctor_id=doctor_id,
            date=appointment_date,
            time=appointment_time,
            status='Booked'
        )
        db.session.add(appointment)
        db.session.commit()
        
        flash('Appointment booked successfully!', 'success')
        return redirect(url_for('patient_appointments'))
    
    return render_template('patient_book.html', doctor=doctor)

@app.route('/patient/appointments', methods=['GET', 'POST'])
@login_required(role='patient')
def patient_appointments():
    patient = Patient.query.filter_by(user_id=session['user_id']).first()
    
    if request.method == 'POST':
        appointment_id = request.form.get('appointment_id')
        appointment = Appointment.query.get(appointment_id)
        
        if appointment and appointment.patient_id == patient.id and appointment.status == 'Booked':
            appointment.status = 'Cancelled'
            db.session.commit()
            flash('Appointment cancelled successfully', 'success')
        
        return redirect(url_for('patient_appointments'))
    
    appointments = Appointment.query.filter_by(patient_id=patient.id).order_by(
        Appointment.date.desc(), Appointment.time.desc()
    ).all()
    
    return render_template('patient_appointments.html', appointments=appointments)

@app.route('/patient/history')
@login_required(role='patient')
def patient_history():
    patient = Patient.query.filter_by(user_id=session['user_id']).first()
    
    appointments = Appointment.query.filter_by(
        patient_id=patient.id,
        status='Completed'
    ).order_by(Appointment.date.desc(), Appointment.time.desc()).all()
    
    return render_template('patient_history.html', appointments=appointments)

@app.route('/patient/profile', methods=['GET', 'POST'])
@login_required(role='patient')
def patient_profile():
    patient = Patient.query.filter_by(user_id=session['user_id']).first()
    if request.method == 'POST':
        patient.name = request.form.get('name')
        patient.age = request.form.get('age')
        patient.gender = request.form.get('gender')
        patient.phone = request.form.get('phone')
        patient.email = request.form.get('email')
        patient.address = request.form.get('address')
        db.session.commit()
        
        flash('Profile updated successfully', 'success')
        return redirect(url_for('patient_profile'))
    
    return render_template('patient_profile.html', patient=patient)

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
