from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from src.models.call import Call, CallParticipant
from src.models.room import Room
from src.models.user import db

call_bp = Blueprint('call', __name__)

@call_bp.route('/', methods=['POST'])
@login_required
def create_call():
    """Create a new call"""
    try:
        data = request.get_json()
        
        room_id = data.get('room_id')
        call_type = data.get('call_type', 'video')
        
        if not room_id:
            return jsonify({
                'success': False,
                'message': 'Room ID is required'
            }), 400
        
        if call_type not in ['voice', 'video', 'group_voice', 'group_video']:
            return jsonify({
                'success': False,
                'message': 'Invalid call type'
            }), 400
        
        # Verify room exists and user has access
        room = Room.query.get(room_id)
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
        
        # Create call
        call = Call.create_call(room_id, current_user.id, call_type)
        
        return jsonify({
            'success': True,
            'message': 'Call created successfully',
            'call': call.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Failed to create call: {str(e)}'
        }), 500

@call_bp.route('/<int:call_id>', methods=['GET'])
@login_required
def get_call(call_id):
    """Get call details"""
    try:
        call = Call.query.get(call_id)
        
        if not call:
            return jsonify({
                'success': False,
                'message': 'Call not found'
            }), 404
        
        # Check if user has access to this call
        participant = call.get_participant(current_user.id)
        if not participant and call.caller_id != current_user.id:
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        return jsonify({
            'success': True,
            'call': call.to_dict(include_participants=True)
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Failed to get call: {str(e)}'
        }), 500

@call_bp.route('/<int:call_id>/connect', methods=['POST'])
@login_required
def connect_call(call_id):
    """Mark call as connected"""
    try:
        call = Call.query.get(call_id)
        
        if not call:
            return jsonify({
                'success': False,
                'message': 'Call not found'
            }), 404
        
        # Check if user has access to this call
        participant = call.get_participant(current_user.id)
        if not participant and call.caller_id != current_user.id:
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        call.connect_call()
        
        return jsonify({
            'success': True,
            'message': 'Call connected',
            'call': call.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Failed to connect call: {str(e)}'
        }), 500

@call_bp.route('/<int:call_id>/end', methods=['POST'])
@login_required
def end_call(call_id):
    """End a call"""
    try:
        data = request.get_json() or {}
        quality_rating = data.get('quality_rating')
        notes = data.get('notes')
        
        call = Call.query.get(call_id)
        
        if not call:
            return jsonify({
                'success': False,
                'message': 'Call not found'
            }), 404
        
        # Check if user has access to this call
        participant = call.get_participant(current_user.id)
        if not participant and call.caller_id != current_user.id:
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        # Validate quality rating
        if quality_rating is not None:
            if not isinstance(quality_rating, int) or quality_rating < 1 or quality_rating > 5:
                return jsonify({
                    'success': False,
                    'message': 'Quality rating must be between 1 and 5'
                }), 400
        
        call.end_call(quality_rating=quality_rating, notes=notes)
        
        return jsonify({
            'success': True,
            'message': 'Call ended',
            'call': call.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Failed to end call: {str(e)}'
        }), 500

@call_bp.route('/<int:call_id>/join', methods=['POST'])
@login_required
def join_call(call_id):
    """Join a call as participant"""
    try:
        call = Call.query.get(call_id)
        
        if not call:
            return jsonify({
                'success': False,
                'message': 'Call not found'
            }), 404
        
        # Check if call is still active
        if call.status not in ['initiated', 'connected']:
            return jsonify({
                'success': False,
                'message': 'Call is not active'
            }), 400
        
        # Check if user is in the room
        room = call.room
        participant = room.get_participant(current_user.id)
        if not participant:
            return jsonify({
                'success': False,
                'message': 'You must be in the room to join the call'
            }), 403
        
        # Add to call
        call_participant = call.add_participant(current_user.id)
        
        if not call_participant:
            return jsonify({
                'success': False,
                'message': 'Already in call'
            }), 400
        
        return jsonify({
            'success': True,
            'message': 'Joined call successfully',
            'call': call.to_dict(),
            'participant': call_participant.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Failed to join call: {str(e)}'
        }), 500

@call_bp.route('/<int:call_id>/leave', methods=['POST'])
@login_required
def leave_call(call_id):
    """Leave a call"""
    try:
        call = Call.query.get(call_id)
        
        if not call:
            return jsonify({
                'success': False,
                'message': 'Call not found'
            }), 404
        
        success = call.remove_participant(current_user.id)
        
        if not success:
            return jsonify({
                'success': False,
                'message': 'You are not in this call'
            }), 400
        
        return jsonify({
            'success': True,
            'message': 'Left call successfully',
            'call': call.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Failed to leave call: {str(e)}'
        }), 500

@call_bp.route('/history', methods=['GET'])
@login_required
def get_call_history():
    """Get call history for current user"""
    try:
        limit = int(request.args.get('limit', 50))
        page = int(request.args.get('page', 1))
        call_type = request.args.get('type')  # Optional filter by call type
        
        # Get user calls
        calls = Call.get_user_calls(current_user.id, limit=None)
        
        # Filter by type if specified
        if call_type:
            calls = [call for call in calls if call.call_type == call_type]
        
        # Pagination
        start_idx = (page - 1) * limit
        end_idx = start_idx + limit
        paginated_calls = calls[start_idx:end_idx]
        
        return jsonify({
            'success': True,
            'calls': [call.to_dict() for call in paginated_calls],
            'total_count': len(calls),
            'page': page,
            'limit': limit,
            'has_more': end_idx < len(calls)
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Failed to get call history: {str(e)}'
        }), 500

@call_bp.route('/statistics', methods=['GET'])
@login_required
def get_call_statistics():
    """Get call statistics for current user"""
    try:
        stats = Call.get_call_statistics(current_user.id)
        
        return jsonify({
            'success': True,
            'statistics': stats
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Failed to get statistics: {str(e)}'
        }), 500

@call_bp.route('/<int:call_id>/participants', methods=['GET'])
@login_required
def get_call_participants(call_id):
    """Get call participants"""
    try:
        call = Call.query.get(call_id)
        
        if not call:
            return jsonify({
                'success': False,
                'message': 'Call not found'
            }), 404
        
        # Check if user has access to this call
        participant = call.get_participant(current_user.id)
        if not participant and call.caller_id != current_user.id:
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        participants = call.participants
        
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

@call_bp.route('/<int:call_id>/quality', methods=['POST'])
@login_required
def rate_call_quality(call_id):
    """Rate call quality"""
    try:
        data = request.get_json()
        quality_rating = data.get('quality_rating')
        notes = data.get('notes')
        
        if not quality_rating or not isinstance(quality_rating, int) or quality_rating < 1 or quality_rating > 5:
            return jsonify({
                'success': False,
                'message': 'Quality rating must be between 1 and 5'
            }), 400
        
        call = Call.query.get(call_id)
        
        if not call:
            return jsonify({
                'success': False,
                'message': 'Call not found'
            }), 404
        
        # Check if user participated in this call
        participant = call.get_participant(current_user.id)
        if not participant and call.caller_id != current_user.id:
            return jsonify({
                'success': False,
                'message': 'Access denied'
            }), 403
        
        # Update call quality
        call.quality_rating = quality_rating
        if notes:
            call.notes = notes
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Call quality rated successfully',
            'call': call.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Failed to rate call: {str(e)}'
        }), 500

@call_bp.route('/active', methods=['GET'])
@login_required
def get_active_calls():
    """Get active calls for current user"""
    try:
        # Get calls where user is caller or participant and call is active
        active_calls = []
        
        # Calls where user is the caller
        caller_calls = Call.query.filter_by(
            caller_id=current_user.id,
            status='connected'
        ).all()
        
        # Calls where user is a participant
        participant_calls = Call.query.join(CallParticipant).filter(
            CallParticipant.user_id == current_user.id,
            CallParticipant.is_active == True,
            Call.status == 'connected'
        ).all()
        
        # Combine and deduplicate
        all_calls = caller_calls + participant_calls
        seen_ids = set()
        for call in all_calls:
            if call.id not in seen_ids:
                active_calls.append(call)
                seen_ids.add(call.id)
        
        return jsonify({
            'success': True,
            'active_calls': [call.to_dict() for call in active_calls],
            'count': len(active_calls)
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Failed to get active calls: {str(e)}'
        }), 500

