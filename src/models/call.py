from datetime import datetime
from src.models.user import db

class Call(db.Model):
    """Call model for tracking call history and statistics"""
    
    __tablename__ = 'calls'
    
    id = db.Column(db.Integer, primary_key=True)
    room_id = db.Column(db.Integer, db.ForeignKey('rooms.id'), nullable=False, index=True)
    caller_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    call_type = db.Column(db.String(20), nullable=False)  # 'voice', 'video', 'group_voice', 'group_video'
    status = db.Column(db.String(20), nullable=False, default='initiated')  # 'initiated', 'connected', 'ended', 'failed'
    started_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    connected_at = db.Column(db.DateTime, nullable=True)
    ended_at = db.Column(db.DateTime, nullable=True)
    duration_seconds = db.Column(db.Integer, default=0, nullable=False)
    participant_count = db.Column(db.Integer, default=1, nullable=False)
    quality_rating = db.Column(db.Integer, nullable=True)  # 1-5 rating
    notes = db.Column(db.Text, nullable=True)
    
    # Relationships
    caller = db.relationship('User', backref='initiated_calls')
    participants = db.relationship('CallParticipant', backref='call', lazy=True, cascade='all, delete-orphan')
    
    def __init__(self, room_id, caller_id, call_type='video'):
        """Initialize call"""
        self.room_id = room_id
        self.caller_id = caller_id
        self.call_type = call_type
        self.status = 'initiated'
    
    def connect_call(self):
        """Mark call as connected"""
        if self.status == 'initiated':
            self.status = 'connected'
            self.connected_at = datetime.utcnow()
            db.session.commit()
    
    def end_call(self, quality_rating=None, notes=None):
        """End the call and calculate duration"""
        if self.status in ['initiated', 'connected']:
            self.status = 'ended'
            self.ended_at = datetime.utcnow()
            
            if self.connected_at:
                duration = self.ended_at - self.connected_at
                self.duration_seconds = int(duration.total_seconds())
            
            if quality_rating:
                self.quality_rating = quality_rating
            
            if notes:
                self.notes = notes
            
            # End all participant sessions
            for participant in self.get_active_participants():
                participant.end_participation()
            
            db.session.commit()
    
    def fail_call(self, reason=None):
        """Mark call as failed"""
        self.status = 'failed'
        self.ended_at = datetime.utcnow()
        if reason:
            self.notes = reason
        db.session.commit()
    
    def add_participant(self, user_id):
        """Add participant to call"""
        if not self.get_participant(user_id):
            participant = CallParticipant(
                call_id=self.id,
                user_id=user_id
            )
            db.session.add(participant)
            self.participant_count = len(self.participants) + 1
            db.session.commit()
            return participant
        return None
    
    def remove_participant(self, user_id):
        """Remove participant from call"""
        participant = self.get_participant(user_id)
        if participant:
            participant.end_participation()
            self.participant_count = len(self.get_active_participants())
            db.session.commit()
            return True
        return False
    
    def get_participant(self, user_id):
        """Get specific participant"""
        return CallParticipant.query.filter_by(call_id=self.id, user_id=user_id, is_active=True).first()
    
    def get_active_participants(self):
        """Get all active participants"""
        return [p for p in self.participants if p.is_active]
    
    def get_duration_formatted(self):
        """Get formatted duration string"""
        if self.duration_seconds == 0:
            return "0:00"
        
        hours = self.duration_seconds // 3600
        minutes = (self.duration_seconds % 3600) // 60
        seconds = self.duration_seconds % 60
        
        if hours > 0:
            return f"{hours}:{minutes:02d}:{seconds:02d}"
        else:
            return f"{minutes}:{seconds:02d}"
    
    def is_group_call(self):
        """Check if this is a group call"""
        return self.call_type in ['group_voice', 'group_video'] or self.participant_count > 2
    
    def is_video_call(self):
        """Check if this is a video call"""
        return 'video' in self.call_type
    
    def get_call_summary(self):
        """Get call summary for display"""
        summary = {
            'type': self.call_type.replace('_', ' ').title(),
            'duration': self.get_duration_formatted(),
            'participants': self.participant_count,
            'status': self.status.title(),
            'quality': self.quality_rating
        }
        return summary
    
    def __repr__(self):
        return f'<Call {self.id}: {self.call_type} - {self.status}>'
    
    def to_dict(self, include_participants=False):
        """Convert call to dictionary"""
        data = {
            'id': self.id,
            'room_id': self.room_id,
            'caller_id': self.caller_id,
            'call_type': self.call_type,
            'status': self.status,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'connected_at': self.connected_at.isoformat() if self.connected_at else None,
            'ended_at': self.ended_at.isoformat() if self.ended_at else None,
            'duration_seconds': self.duration_seconds,
            'duration_formatted': self.get_duration_formatted(),
            'participant_count': self.participant_count,
            'quality_rating': self.quality_rating,
            'notes': self.notes,
            'is_group_call': self.is_group_call(),
            'is_video_call': self.is_video_call(),
            'summary': self.get_call_summary()
        }
        
        if include_participants:
            data['participants'] = [p.to_dict() for p in self.participants]
        
        return data
    
    @classmethod
    def create_call(cls, room_id, caller_id, call_type='video'):
        """Class method to create a new call"""
        call = cls(room_id, caller_id, call_type)
        db.session.add(call)
        db.session.commit()
        return call
    
    @classmethod
    def get_user_calls(cls, user_id, limit=50):
        """Get calls for a user (as caller or participant)"""
        # Get calls where user was the caller
        caller_calls = cls.query.filter_by(caller_id=user_id)
        
        # Get calls where user was a participant
        participant_calls = cls.query.join(CallParticipant).filter(
            CallParticipant.user_id == user_id
        )
        
        # Combine and order by most recent
        all_calls = caller_calls.union(participant_calls).order_by(
            cls.started_at.desc()
        ).limit(limit).all()
        
        return all_calls
    
    @classmethod
    def get_call_statistics(cls, user_id):
        """Get call statistics for a user"""
        user_calls = cls.get_user_calls(user_id, limit=None)
        
        stats = {
            'total_calls': len(user_calls),
            'video_calls': len([c for c in user_calls if c.is_video_call()]),
            'voice_calls': len([c for c in user_calls if not c.is_video_call()]),
            'group_calls': len([c for c in user_calls if c.is_group_call()]),
            'total_duration': sum(c.duration_seconds for c in user_calls),
            'average_duration': 0,
            'successful_calls': len([c for c in user_calls if c.status == 'ended']),
            'failed_calls': len([c for c in user_calls if c.status == 'failed'])
        }
        
        if stats['total_calls'] > 0:
            stats['average_duration'] = stats['total_duration'] / stats['total_calls']
        
        return stats


class CallParticipant(db.Model):
    """Model for tracking call participants"""
    
    __tablename__ = 'call_participants'
    
    id = db.Column(db.Integer, primary_key=True)
    call_id = db.Column(db.Integer, db.ForeignKey('calls.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    joined_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    left_at = db.Column(db.DateTime, nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    connection_quality = db.Column(db.String(20), default='good', nullable=False)  # 'poor', 'fair', 'good', 'excellent'
    
    # Relationships
    user = db.relationship('User', backref='call_participations')
    
    def __init__(self, call_id, user_id):
        """Initialize call participant"""
        self.call_id = call_id
        self.user_id = user_id
    
    def end_participation(self):
        """End participation in call"""
        self.is_active = False
        self.left_at = datetime.utcnow()
        db.session.commit()
    
    def update_connection_quality(self, quality):
        """Update connection quality"""
        if quality in ['poor', 'fair', 'good', 'excellent']:
            self.connection_quality = quality
            db.session.commit()
    
    def get_participation_duration(self):
        """Get participation duration in seconds"""
        end_time = self.left_at or datetime.utcnow()
        duration = end_time - self.joined_at
        return int(duration.total_seconds())
    
    def __repr__(self):
        return f'<CallParticipant User:{self.user_id} Call:{self.call_id}>'
    
    def to_dict(self):
        """Convert participant to dictionary"""
        return {
            'id': self.id,
            'call_id': self.call_id,
            'user_id': self.user_id,
            'joined_at': self.joined_at.isoformat() if self.joined_at else None,
            'left_at': self.left_at.isoformat() if self.left_at else None,
            'is_active': self.is_active,
            'connection_quality': self.connection_quality,
            'duration_seconds': self.get_participation_duration(),
            'user': self.user.to_dict() if self.user else None
        }

