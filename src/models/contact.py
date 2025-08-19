from datetime import datetime
from src.models.user import db

class Contact(db.Model):
    """Contact model for managing user contacts"""
    
    __tablename__ = 'contacts'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(120), nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    company = db.Column(db.String(100), nullable=True)
    job_title = db.Column(db.String(100), nullable=True)
    address = db.Column(db.Text, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    is_favorite = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    def __init__(self, user_id, first_name, last_name, email=None, phone=None, 
                 company=None, job_title=None, address=None, notes=None, is_favorite=False):
        """Initialize contact"""
        self.user_id = user_id
        self.first_name = first_name
        self.last_name = last_name
        self.email = email
        self.phone = phone
        self.company = company
        self.job_title = job_title
        self.address = address
        self.notes = notes
        self.is_favorite = is_favorite
    
    def get_full_name(self):
        """Get contact's full name"""
        return f"{self.first_name} {self.last_name}"
    
    def get_display_info(self):
        """Get primary contact information for display"""
        info = []
        if self.email:
            info.append(self.email)
        if self.phone:
            info.append(self.phone)
        if self.company:
            info.append(self.company)
        return " | ".join(info) if info else "No contact info"
    
    def toggle_favorite(self):
        """Toggle favorite status"""
        self.is_favorite = not self.is_favorite
        self.updated_at = datetime.utcnow()
        db.session.commit()
        return self.is_favorite
    
    def update_contact(self, **kwargs):
        """Update contact information"""
        allowed_fields = [
            'first_name', 'last_name', 'email', 'phone', 
            'company', 'job_title', 'address', 'notes', 'is_favorite'
        ]
        
        for field, value in kwargs.items():
            if field in allowed_fields and hasattr(self, field):
                setattr(self, field, value)
        
        self.updated_at = datetime.utcnow()
        db.session.commit()
        return self
    
    def has_contact_info(self):
        """Check if contact has email or phone"""
        return bool(self.email or self.phone)
    
    def can_call(self):
        """Check if contact can be called (has phone)"""
        return bool(self.phone)
    
    def can_video_call(self):
        """Check if contact can be video called (has email for WebRTC)"""
        return bool(self.email)
    
    def __repr__(self):
        return f'<Contact {self.get_full_name()}>'
    
    def to_dict(self):
        """Convert contact to dictionary"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'full_name': self.get_full_name(),
            'email': self.email,
            'phone': self.phone,
            'company': self.company,
            'job_title': self.job_title,
            'address': self.address,
            'notes': self.notes,
            'is_favorite': self.is_favorite,
            'display_info': self.get_display_info(),
            'can_call': self.can_call(),
            'can_video_call': self.can_video_call(),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def create_contact(cls, user_id, first_name, last_name, **kwargs):
        """Class method to create a new contact"""
        contact = cls(user_id, first_name, last_name, **kwargs)
        db.session.add(contact)
        db.session.commit()
        return contact
    
    @classmethod
    def get_user_contacts(cls, user_id, favorites_only=False, search_term=None):
        """Get contacts for a specific user with optional filtering"""
        query = cls.query.filter_by(user_id=user_id)
        
        if favorites_only:
            query = query.filter_by(is_favorite=True)
        
        if search_term:
            search_pattern = f"%{search_term}%"
            query = query.filter(
                (cls.first_name.ilike(search_pattern)) |
                (cls.last_name.ilike(search_pattern)) |
                (cls.email.ilike(search_pattern)) |
                (cls.phone.ilike(search_pattern)) |
                (cls.company.ilike(search_pattern))
            )
        
        return query.order_by(cls.first_name, cls.last_name).all()
    
    @classmethod
    def get_contact_by_id(cls, contact_id, user_id):
        """Get contact by ID ensuring it belongs to the user"""
        return cls.query.filter_by(id=contact_id, user_id=user_id).first()
    
    @classmethod
    def delete_contact(cls, contact_id, user_id):
        """Delete a contact ensuring it belongs to the user"""
        contact = cls.get_contact_by_id(contact_id, user_id)
        if contact:
            db.session.delete(contact)
            db.session.commit()
            return True
        return False
    
    @classmethod
    def get_favorites_count(cls, user_id):
        """Get count of favorite contacts for a user"""
        return cls.query.filter_by(user_id=user_id, is_favorite=True).count()
    
    @classmethod
    def search_contacts(cls, user_id, search_term):
        """Search contacts by name, email, phone, or company"""
        if not search_term:
            return []
        
        search_pattern = f"%{search_term}%"
        return cls.query.filter_by(user_id=user_id).filter(
            (cls.first_name.ilike(search_pattern)) |
            (cls.last_name.ilike(search_pattern)) |
            (cls.email.ilike(search_pattern)) |
            (cls.phone.ilike(search_pattern)) |
            (cls.company.ilike(search_pattern))
        ).order_by(cls.first_name, cls.last_name).all()

