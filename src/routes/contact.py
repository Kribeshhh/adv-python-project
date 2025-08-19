from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from src.models.contact import Contact
from src.models.user import db

contact_bp = Blueprint('contact', __name__)

@contact_bp.route('/', methods=['GET'])
@login_required
def get_contacts():
    """Get all contacts for the current user"""
    try:
        # Get query parameters
        favorites_only = request.args.get('favorites_only', 'false').lower() == 'true'
        search_term = request.args.get('search', '').strip()
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 50))
        
        # Get contacts
        contacts = Contact.get_user_contacts(
            user_id=current_user.id,
            favorites_only=favorites_only,
            search_term=search_term if search_term else None
        )
        
        # Pagination
        start_idx = (page - 1) * per_page
        end_idx = start_idx + per_page
        paginated_contacts = contacts[start_idx:end_idx]
        
        return jsonify({
            'success': True,
            'contacts': [contact.to_dict() for contact in paginated_contacts],
            'total_count': len(contacts),
            'page': page,
            'per_page': per_page,
            'has_more': end_idx < len(contacts)
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Failed to get contacts: {str(e)}'
        }), 500

@contact_bp.route('/<int:contact_id>', methods=['GET'])
@login_required
def get_contact(contact_id):
    """Get a specific contact"""
    try:
        contact = Contact.get_contact_by_id(contact_id, current_user.id)
        
        if not contact:
            return jsonify({
                'success': False,
                'message': 'Contact not found'
            }), 404
        
        return jsonify({
            'success': True,
            'contact': contact.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Failed to get contact: {str(e)}'
        }), 500

@contact_bp.route('/', methods=['POST'])
@login_required
def create_contact():
    """Create a new contact"""
    try:
        data = request.get_json()
        
        # Validate required fields
        if not data.get('first_name') or not data.get('last_name'):
            return jsonify({
                'success': False,
                'message': 'First name and last name are required'
            }), 400
        
        # Validate that at least one contact method is provided
        if not data.get('email') and not data.get('phone'):
            return jsonify({
                'success': False,
                'message': 'At least one contact method (email or phone) is required'
            }), 400
        
        # Create contact
        contact = Contact.create_contact(
            user_id=current_user.id,
            first_name=data['first_name'].strip(),
            last_name=data['last_name'].strip(),
            email=data.get('email', '').strip() or None,
            phone=data.get('phone', '').strip() or None,
            company=data.get('company', '').strip() or None,
            job_title=data.get('job_title', '').strip() or None,
            address=data.get('address', '').strip() or None,
            notes=data.get('notes', '').strip() or None,
            is_favorite=data.get('is_favorite', False)
        )
        
        return jsonify({
            'success': True,
            'message': 'Contact created successfully',
            'contact': contact.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Failed to create contact: {str(e)}'
        }), 500

@contact_bp.route('/<int:contact_id>', methods=['PUT'])
@login_required
def update_contact(contact_id):
    """Update a contact"""
    try:
        contact = Contact.get_contact_by_id(contact_id, current_user.id)
        
        if not contact:
            return jsonify({
                'success': False,
                'message': 'Contact not found'
            }), 404
        
        data = request.get_json()
        
        # Validate required fields if provided
        if 'first_name' in data and not data['first_name'].strip():
            return jsonify({
                'success': False,
                'message': 'First name cannot be empty'
            }), 400
        
        if 'last_name' in data and not data['last_name'].strip():
            return jsonify({
                'success': False,
                'message': 'Last name cannot be empty'
            }), 400
        
        # Prepare update data
        update_data = {}
        updatable_fields = [
            'first_name', 'last_name', 'email', 'phone',
            'company', 'job_title', 'address', 'notes', 'is_favorite'
        ]
        
        for field in updatable_fields:
            if field in data:
                if field in ['email', 'phone', 'company', 'job_title', 'address', 'notes']:
                    # Strip and convert empty strings to None
                    value = data[field].strip() if data[field] else None
                    update_data[field] = value
                else:
                    update_data[field] = data[field]
        
        # Update contact
        contact.update_contact(**update_data)
        
        return jsonify({
            'success': True,
            'message': 'Contact updated successfully',
            'contact': contact.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Failed to update contact: {str(e)}'
        }), 500

@contact_bp.route('/<int:contact_id>', methods=['DELETE'])
@login_required
def delete_contact(contact_id):
    """Delete a contact"""
    try:
        success = Contact.delete_contact(contact_id, current_user.id)
        
        if not success:
            return jsonify({
                'success': False,
                'message': 'Contact not found'
            }), 404
        
        return jsonify({
            'success': True,
            'message': 'Contact deleted successfully'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Failed to delete contact: {str(e)}'
        }), 500

@contact_bp.route('/<int:contact_id>/favorite', methods=['POST'])
@login_required
def toggle_favorite(contact_id):
    """Toggle favorite status of a contact"""
    try:
        contact = Contact.get_contact_by_id(contact_id, current_user.id)
        
        if not contact:
            return jsonify({
                'success': False,
                'message': 'Contact not found'
            }), 404
        
        is_favorite = contact.toggle_favorite()
        
        return jsonify({
            'success': True,
            'message': f'Contact {"added to" if is_favorite else "removed from"} favorites',
            'is_favorite': is_favorite,
            'contact': contact.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Failed to toggle favorite: {str(e)}'
        }), 500

@contact_bp.route('/search', methods=['GET'])
@login_required
def search_contacts():
    """Search contacts"""
    try:
        search_term = request.args.get('q', '').strip()
        
        if not search_term:
            return jsonify({
                'success': False,
                'message': 'Search term is required'
            }), 400
        
        contacts = Contact.search_contacts(current_user.id, search_term)
        
        return jsonify({
            'success': True,
            'contacts': [contact.to_dict() for contact in contacts],
            'search_term': search_term,
            'count': len(contacts)
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Search failed: {str(e)}'
        }), 500

@contact_bp.route('/favorites', methods=['GET'])
@login_required
def get_favorites():
    """Get favorite contacts"""
    try:
        contacts = Contact.get_user_contacts(current_user.id, favorites_only=True)
        
        return jsonify({
            'success': True,
            'contacts': [contact.to_dict() for contact in contacts],
            'count': len(contacts)
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Failed to get favorites: {str(e)}'
        }), 500

@contact_bp.route('/stats', methods=['GET'])
@login_required
def get_contact_stats():
    """Get contact statistics"""
    try:
        all_contacts = Contact.get_user_contacts(current_user.id)
        favorites_count = Contact.get_favorites_count(current_user.id)
        
        # Calculate additional stats
        contacts_with_email = len([c for c in all_contacts if c.email])
        contacts_with_phone = len([c for c in all_contacts if c.phone])
        contacts_with_company = len([c for c in all_contacts if c.company])
        
        stats = {
            'total_contacts': len(all_contacts),
            'favorites_count': favorites_count,
            'contacts_with_email': contacts_with_email,
            'contacts_with_phone': contacts_with_phone,
            'contacts_with_company': contacts_with_company,
            'can_call_count': len([c for c in all_contacts if c.can_call()]),
            'can_video_call_count': len([c for c in all_contacts if c.can_video_call()])
        }
        
        return jsonify({
            'success': True,
            'stats': stats
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Failed to get stats: {str(e)}'
        }), 500

@contact_bp.route('/export', methods=['GET'])
@login_required
def export_contacts():
    """Export contacts as JSON"""
    try:
        contacts = Contact.get_user_contacts(current_user.id)
        
        export_data = {
            'user': current_user.get_full_name(),
            'export_date': db.func.now(),
            'total_contacts': len(contacts),
            'contacts': [contact.to_dict() for contact in contacts]
        }
        
        return jsonify({
            'success': True,
            'data': export_data
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Export failed: {str(e)}'
        }), 500

@contact_bp.route('/bulk-delete', methods=['POST'])
@login_required
def bulk_delete_contacts():
    """Delete multiple contacts"""
    try:
        data = request.get_json()
        contact_ids = data.get('contact_ids', [])
        
        if not contact_ids:
            return jsonify({
                'success': False,
                'message': 'No contact IDs provided'
            }), 400
        
        deleted_count = 0
        for contact_id in contact_ids:
            if Contact.delete_contact(contact_id, current_user.id):
                deleted_count += 1
        
        return jsonify({
            'success': True,
            'message': f'Deleted {deleted_count} contacts',
            'deleted_count': deleted_count
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'Bulk delete failed: {str(e)}'
        }), 500

