from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from src.models.room import Room, RoomParticipant
from src.models.user import db

room_bp = Blueprint('room', __name__)

@room_bp.route('/', methods=['POST'])
@login_required
def create_room():
    """Create a new room"""
    try:
        data = request.get_json()
        
        # Validate required fields
        room_name = data.get('room_name', '').strip()
        if not room_name:
            return jsonify({
                'success': False,
                'message': 'Room name is required'
            }), 400
        
        room_type = data.get('room_type', 'video')
        if room_type not in ['voice', 'video']:
            return jsonify({
                'success': False,
                'message': 'Room type must be "voice" or "video"'
            }), 400
        
        # Optional parameters
        max_participants = data.get('max_participants', 10)
        is_private = data.get('is_private', False)
        password = data.get('password', '').strip() if is_private else None
        expires_in_hours = data.get('expires_in_hours', 24)
        
        # Validate max participants
        if max_participants < 2 or max_participants > 50:
            return jsonify({
                'success': False,
                'message': 'Max participants must be between 2 and 50'
            }), 400
        
        # Create room
        room = Room.create_room(
            creator_id=current_user.id,
            room_name=room_name,
            room_type=room_type,
            max_participants=max_participants,
            is_private=is_private,
            password=password,
            expires_in_hours=expires_in_hours
        )
        
        return jsonify({
            'success': True,
            'message': 'Room created successfully',
            'room': room.to_dict(),
            'room_link': room.get_room_link(request.host_url)
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Failed to create room: {str(e)}'
        }), 500

@room_bp.route('/<room_code>', methods=['GET'])
def get_room(room_code):
    """Get room information"""
    try:
        room = Room.get_by_code(room_code)
        
        if not room:
            return jsonify({
                'success': False,
                'message': 'Room not found'
            }), 404
        
        # Check if room is expired
        if room.is_expired():
            return jsonify({
                'success': False,
                'message': 'Room has expired'
            }), 410
        
        return jsonify({
            'success': True,
            'room': room.to_dict(include_participants=True)
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Failed to get room: {str(e)}'
        }), 500

@room_bp.route('/<room_code>/join', methods=['POST'])
@login_required
def join_room(room_code):
    """Join a room"""
    try:
        data = request.get_json() or {}
        password = data.get('password', '')
        
        room = Room.get_by_code(room_code)
        
        if not room:
            return jsonify({
                'success': False,
                'message': 'Room not found'
            }), 404
        
        # Check if user can join
        can_join, message = room.can_join(current_user.id, password)
        if not can_join:
            return jsonify({
                'success': False,
                'message': message
            }), 400
        
        # Add participant
        success, join_message = room.add_participant(current_user.id)
        if not success:
            return jsonify({
                'success': False,
                'message': join_message
            }), 400
        
        return jsonify({
            'success': True,
            'message': 'Joined room successfully',
            'room': room.to_dict(include_participants=True)
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Failed to join room: {str(e)}'
        }), 500

@room_bp.route('/<room_code>/leave', methods=['POST'])
@login_required
def leave_room(room_code):
    """Leave a room"""
    try:
        room = Room.get_by_code(room_code)
        
        if not room:
            return jsonify({
                'success': False,
                'message': 'Room not found'
            }), 404
        
        success = room.remove_participant(current_user.id)
        
        if not success:
            return jsonify({
                'success': False,
                'message': 'You are not in this room'
            }), 400
        
        return jsonify({
            'success': True,
            'message': 'Left room successfully',
            'participants_count': room.get_participant_count()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Failed to leave room: {str(e)}'
        }), 500

@room_bp.route('/my-rooms', methods=['GET'])
@login_required
def get_my_rooms():
    """Get rooms created by current user"""
    try:
        active_only = request.args.get('active_only', 'true').lower() == 'true'
        
        rooms = Room.get_user_rooms(current_user.id, active_only=active_only)
        
        return jsonify({
            'success': True,
            'rooms': [room.to_dict(include_participants=True) for room in rooms],
            'count': len(rooms)
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Failed to get rooms: {str(e)}'
        }), 500

@room_bp.route('/<room_code>/participants', methods=['GET'])
@login_required
def get_room_participants(room_code):
    """Get room participants"""
    try:
        room = Room.get_by_code(room_code)
        
        if not room:
            return jsonify({
                'success': False,
                'message': 'Room not found'
            }), 404
        
        # Check if user is in the room or is the creator
        participant = room.get_participant(current_user.id)
        if not participant and room.creator_id != current_user.id:
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        participants = room.get_active_participants()
        
        return jsonify({
            'success': True,
            'participants': [p.to_dict() for p in participants],
            'count': len(participants)
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Failed to get participants: {str(e)}'
        }), 500

@room_bp.route('/<room_code>/deactivate', methods=['POST'])
@login_required
def deactivate_room(room_code):
    """Deactivate a room (only creator can do this)"""
    try:
        room = Room.get_by_code(room_code)
        
        if not room:
            return jsonify({
                'success': False,
                'message': 'Room not found'
            }), 404
        
        # Check if user is the creator
        if room.creator_id != current_user.id:
            return jsonify({
                'success': False,
                'message': 'Only the room creator can deactivate the room'
            }), 403
        
        room.deactivate()
        
        return jsonify({
            'success': True,
            'message': 'Room deactivated successfully'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Failed to deactivate room: {str(e)}'
        }), 500

@room_bp.route('/<room_code>/kick/<int:user_id>', methods=['POST'])
@login_required
def kick_participant(room_code, user_id):
    """Kick a participant from the room (only creator can do this)"""
    try:
        room = Room.get_by_code(room_code)
        
        if not room:
            return jsonify({
                'success': False,
                'message': 'Room not found'
            }), 404
        
        # Check if user is the creator
        if room.creator_id != current_user.id:
            return jsonify({
                'success': False,
                'message': 'Only the room creator can kick participants'
            }), 403
        
        # Cannot kick yourself
        if user_id == current_user.id:
            return jsonify({
                'success': False,
                'message': 'Cannot kick yourself'
            }), 400
        
        success = room.remove_participant(user_id)
        
        if not success:
            return jsonify({
                'success': False,
                'message': 'User is not in this room'
            }), 400
        
        return jsonify({
            'success': True,
            'message': 'Participant kicked successfully',
            'participants_count': room.get_participant_count()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Failed to kick participant: {str(e)}'
        }), 500

@room_bp.route('/cleanup-expired', methods=['POST'])
@login_required
def cleanup_expired_rooms():
    """Cleanup expired rooms (admin function)"""
    try:
        # For now, any authenticated user can trigger cleanup
        # In production, this should be restricted to admin users
        expired_count = Room.cleanup_expired_rooms()
        
        return jsonify({
            'success': True,
            'message': f'Cleaned up {expired_count} expired rooms',
            'expired_count': expired_count
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Cleanup failed: {str(e)}'
        }), 500

@room_bp.route('/validate-code/<room_code>', methods=['GET'])
def validate_room_code(room_code):
    """Validate if a room code exists and is accessible"""
    try:
        room = Room.get_by_code(room_code)
        
        if not room:
            return jsonify({
                'success': False,
                'valid': False,
                'message': 'Room not found'
            }), 404
        
        if room.is_expired():
            return jsonify({
                'success': False,
                'valid': False,
                'message': 'Room has expired'
            }), 410
        
        return jsonify({
            'success': True,
            'valid': True,
            'room_info': {
                'room_name': room.room_name,
                'room_type': room.room_type,
                'is_private': room.is_private,
                'current_participants': room.get_participant_count(),
                'max_participants': room.max_participants,
                'is_full': room.is_full()
            }
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Validation failed: {str(e)}'
        }), 500

@room_bp.route('/generate-link/<room_code>', methods=['GET'])
@login_required
def generate_room_link(room_code):
    """Generate shareable room link"""
    try:
        room = Room.get_by_code(room_code)
        
        if not room:
            return jsonify({
                'success': False,
                'message': 'Room not found'
            }), 404
        
        # Check if user is the creator or a participant
        participant = room.get_participant(current_user.id)
        if not participant and room.creator_id != current_user.id:
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        room_link = room.get_room_link(request.host_url)
        
        return jsonify({
            'success': True,
            'room_link': room_link,
            'room_code': room_code,
            'room_name': room.room_name
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Failed to generate link: {str(e)}'
        }), 500

