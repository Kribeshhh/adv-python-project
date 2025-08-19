from datetime import datetime, timedelta
from src.models.user import db
import uuid
import secrets

class Room(db.Model):
    """Room model for managing voice and video call rooms"""
    
    __tablename__ = 'rooms'
    
    id = db.Column(db.Integer, primary_key=True)
    room_code = db.Column(db.String(8), unique=True, nullable=False, index=True)
    room_name = db.Column(db.String(100), nullable=False)
    room_type = db.Column(db.String(20), nullable=False)  # 'voice' or 'video'
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    max_participants = db.Column(db.Integer, default=10, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    is_private = db.Column(db.Boolean, default=False, nullable=False)
    password_hash = db.Column(db.String(128), nullable=True)  # For private rooms
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=True)  # Optional expiration
    last_activity = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    participants = db.relationship('RoomParticipant', backref='room', lazy=True, cascade='all, delete-orphan')
    calls = db.relationship('Call', backref='room', lazy=True, cascade='all, delete-orphan')
    
    def __init__(self, creator_id, room_name, room_type='video', max_participants=10, 
                 is_private=False, password=None, expires_in_hours=24):
        """Initialize room"""
        self.creator_id = creator_id
        self.room_name = room_name
        self.room_type = room_type
        self.max_participants = max_participants
        self.is_private = is_private
        self.room_code = self._generate_room_code()
        
        if password and is_private:
            from src.models.user import bcrypt
            self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
        
        if expires_in_hours:
            self.expires_at = datetime.utcnow() + timedelta(hours=expires_in_hours)
    
    def _generate_room_code(self):
        """Generate unique 8-character room code"""
        while True:
            code = secrets.token_hex(4).upper()
            if not Room.query.filter_by(room_code=code).first():
                return code
    
    def check_password(self, password):
        """Check room password for private rooms"""
        if not self.is_private or not self.password_hash:
            return True
        
        from src.models.user import bcrypt
        return bcrypt.check_password_hash(self.password_hash, password)
    
    def is_expired(self):
        """Check if room has expired"""
        if not self.expires_at:
            return False
        return datetime.utcnow() > self.expires_at
    
    def is_full(self):
        """Check if room is at capacity"""
        return len(self.get_active_participants()) >= self.max_participants
    
    def can_join(self, user_id, password=None):
        """Check if user can join the room"""
        if not self.is_active:
            return False, "Room is not active"
        
        if self.is_expired():
            return False, "Room has expired"
        
        if self.is_full():
            return False, "Room is full"
        
        if self.is_private and not self.check_password(password):
            return False, "Invalid password"
        
        # Check if user is already in the room
        if self.get_participant(user_id):
            return False, "Already in room"
        
        return True, "Can join"
    
    def add_participant(self, user_id, socket_id=None):
        """Add participant to room"""
        can_join, message = self.can_join(user_id)
        if not can_join:
            return False, message
        
        participant = RoomParticipant(
            room_id=self.id,
            user_id=user_id,
            socket_id=socket_id
        )
        
        db.session.add(participant)
        self.update_activity()
        db.session.commit()
        
        return True, "Joined successfully"
    
    def remove_participant(self, user_id):
        """Remove participant from room"""
        participant = self.get_participant(user_id)
        if participant:
            db.session.delete(participant)
            self.update_activity()
            db.session.commit()
            return True
        return False
    
    def get_participant(self, user_id):
        """Get specific participant"""
        return RoomParticipant.query.filter_by(room_id=self.id, user_id=user_id, is_active=True).first()
    
    def get_active_participants(self):
        """Get all active participants"""
        return [p for p in self.participants if p.is_active]
    
    def get_participant_count(self):
        """Get count of active participants"""
        return len(self.get_active_participants())
    
    def update_activity(self):
        """Update last activity timestamp"""
        self.last_activity = datetime.utcnow()
    
    def deactivate(self):
        """Deactivate room and remove all participants"""
        self.is_active = False
        for participant in self.get_active_participants():
            participant.leave_room()
        db.session.commit()
    
    def get_room_link(self, base_url=""):
        """Get shareable room link"""
        return f"{base_url}/join/{self.room_code}"
    
    def __repr__(self):
        return f'<Room {self.room_code}: {self.room_name}>'
    
    def to_dict(self, include_participants=False):
        """Convert room to dictionary"""
        data = {
            'id': self.id,
            'room_code': self.room_code,
            'room_name': self.room_name,
            'room_type': self.room_type,
            'creator_id': self.creator_id,
            'max_participants': self.max_participants,
            'current_participants': self.get_participant_count(),
            'is_active': self.is_active,
            'is_private': self.is_private,
            'is_expired': self.is_expired(),
            'is_full': self.is_full(),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
            'last_activity': self.last_activity.isoformat() if self.last_activity else None
        }
        
        if include_participants:
            data['participants'] = [p.to_dict() for p in self.get_active_participants()]
        
        return data
    
    @classmethod
    def create_room(cls, creator_id, room_name, room_type='video', **kwargs):
        """Class method to create a new room"""
        room = cls(creator_id, room_name, room_type, **kwargs)
        db.session.add(room)
        db.session.commit()
        return room
    
    @classmethod
    def get_by_code(cls, room_code):
        """Get room by code"""
        return cls.query.filter_by(room_code=room_code, is_active=True).first()
    
    @classmethod
    def get_user_rooms(cls, user_id, active_only=True):
        """Get rooms created by user"""
        query = cls.query.filter_by(creator_id=user_id)
        if active_only:
            query = query.filter_by(is_active=True)
        return query.order_by(cls.created_at.desc()).all()
    
    @classmethod
    def cleanup_expired_rooms(cls):
        """Clean up expired rooms"""
        expired_rooms = cls.query.filter(
            cls.expires_at < datetime.utcnow(),
            cls.is_active == True
        ).all()
        
        for room in expired_rooms:
            room.deactivate()
        
        return len(expired_rooms)


class RoomParticipant(db.Model):
    """Model for tracking room participants"""
    
    __tablename__ = 'room_participants'
    
    id = db.Column(db.Integer, primary_key=True)
    room_id = db.Column(db.Integer, db.ForeignKey('rooms.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    socket_id = db.Column(db.String(100), nullable=True)  # For Socket.IO
    joined_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    left_at = db.Column(db.DateTime, nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    is_muted = db.Column(db.Boolean, default=False, nullable=False)
    is_video_enabled = db.Column(db.Boolean, default=True, nullable=False)
    
    # Relationships
    user = db.relationship('User', backref='room_participations')
    
    def __init__(self, room_id, user_id, socket_id=None):
        """Initialize participant"""
        self.room_id = room_id
        self.user_id = user_id
        self.socket_id = socket_id
    
    def leave_room(self):
        """Mark participant as left"""
        self.is_active = False
        self.left_at = datetime.utcnow()
        db.session.commit()
    
    def toggle_mute(self):
        """Toggle mute status"""
        self.is_muted = not self.is_muted
        db.session.commit()
        return self.is_muted
    
    def toggle_video(self):
        """Toggle video status"""
        self.is_video_enabled = not self.is_video_enabled
        db.session.commit()
        return self.is_video_enabled
    
    def update_socket_id(self, socket_id):
        """Update socket ID for real-time communication"""
        self.socket_id = socket_id
        db.session.commit()
    
    def get_session_duration(self):
        """Get session duration in minutes"""
        end_time = self.left_at or datetime.utcnow()
        duration = end_time - self.joined_at
        return duration.total_seconds() / 60
    
    def __repr__(self):
        return f'<RoomParticipant User:{self.user_id} Room:{self.room_id}>'
    
    def to_dict(self):
        """Convert participant to dictionary"""
        return {
            'id': self.id,
            'room_id': self.room_id,
            'user_id': self.user_id,
            'socket_id': self.socket_id,
            'joined_at': self.joined_at.isoformat() if self.joined_at else None,
            'left_at': self.left_at.isoformat() if self.left_at else None,
            'is_active': self.is_active,
            'is_muted': self.is_muted,
            'is_video_enabled': self.is_video_enabled,
            'session_duration': self.get_session_duration(),
            'user': self.user.to_dict() if self.user else None
        }

