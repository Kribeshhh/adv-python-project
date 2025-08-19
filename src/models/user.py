from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from flask_bcrypt import Bcrypt
from datetime import datetime

db = SQLAlchemy()
bcrypt = Bcrypt()

class User(UserMixin, db.Model):
    """User model with authentication capabilities"""
    
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(128), nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_login = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    contacts = db.relationship('Contact', backref='owner', lazy=True, cascade='all, delete-orphan')
    created_rooms = db.relationship('Room', backref='creator', lazy=True, cascade='all, delete-orphan')
    
    def __init__(self, username, email, password, first_name, last_name, phone=None):
        """Initialize user with hashed password"""
        self.username = username
        self.email = email
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
        self.first_name = first_name
        self.last_name = last_name
        self.phone = phone
    
    def check_password(self, password):
        """Check if provided password matches the hash"""
        return bcrypt.check_password_hash(self.password_hash, password)
    
    def set_password(self, password):
        """Set new password with hash"""
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
    
    def update_last_login(self):
        """Update last login timestamp"""
        self.last_login = datetime.utcnow()
        db.session.commit()
    
    def get_full_name(self):
        """Get user's full name"""
        return f"{self.first_name} {self.last_name}"
    
    def get_contact_count(self):
        """Get number of contacts for this user"""
        return len(self.contacts)
    
    def get_active_rooms(self):
        """Get active rooms created by this user"""
        return [room for room in self.created_rooms if room.is_active]
    
    def __repr__(self):
        return f'<User {self.username}>'
    
    def to_dict(self, include_sensitive=False):
        """Convert user to dictionary"""
        data = {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'full_name': self.get_full_name(),
            'phone': self.phone,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'contact_count': self.get_contact_count()
        }
        
        if include_sensitive:
            data['password_hash'] = self.password_hash
            
        return data
    
    @classmethod
    def create_user(cls, username, email, password, first_name, last_name, phone=None):
        """Class method to create a new user"""
        user = cls(username, email, password, first_name, last_name, phone)
        db.session.add(user)
        db.session.commit()
        return user
    
    @classmethod
    def authenticate(cls, username_or_email, password):
        """Authenticate user by username/email and password"""
        user = cls.query.filter(
            (cls.username == username_or_email) | 
            (cls.email == username_or_email)
        ).first()
        
        if user and user.check_password(password):
            user.update_last_login()
            return user
        return None
    
    @classmethod
    def get_by_username(cls, username):
        """Get user by username"""
        return cls.query.filter_by(username=username).first()
    
    @classmethod
    def get_by_email(cls, email):
        """Get user by email"""
        return cls.query.filter_by(email=email).first()
    
    def is_authenticated(self):
        """Required by Flask-Login"""
        return True
    
    def is_anonymous(self):
        """Required by Flask-Login"""
        return False
    
    def get_id(self):
        """Required by Flask-Login"""
        return str(self.id)
