"""
Authentication service for CivicComm Dashboard
Handles user registration, login, and session management
"""

import os
import jwt
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify, session, current_app
from flask_login import current_user, login_required as flask_login_required
from werkzeug.security import generate_password_hash, check_password_hash

from models import User, db


class AuthService:
    """Service class for authentication operations"""
    
    @staticmethod
    def register_user(username, email, password, phone_number, role, first_name, last_name, 
                     department=None, specialization=None, employee_id=None):
        """Register a new user"""
        try:
            # Check if user already exists
            if User.query.filter_by(username=username).first():
                return {'success': False, 'message': 'Username already exists'}
            
            if User.query.filter_by(email=email).first():
                return {'success': False, 'message': 'Email already registered'}
            
            if User.query.filter_by(phone_number=phone_number).first():
                return {'success': False, 'message': 'Phone number already registered'}
            
            # Validate role
            valid_roles = ['doctor', 'government_official', 'hospital_admin']
            if role not in valid_roles:
                return {'success': False, 'message': 'Invalid role specified'}
            
            # Create new user
            user = User(
                username=username,
                email=email,
                phone_number=phone_number,
                role=role,
                first_name=first_name,
                last_name=last_name,
                department=department,
                specialization=specialization,
                employee_id=employee_id
            )
            user.set_password(password)
            
            db.session.add(user)
            db.session.commit()
            
            return {
                'success': True, 
                'message': 'User registered successfully',
                'user': user.to_dict()
            }
            
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': f'Registration failed: {str(e)}'}
    
    @staticmethod
    def authenticate_user(username, password):
        """Authenticate user credentials"""
        try:
            user = User.query.filter_by(username=username).first()
            
            if user and user.check_password(password):
                if not user.active:
                    return {'success': False, 'message': 'Account is deactivated'}
                
                # Update last login
                user.last_login = datetime.utcnow()
                db.session.commit()
                
                return {
                    'success': True,
                    'message': 'Authentication successful',
                    'user': user.to_dict()
                }
            else:
                return {'success': False, 'message': 'Invalid username or password'}
                
        except Exception as e:
            return {'success': False, 'message': f'Authentication failed: {str(e)}'}
    
    @staticmethod
    def generate_jwt_token(user_id, expires_in_hours=24):
        """Generate JWT token for user session"""
        try:
            payload = {
                'user_id': user_id,
                'exp': datetime.utcnow() + timedelta(hours=expires_in_hours),
                'iat': datetime.utcnow()
            }
            
            secret_key = current_app.config.get('SECRET_KEY') or 'default-secret-key'
            token = jwt.encode(payload, secret_key, algorithm='HS256')
            
            return {'success': True, 'token': token}
            
        except Exception as e:
            return {'success': False, 'message': f'Token generation failed: {str(e)}'}
    
    @staticmethod
    def verify_jwt_token(token):
        """Verify JWT token and return user info"""
        try:
            secret_key = current_app.config.get('SECRET_KEY') or 'default-secret-key'
            payload = jwt.decode(token, secret_key, algorithms=['HS256'])
            
            user = User.query.get(payload['user_id'])
            if user and user.active:
                return {'success': True, 'user': user.to_dict()}
            else:
                return {'success': False, 'message': 'User not found or inactive'}
                
        except jwt.ExpiredSignatureError:
            return {'success': False, 'message': 'Token has expired'}
        except jwt.InvalidTokenError:
            return {'success': False, 'message': 'Invalid token'}
        except Exception as e:
            return {'success': False, 'message': f'Token verification failed: {str(e)}'}
    
    @staticmethod
    def get_user_by_id(user_id):
        """Get user by ID"""
        try:
            user = User.query.get(user_id)
            if user:
                return {'success': True, 'user': user.to_dict()}
            else:
                return {'success': False, 'message': 'User not found'}
        except Exception as e:
            return {'success': False, 'message': f'User retrieval failed: {str(e)}'}
    
    @staticmethod
    def update_user_profile(user_id, **kwargs):
        """Update user profile information"""
        try:
            user = User.query.get(user_id)
            if not user:
                return {'success': False, 'message': 'User not found'}
            
            # Update allowed fields
            allowed_fields = ['first_name', 'last_name', 'email', 'phone_number', 
                            'department', 'specialization', 'preferred_language']
            
            for field, value in kwargs.items():
                if field in allowed_fields and hasattr(user, field):
                    setattr(user, field, value)
            
            user.updated_at = datetime.utcnow()
            db.session.commit()
            
            return {
                'success': True,
                'message': 'Profile updated successfully',
                'user': user.to_dict()
            }
            
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': f'Profile update failed: {str(e)}'}


def role_required(*allowed_roles):
    """Decorator to require specific user roles"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return jsonify({'error': 'Authentication required'}), 401
            
            if current_user.role not in allowed_roles:
                return jsonify({'error': 'Insufficient permissions'}), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def api_login_required(f):
    """Decorator for API endpoints requiring authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Check for JWT token in headers
        token = request.headers.get('Authorization')
        if token and token.startswith('Bearer '):
            token = token[7:]  # Remove 'Bearer ' prefix
            result = AuthService.verify_jwt_token(token)
            if result['success']:
                request.current_user = result['user']
                return f(*args, **kwargs)
        
        # Fallback to session-based authentication
        if current_user.is_authenticated:
            request.current_user = current_user.to_dict()
            return f(*args, **kwargs)
        
        return jsonify({'error': 'Authentication required'}), 401
    
    return decorated_function