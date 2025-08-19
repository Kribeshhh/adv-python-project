import os
import sys
import asyncio
from datetime import datetime
# DON'T CHANGE THIS !!!
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, send_from_directory, request, session
from flask_socketio import SocketIO, emit, join_room, leave_room, disconnect
from flask_cors import CORS
from flask_login import LoginManager, current_user
from flask_bcrypt import Bcrypt

# Import models
from src.models.user import db, User, bcrypt
from src.models.contact import Contact
from src.models.room import Room, RoomParticipant
from src.models.call import Call, CallParticipant

# Import routes
from src.routes.user import user_bp
from src.routes.auth import auth_bp
from src.routes.contact import contact_bp
from src.routes.room import room_bp
from src.routes.call import call_bp

# Initialize Flask app
app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), 'static'))
app.config['SECRET_KEY'] = 'advanced_contact_management_secret_key_2024'

# Enable CORS for all routes
CORS(app, cors_allowed_origins="*")

# Initialize SocketIO with CORS enabled and async mode
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Please log in to access this page.'

# Initialize Bcrypt
bcrypt.init_app(app)

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(os.path.dirname(__file__), 'database', 'app.db')}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

# Register blueprints
app.register_blueprint(user_bp, url_prefix='/api/users')
app.register_blueprint(auth_bp, url_prefix='/api/auth')
app.register_blueprint(contact_bp, url_prefix='/api/contacts')
app.register_blueprint(room_bp, url_prefix='/api/rooms')
app.register_blueprint(call_bp, url_prefix='/api/calls')

# User loader for Flask-Login
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# In-memory storage for active Socket.IO sessions
active_sessions = {}  # {socket_id: {'user_id': int, 'room_id': str, 'joined_at': datetime}}
room_sessions = {}    # {room_id: [socket_ids]}

# Create database tables
with app.app_context():
    db.create_all()

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    """Serve static files and SPA routing"""
    static_folder_path = app.static_folder
    if static_folder_path is None:
        return "Static folder not configured", 404

    if path != "" and os.path.exists(os.path.join(static_folder_path, path)):
        return send_from_directory(static_folder_path, path)
    else:
        index_path = os.path.join(static_folder_path, 'index.html')
        if os.path.exists(index_path):
            return send_from_directory(static_folder_path, 'index.html')
        else:
            return "index.html not found", 404

# Socket.IO Events for Real-time Communication

@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    print(f"Client connected: {request.sid}")
    emit('connected', {'status': 'Connected to server'})

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    print(f"Client disconnected: {request.sid}")
    
    # Clean up user session
    if request.sid in active_sessions:
        session_data = active_sessions[request.sid]
        user_id = session_data.get('user_id')
        room_id = session_data.get('room_id')
        
        if room_id and user_id:
            # Remove from room
            room = Room.get_by_code(room_id)
            if room:
                room.remove_participant(user_id)
                
                # Notify other participants
                emit('user_left', {
                    'user_id': user_id,
                    'participants_count': room.get_participant_count()
                }, room=room_id)
        
        # Clean up session data
        del active_sessions[request.sid]
        
        if room_id in room_sessions:
            if request.sid in room_sessions[room_id]:
                room_sessions[room_id].remove(request.sid)
            if not room_sessions[room_id]:
                del room_sessions[room_id]

@socketio.on('join_room')
def handle_join_room(data):
    """Handle user joining a room"""
    room_code = data.get('room_code')
    user_id = data.get('user_id')
    password = data.get('password')
    
    if not room_code or not user_id:
        emit('error', {'message': 'Room code and user ID required'})
        return
    
    # Get room
    room = Room.get_by_code(room_code)
    if not room:
        emit('error', {'message': 'Room not found'})
        return
    
    # Check if user can join
    can_join, message = room.can_join(user_id, password)
    if not can_join:
        emit('error', {'message': message})
        return
    
    # Add participant to room
    success, join_message = room.add_participant(user_id, request.sid)
    if not success:
        emit('error', {'message': join_message})
        return
    
    # Join Socket.IO room
    join_room(room_code)
    
    # Store session data
    active_sessions[request.sid] = {
        'user_id': user_id,
        'room_id': room_code,
        'joined_at': datetime.utcnow()
    }
    
    if room_code not in room_sessions:
        room_sessions[room_code] = []
    room_sessions[room_code].append(request.sid)
    
    # Get user info
    user = User.query.get(user_id)
    
    # Notify others in the room
    emit('user_joined', {
        'user_id': user_id,
        'user_name': user.get_full_name() if user else f'User {user_id}',
        'participants_count': room.get_participant_count(),
        'room_info': room.to_dict()
    }, room=room_code)
    
    # Send current participants to the new user
    participants = room.get_active_participants()
    emit('room_joined', {
        'room': room.to_dict(include_participants=True),
        'participants': [p.to_dict() for p in participants],
        'message': 'Successfully joined room'
    })

@socketio.on('leave_room')
def handle_leave_room(data):
    """Handle user leaving a room"""
    room_code = data.get('room_code')
    user_id = data.get('user_id')
    
    if request.sid in active_sessions:
        session_data = active_sessions[request.sid]
        room_code = room_code or session_data.get('room_id')
        user_id = user_id or session_data.get('user_id')
    
    if room_code and user_id:
        # Remove from room
        room = Room.get_by_code(room_code)
        if room:
            room.remove_participant(user_id)
            
            # Leave Socket.IO room
            leave_room(room_code)
            
            # Notify others
            emit('user_left', {
                'user_id': user_id,
                'participants_count': room.get_participant_count()
            }, room=room_code)
        
        # Clean up session
        if request.sid in active_sessions:
            del active_sessions[request.sid]
        
        if room_code in room_sessions and request.sid in room_sessions[room_code]:
            room_sessions[room_code].remove(request.sid)

# WebRTC Signaling Events

@socketio.on('offer')
def handle_offer(data):
    """Handle WebRTC offer"""
    target_id = data.get('target_id')
    offer = data.get('offer')
    room_code = data.get('room_code')
    
    emit('offer', {
        'offer': offer,
        'sender_id': request.sid,
        'room_code': room_code
    }, room=target_id)

@socketio.on('answer')
def handle_answer(data):
    """Handle WebRTC answer"""
    target_id = data.get('target_id')
    answer = data.get('answer')
    room_code = data.get('room_code')
    
    emit('answer', {
        'answer': answer,
        'sender_id': request.sid,
        'room_code': room_code
    }, room=target_id)

@socketio.on('ice_candidate')
def handle_ice_candidate(data):
    """Handle ICE candidate"""
    target_id = data.get('target_id')
    candidate = data.get('candidate')
    room_code = data.get('room_code')
    
    emit('ice_candidate', {
        'candidate': candidate,
        'sender_id': request.sid,
        'room_code': room_code
    }, room=target_id)

# Call Management Events

@socketio.on('start_call')
def handle_start_call(data):
    """Handle call initiation"""
    room_code = data.get('room_code')
    caller_id = data.get('caller_id')
    call_type = data.get('call_type', 'video')
    
    room = Room.get_by_code(room_code)
    if room:
        # Create call record
        call = Call.create_call(room.id, caller_id, call_type)
        
        # Notify room participants
        emit('call_started', {
            'call_id': call.id,
            'caller_id': caller_id,
            'call_type': call_type,
            'room_code': room_code
        }, room=room_code)

@socketio.on('end_call')
def handle_end_call(data):
    """Handle call termination"""
    call_id = data.get('call_id')
    room_code = data.get('room_code')
    quality_rating = data.get('quality_rating')
    
    if call_id:
        call = Call.query.get(call_id)
        if call:
            call.end_call(quality_rating=quality_rating)
            
            # Notify room participants
            emit('call_ended', {
                'call_id': call_id,
                'duration': call.get_duration_formatted(),
                'room_code': room_code
            }, room=room_code)

# Chat Events

@socketio.on('send_message')
def handle_send_message(data):
    """Handle chat messages"""
    room_code = data.get('room_code')
    message = data.get('message')
    user_id = data.get('user_id')
    
    if room_code and message and user_id:
        user = User.query.get(user_id)
        
        emit('new_message', {
            'message': message,
            'user_id': user_id,
            'user_name': user.get_full_name() if user else f'User {user_id}',
            'timestamp': datetime.utcnow().isoformat(),
            'sender_id': request.sid
        }, room=room_code)

# Participant Status Events

@socketio.on('toggle_mute')
def handle_toggle_mute(data):
    """Handle mute/unmute"""
    room_code = data.get('room_code')
    user_id = data.get('user_id')
    is_muted = data.get('is_muted')
    
    if room_code and user_id is not None:
        room = Room.get_by_code(room_code)
        if room:
            participant = room.get_participant(user_id)
            if participant:
                participant.toggle_mute()
                
                emit('participant_mute_changed', {
                    'user_id': user_id,
                    'is_muted': is_muted
                }, room=room_code)

@socketio.on('toggle_video')
def handle_toggle_video(data):
    """Handle video on/off"""
    room_code = data.get('room_code')
    user_id = data.get('user_id')
    is_video_enabled = data.get('is_video_enabled')
    
    if room_code and user_id is not None:
        room = Room.get_by_code(room_code)
        if room:
            participant = room.get_participant(user_id)
            if participant:
                participant.toggle_video()
                
                emit('participant_video_changed', {
                    'user_id': user_id,
                    'is_video_enabled': is_video_enabled
                }, room=room_code)

# Background task for cleanup
def cleanup_expired_rooms():
    """Background task to clean up expired rooms"""
    with app.app_context():
        expired_count = Room.cleanup_expired_rooms()
        if expired_count > 0:
            print(f"Cleaned up {expired_count} expired rooms")

# Schedule cleanup task (in production, use a proper task scheduler)
@socketio.on('connect')
def schedule_cleanup():
    """Schedule periodic cleanup"""
    # This is a simple approach; in production, use Celery or similar
    socketio.start_background_task(cleanup_expired_rooms)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    socketio.run(app, host='0.0.0.0', port=port, debug=True)
else:
    # For production deployment with gunicorn
    application = socketio
