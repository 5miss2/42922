from datetime import datetime
from extensions import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    role = db.Column(db.String(20), default='lawyer')
    name = db.Column(db.String(64))
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    cases = db.relationship('Case', backref='assigned_lawyer', lazy='dynamic')
    schedules = db.relationship('Schedule', backref='lawyer', lazy='dynamic')
    documents = db.relationship('Document', backref='uploader', lazy='dynamic')
    contracts = db.relationship('Contract', backref='creator', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        return self.role == 'admin'
    
    def __repr__(self):
        return f'<User {self.username}>'

class Client(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    client_type = db.Column(db.String(20), default='individual')
    id_card = db.Column(db.String(20), unique=True)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    address = db.Column(db.String(200))
    contact_person = db.Column(db.String(64))
    contact_phone = db.Column(db.String(20))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    cases = db.relationship('Case', backref='client', lazy='dynamic')
    contracts = db.relationship('Contract', backref='client', lazy='dynamic')
    fees = db.relationship('Fee', backref='client', lazy='dynamic')
    
    def __repr__(self):
        return f'<Client {self.name}>'

class Case(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    case_number = db.Column(db.String(50), unique=True, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    case_type = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(20), default='pending')
    priority = db.Column(db.String(20), default='normal')
    
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'))
    assigned_lawyer_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    
    court = db.Column(db.String(100))
    judge = db.Column(db.String(64))
    opposing_party = db.Column(db.String(100))
    opposing_lawyer = db.Column(db.String(100))
    
    filing_date = db.Column(db.Date)
    next_hearing_date = db.Column(db.Date)
    close_date = db.Column(db.Date)
    
    case_value = db.Column(db.Float, default=0.0)
    description = db.Column(db.Text)
    notes = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    schedules = db.relationship('Schedule', backref='case', lazy='dynamic')
    documents = db.relationship('Document', backref='case', lazy='dynamic')
    contracts = db.relationship('Contract', backref='case', lazy='dynamic')
    fees = db.relationship('Fee', backref='case', lazy='dynamic')
    
    def __repr__(self):
        return f'<Case {self.case_number}>'

class Contract(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    contract_number = db.Column(db.String(50), unique=True, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    contract_type = db.Column(db.String(50), nullable=False)
    
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'))
    case_id = db.Column(db.Integer, db.ForeignKey('case.id'))
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    
    contract_amount = db.Column(db.Float, default=0.0)
    payment_method = db.Column(db.String(50))
    payment_terms = db.Column(db.Text)
    
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    sign_date = db.Column(db.Date)
    
    status = db.Column(db.String(20), default='draft')
    content = db.Column(db.Text)
    file_path = db.Column(db.String(255))
    
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Contract {self.contract_number}>'

class Schedule(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    schedule_type = db.Column(db.String(50), default='hearing')
    
    case_id = db.Column(db.Integer, db.ForeignKey('case.id'))
    lawyer_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    
    schedule_date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time)
    end_time = db.Column(db.Time)
    
    location = db.Column(db.String(200))
    court_room = db.Column(db.String(50))
    judge = db.Column(db.String(64))
    
    priority = db.Column(db.String(20), default='normal')
    status = db.Column(db.String(20), default='pending')
    reminder_sent = db.Column(db.Boolean, default=False)
    reminder_days_before = db.Column(db.Integer, default=1)
    
    description = db.Column(db.Text)
    notes = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Schedule {self.title}>'

class Document(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    document_type = db.Column(db.String(50), nullable=False)
    
    case_id = db.Column(db.Integer, db.ForeignKey('case.id'))
    uploaded_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    
    file_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)
    file_size = db.Column(db.Integer)
    file_type = db.Column(db.String(50))
    
    description = db.Column(db.Text)
    version = db.Column(db.String(20), default='1.0')
    is_confidential = db.Column(db.Boolean, default=False)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Document {self.title}>'

class Fee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fee_number = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.String(200), nullable=False)
    fee_type = db.Column(db.String(50), nullable=False)
    
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'))
    case_id = db.Column(db.Integer, db.ForeignKey('case.id'))
    
    amount = db.Column(db.Float, default=0.0)
    tax_rate = db.Column(db.Float, default=0.0)
    tax_amount = db.Column(db.Float, default=0.0)
    total_amount = db.Column(db.Float, default=0.0)
    
    paid_amount = db.Column(db.Float, default=0.0)
    balance = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(20), default='pending')
    
    due_date = db.Column(db.Date)
    payment_date = db.Column(db.Date)
    payment_method = db.Column(db.String(50))
    
    invoice_number = db.Column(db.String(50))
    invoice_date = db.Column(db.Date)
    
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    payments = db.relationship('Payment', backref='fee', lazy='dynamic')
    
    def __repr__(self):
        return f'<Fee {self.fee_number}>'

class Payment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    payment_number = db.Column(db.String(50), unique=True, nullable=False)
    fee_id = db.Column(db.Integer, db.ForeignKey('fee.id'))
    
    amount = db.Column(db.Float, default=0.0)
    payment_date = db.Column(db.Date)
    payment_method = db.Column(db.String(50))
    
    bank_name = db.Column(db.String(100))
    bank_account = db.Column(db.String(50))
    receipt_number = db.Column(db.String(50))
    
    description = db.Column(db.Text)
    notes = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Payment {self.payment_number}>'
