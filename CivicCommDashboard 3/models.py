from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app import db


class User(UserMixin, db.Model):
    """Authentication model for doctors, government officials, and hospital admins"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    phone_number = db.Column(db.String(20), unique=True, nullable=False)
    role = db.Column(db.String(20), nullable=False)  # doctor, government_official, hospital_admin
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    department = db.Column(db.String(100), nullable=True)
    specialization = db.Column(db.String(100), nullable=True)  # For doctors
    employee_id = db.Column(db.String(50), unique=True, nullable=True)
    active = db.Column(db.Boolean, default=True)
    is_verified = db.Column(db.Boolean, default=False)
    preferred_language = db.Column(db.String(10), default='en')
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    calls_made = db.relationship('Call', foreign_keys='Call.caller_id', backref='caller', lazy='dynamic')
    calls_received = db.relationship('Call', foreign_keys='Call.receiver_id', backref='receiver', lazy='dynamic')
    conversations = db.relationship('Conversation', backref='user', lazy='dynamic')
    
    def set_password(self, password):
        """Hash and set user password"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check if provided password matches hash"""
        return check_password_hash(self.password_hash, password)
    
    def get_full_name(self):
        """Return user's full name"""
        return f"{self.first_name} {self.last_name}"
    
    def to_dict(self):
        """Convert user to dictionary for JSON responses"""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'phone_number': self.phone_number,
            'role': self.role,
            'full_name': self.get_full_name(),
            'department': self.department,
            'specialization': self.specialization,
            'is_active': self.active,
            'is_verified': self.is_verified,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f'<User {self.username} ({self.role})>'


class Call(db.Model):
    """Model for voice calls with translation features"""
    __tablename__ = 'calls'
    
    id = db.Column(db.Integer, primary_key=True)
    caller_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    receiver_phone = db.Column(db.String(20), nullable=False)  # For calling external numbers
    call_sid = db.Column(db.String(100), unique=True, nullable=True)  # Twilio call SID
    conference_sid = db.Column(db.String(100), nullable=True)  # Twilio conference SID for translation
    status = db.Column(db.String(20), default='initiated')  # initiated, ringing, in_progress, completed, failed
    duration = db.Column(db.Integer, default=0)  # in seconds
    recording_url = db.Column(db.String(500), nullable=True)
    translation_enabled = db.Column(db.Boolean, default=True)
    caller_language = db.Column(db.String(10), default='en')
    receiver_language = db.Column(db.String(10), default='hi')
    ai_assistance_enabled = db.Column(db.Boolean, default=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    started_at = db.Column(db.DateTime, nullable=True)
    ended_at = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    voice_segments = db.relationship('VoiceSegment', backref='call', lazy='dynamic')
    ai_suggestions = db.relationship('AISuggestion', backref='call', lazy='dynamic')
    
    def to_dict(self):
        """Convert call to dictionary for JSON responses"""
        return {
            'id': self.id,
            'caller': self.caller.get_full_name() if self.caller else 'Unknown',
            'receiver_phone': self.receiver_phone,
            'status': self.status,
            'duration': self.duration,
            'translation_enabled': self.translation_enabled,
            'caller_language': self.caller_language,
            'receiver_language': self.receiver_language,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'ended_at': self.ended_at.isoformat() if self.ended_at else None
        }
    
    def __repr__(self):
        return f'<Call {self.id}: {self.caller.username if self.caller else "Unknown"} -> {self.receiver_phone}>'


class VoiceSegment(db.Model):
    """Model for storing voice call segments with translations"""
    __tablename__ = 'voice_segments'
    
    id = db.Column(db.Integer, primary_key=True)
    call_id = db.Column(db.Integer, db.ForeignKey('calls.id'), nullable=False)
    speaker = db.Column(db.String(20), nullable=False)  # 'caller' or 'receiver'
    original_audio_url = db.Column(db.String(500), nullable=True)
    original_text = db.Column(db.Text, nullable=True)
    translated_text = db.Column(db.Text, nullable=True)
    translated_audio_url = db.Column(db.String(500), nullable=True)
    source_language = db.Column(db.String(10), nullable=False)
    target_language = db.Column(db.String(10), nullable=False)
    confidence_score = db.Column(db.Float, default=0.0)
    processing_status = db.Column(db.String(20), default='pending')  # pending, processing, completed, failed
    
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    duration = db.Column(db.Float, default=0.0)  # in seconds
    
    def to_dict(self):
        """Convert voice segment to dictionary"""
        return {
            'id': self.id,
            'speaker': self.speaker,
            'original_text': self.original_text,
            'translated_text': self.translated_text,
            'source_language': self.source_language,
            'target_language': self.target_language,
            'confidence_score': self.confidence_score,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'duration': self.duration
        }


class AISuggestion(db.Model):
    """Model for AI-powered communication suggestions"""
    __tablename__ = 'ai_suggestions'
    
    id = db.Column(db.Integer, primary_key=True)
    call_id = db.Column(db.Integer, db.ForeignKey('calls.id'), nullable=False)
    context = db.Column(db.Text, nullable=False)  # Conversation context
    suggestion_type = db.Column(db.String(50), nullable=False)  # response, clarification, escalation
    suggestion_text = db.Column(db.Text, nullable=False)
    confidence_score = db.Column(db.Float, default=0.0)
    language = db.Column(db.String(10), default='en')
    used = db.Column(db.Boolean, default=False)
    user_rating = db.Column(db.Integer, nullable=True)  # 1-5 rating
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert AI suggestion to dictionary"""
        return {
            'id': self.id,
            'suggestion_type': self.suggestion_type,
            'suggestion_text': self.suggestion_text,
            'confidence_score': self.confidence_score,
            'language': self.language,
            'used': self.used,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Conversation(db.Model):
    """Model for storing conversation data"""
    __tablename__ = 'conversations'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    caller_id = db.Column(db.String(100), nullable=False)
    caller_location = db.Column(db.String(200))
    source_language = db.Column(db.String(50), nullable=False)
    target_language = db.Column(db.String(50), nullable=False)
    original_text = db.Column(db.Text)
    translated_text = db.Column(db.Text)
    confidence_score = db.Column(db.Float)
    status = db.Column(db.String(20), default='active')  # active, completed, flagged
    priority = db.Column(db.String(20), default='normal')  # low, normal, high, urgent
    sentiment = db.Column(db.String(20))  # positive, neutral, negative
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    flagged = db.Column(db.Boolean, default=False)
    agent_response = db.Column(db.Text)
    duration = db.Column(db.Integer)  # in seconds
    
    # Relationships
    messages = db.relationship('ConversationMessage', backref='conversation', lazy='dynamic')


class ConversationMessage(db.Model):
    """Model for individual messages within a conversation"""
    __tablename__ = 'conversation_messages'
    
    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey('conversations.id'), nullable=False)
    sender = db.Column(db.String(20), nullable=False)  # 'citizen' or 'agent'
    original_text = db.Column(db.Text)
    translated_text = db.Column(db.Text)
    confidence_score = db.Column(db.Float)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    message_type = db.Column(db.String(20), default='text')  # text, voice, system


class SystemSettings(db.Model):
    """Model for system configuration"""
    __tablename__ = 'system_settings'
    
    id = db.Column(db.Integer, primary_key=True)
    setting_key = db.Column(db.String(100), unique=True, nullable=False)
    setting_value = db.Column(db.Text)
    description = db.Column(db.Text)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)