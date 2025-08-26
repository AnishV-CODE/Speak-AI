"""
Authentication routes for CivicComm Dashboard
Handles login, registration, and logout for government officials, doctors, and hospital admins
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import check_password_hash, generate_password_hash

from models import User, db
from services.auth import AuthService

# Create authentication blueprint
auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """User login page and handler"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = bool(request.form.get('remember'))
        
        if not username or not password:
            flash('Please enter both username and password.', 'error')
            return render_template('auth/login.html')
        
        # Authenticate user
        auth_result = AuthService.authenticate_user(username, password)
        
        if auth_result['success']:
            user = User.query.filter_by(username=username).first()
            login_user(user, remember=remember)
            
            # Redirect to next page or dashboard
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            return redirect(url_for('dashboard'))
        else:
            flash(auth_result['message'], 'error')
    
    return render_template('auth/login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """User registration page and handler"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        # Get form data
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        phone_number = request.form.get('phone_number')
        role = request.form.get('role')
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        department = request.form.get('department')
        specialization = request.form.get('specialization')
        employee_id = request.form.get('employee_id')
        
        # Validate required fields
        required_fields = [username, email, password, phone_number, role, first_name, last_name]
        if not all(required_fields):
            flash('Please fill in all required fields.', 'error')
            return render_template('auth/register.html')
        
        # Validate password confirmation
        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('auth/register.html')
        
        # Validate password strength
        if len(password) < 8:
            flash('Password must be at least 8 characters long.', 'error')
            return render_template('auth/register.html')
        
        # Register user
        auth_result = AuthService.register_user(
            username=username,
            email=email,
            password=password,
            phone_number=phone_number,
            role=role,
            first_name=first_name,
            last_name=last_name,
            department=department,
            specialization=specialization,
            employee_id=employee_id
        )
        
        if auth_result['success']:
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('auth.login'))
        else:
            flash(auth_result['message'], 'error')
    
    return render_template('auth/register.html')


@auth_bp.route('/logout')
@login_required
def logout():
    """User logout handler"""
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/profile')
@login_required
def profile():
    """User profile page"""
    return render_template('auth/profile.html', user=current_user)


@auth_bp.route('/profile/update', methods=['POST'])
@login_required
def update_profile():
    """Update user profile"""
    try:
        # Get form data
        update_data = {
            'first_name': request.form.get('first_name'),
            'last_name': request.form.get('last_name'),
            'email': request.form.get('email'),
            'phone_number': request.form.get('phone_number'),
            'department': request.form.get('department'),
            'specialization': request.form.get('specialization'),
            'preferred_language': request.form.get('preferred_language')
        }
        
        # Remove empty values
        update_data = {k: v for k, v in update_data.items() if v}
        
        # Update profile
        auth_result = AuthService.update_user_profile(current_user.id, **update_data)
        
        if auth_result['success']:
            flash('Profile updated successfully!', 'success')
        else:
            flash(auth_result['message'], 'error')
    
    except Exception as e:
        flash(f'Profile update failed: {str(e)}', 'error')
    
    return redirect(url_for('auth.profile'))


# API endpoints for authentication
@auth_bp.route('/api/login', methods=['POST'])
def api_login():
    """API endpoint for user authentication"""
    data = request.get_json()
    
    if not data or not data.get('username') or not data.get('password'):
        return jsonify({'success': False, 'message': 'Username and password required'}), 400
    
    auth_result = AuthService.authenticate_user(data['username'], data['password'])
    
    if auth_result['success']:
        user = User.query.filter_by(username=data['username']).first()
        
        # Generate JWT token
        token_result = AuthService.generate_jwt_token(user.id)
        
        if token_result['success']:
            return jsonify({
                'success': True,
                'message': 'Authentication successful',
                'token': token_result['token'],
                'user': auth_result['user']
            })
        else:
            return jsonify({'success': False, 'message': 'Token generation failed'}), 500
    else:
        return jsonify({'success': False, 'message': auth_result['message']}), 401


@auth_bp.route('/api/register', methods=['POST'])
def api_register():
    """API endpoint for user registration"""
    data = request.get_json()
    
    required_fields = ['username', 'email', 'password', 'phone_number', 'role', 'first_name', 'last_name']
    
    if not data or not all(data.get(field) for field in required_fields):
        return jsonify({'success': False, 'message': 'Missing required fields'}), 400
    
    auth_result = AuthService.register_user(
        username=data['username'],
        email=data['email'],
        password=data['password'],
        phone_number=data['phone_number'],
        role=data['role'],
        first_name=data['first_name'],
        last_name=data['last_name'],
        department=data.get('department'),
        specialization=data.get('specialization'),
        employee_id=data.get('employee_id')
    )
    
    if auth_result['success']:
        return jsonify(auth_result)
    else:
        return jsonify(auth_result), 400


@auth_bp.route('/api/profile', methods=['GET'])
@login_required
def api_profile():
    """API endpoint to get user profile"""
    return jsonify({
        'success': True,
        'user': current_user.to_dict()
    })