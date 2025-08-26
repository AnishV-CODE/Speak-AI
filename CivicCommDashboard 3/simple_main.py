#!/usr/bin/env python3
"""
Simple main entry point for CivicComm Dashboard
This version runs without SocketIO to ensure compatibility
"""

import os
import logging
from flask import Flask, render_template, request, jsonify, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from werkzeug.middleware.proxy_fix import ProxyFix
from datetime import datetime, timedelta
import json
import random

# Configure logging
logging.basicConfig(level=logging.DEBUG)

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)

# Create the app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Configure the database
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///civiccomm.db")
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}

# Initialize database
db.init_app(app)

# Models
class Conversation(db.Model):
    """Model for storing conversation data"""
    id = db.Column(db.Integer, primary_key=True)
    caller_id = db.Column(db.String(100), nullable=False)
    caller_location = db.Column(db.String(200))
    source_language = db.Column(db.String(50), nullable=False)
    target_language = db.Column(db.String(50), nullable=False)
    original_text = db.Column(db.Text)
    translated_text = db.Column(db.Text)
    confidence_score = db.Column(db.Float)
    status = db.Column(db.String(20), default='active')
    priority = db.Column(db.String(20), default='normal')
    sentiment = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    flagged = db.Column(db.Boolean, default=False)
    agent_response = db.Column(db.Text)
    duration = db.Column(db.Integer)

class ConversationMessage(db.Model):
    """Model for individual messages within a conversation"""
    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey('conversation.id'), nullable=False)
    sender = db.Column(db.String(20), nullable=False)
    original_text = db.Column(db.Text)
    translated_text = db.Column(db.Text)
    confidence_score = db.Column(db.Float)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    message_type = db.Column(db.String(20), default='text')

class SystemSettings(db.Model):
    """Model for system configuration"""
    id = db.Column(db.Integer, primary_key=True)
    setting_key = db.Column(db.String(100), unique=True, nullable=False)
    setting_value = db.Column(db.Text)
    description = db.Column(db.Text)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# Mock data functions
def generate_mock_conversation():
    """Generate a mock conversation with realistic data"""
    language_data = {
        'Hindi': ['मुझे सरकारी योजना के बारे में जानकारी चाहिए', 'मेरे दस्तावेज़ में समस्या है'],
        'Bengali': ['আমার রেশন কার্ডের সমস্যা আছে', 'স্বাস্থ্য বীমা সম্পর্কে জানতে চাই'],
        'Tamil': ['என் வேலை அட்டையில் பிரச்சினை உள்ளது', 'கல்வி உதவித்தொகை பற்றி தெரிந்து கொள்ள வேண்டும்']
    }
    
    translations = {
        'मुझे सरकारी योजना के बारे में जानकारी चाहिए': 'I need information about government schemes',
        'मेरे दस्तावेज़ में समस्या है': 'There is a problem with my documents',
        'আমার রেশন কার্ডের সমস্যা আছে': 'I have a problem with my ration card',
        'স্বাস্থ্য বীমা সম্পর্কে জানতে চাই': 'I want to know about health insurance',
        'என் வேலை அட்டையில் பிரச்சினை உள்ளது': 'There is a problem with my job card',
        'கல்வி உதவித்தொகை பற்றி தெரிந்து கொள்ள வேண்டும்': 'I need to know about educational scholarship'
    }
    
    locations = ['New Delhi, Delhi', 'Mumbai, Maharashtra', 'Kolkata, West Bengal', 'Chennai, Tamil Nadu']
    
    source_lang = random.choice(list(language_data.keys()))
    original_text = random.choice(language_data[source_lang])
    translated_text = translations.get(original_text, "Translation not available")
    
    conversation = Conversation()
    conversation.caller_id = f"CALL_{random.randint(1000, 9999)}"
    conversation.caller_location = random.choice(locations)
    conversation.source_language = source_lang
    conversation.target_language = 'English'
    conversation.original_text = original_text
    conversation.translated_text = translated_text
    conversation.confidence_score = round(random.uniform(0.75, 0.98), 2)
    conversation.status = random.choice(['active', 'responded', 'completed'])
    conversation.priority = random.choice(['low', 'normal', 'high', 'urgent'])
    conversation.sentiment = random.choice(['positive', 'neutral', 'negative'])
    conversation.created_at = datetime.utcnow() - timedelta(minutes=random.randint(0, 120))
    conversation.duration = random.randint(60, 600)
    
    return conversation

def get_system_metrics():
    """Get system performance metrics"""
    return {
        'active_conversations': random.randint(15, 45),
        'completed_today': random.randint(150, 300),
        'avg_response_time': f"{random.randint(30, 90)} seconds",
        'translation_accuracy': f"{random.randint(92, 98)}%",
        'languages_supported': 3,
        'uptime': "99.8%"
    }

def get_language_stats():
    """Get language usage statistics"""
    return {
        'total_languages': 3,
        'most_used': 'Hindi',
        'language_distribution': {
            'Hindi': 35,
            'Bengali': 25,
            'Tamil': 20,
            'English': 15,
            'Others': 5
        }
    }

# Routes
@app.route('/')
def dashboard():
    """Main dashboard view"""
    conversations = Conversation.query.order_by(Conversation.created_at.desc()).limit(20).all()
    metrics = get_system_metrics()
    return render_template('dashboard.html', conversations=conversations, metrics=metrics)

@app.route('/conversation/<int:conversation_id>')
def conversation_detail(conversation_id):
    """Detailed view of a specific conversation"""
    conversation = Conversation.query.get_or_404(conversation_id)
    messages = ConversationMessage.query.filter_by(conversation_id=conversation_id)\
                                      .order_by(ConversationMessage.timestamp).all()
    return render_template('conversation.html', conversation=conversation, messages=messages)

@app.route('/admin')
def admin_panel():
    """Administrative panel"""
    settings = SystemSettings.query.all()
    language_stats = get_language_stats()
    return render_template('admin.html', settings=settings, language_stats=language_stats)

@app.route('/api/conversations')
def api_conversations():
    """API endpoint for conversations with filtering"""
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '')
    language = request.args.get('language', '')
    priority = request.args.get('priority', '')
    
    query = Conversation.query
    
    if status:
        query = query.filter(Conversation.status == status)
    if language:
        query = query.filter(Conversation.source_language == language)
    if priority:
        query = query.filter(Conversation.priority == priority)
    
    conversations = query.order_by(Conversation.created_at.desc())\
                        .paginate(page=page, per_page=10, error_out=False)
    
    return jsonify({
        'conversations': [{
            'id': conv.id,
            'caller_id': conv.caller_id,
            'caller_location': conv.caller_location,
            'source_language': conv.source_language,
            'target_language': conv.target_language,
            'status': conv.status,
            'priority': conv.priority,
            'confidence_score': conv.confidence_score,
            'sentiment': conv.sentiment,
            'created_at': conv.created_at.isoformat(),
            'flagged': conv.flagged
        } for conv in conversations.items],
        'total': conversations.total,
        'pages': conversations.pages,
        'current_page': page
    })

@app.route('/api/flag_conversation/<int:conversation_id>', methods=['POST'])
def flag_conversation(conversation_id):
    """Flag a conversation for review"""
    conversation = Conversation.query.get_or_404(conversation_id)
    conversation.flagged = True
    conversation.status = 'flagged'
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/respond/<int:conversation_id>', methods=['POST'])
def respond_to_conversation(conversation_id):
    """Add agent response to conversation"""
    conversation = Conversation.query.get_or_404(conversation_id)
    data = request.get_json()
    
    response_text = data.get('response', '')
    
    # Create new message
    message = ConversationMessage()
    message.conversation_id = conversation_id
    message.sender = 'agent'
    message.original_text = response_text
    message.translated_text = response_text
    message.confidence_score = 0.95
    message.message_type = 'text'
    
    # Update conversation
    conversation.agent_response = response_text
    conversation.status = 'responded'
    conversation.updated_at = datetime.utcnow()
    
    db.session.add(message)
    db.session.commit()
    
    return jsonify({'success': True})

@app.route('/generate_mock_data')
def generate_mock_data_route():
    """Generate mock conversation data for demonstration"""
    conversation = generate_mock_conversation()
    db.session.add(conversation)
    db.session.commit()
    return redirect(url_for('dashboard'))

@app.route('/export_conversations')
def export_conversations():
    """Export conversations as JSON"""
    conversations = Conversation.query.all()
    
    export_data = []
    for conv in conversations:
        messages = ConversationMessage.query.filter_by(conversation_id=conv.id).all()
        
        export_data.append({
            'conversation_id': conv.id,
            'caller_id': conv.caller_id,
            'caller_location': conv.caller_location,
            'source_language': conv.source_language,
            'target_language': conv.target_language,
            'status': conv.status,
            'priority': conv.priority,
            'confidence_score': conv.confidence_score,
            'sentiment': conv.sentiment,
            'created_at': conv.created_at.isoformat(),
            'flagged': conv.flagged,
            'messages': [{
                'sender': msg.sender,
                'original_text': msg.original_text,
                'translated_text': msg.translated_text,
                'timestamp': msg.timestamp.isoformat()
            } for msg in messages]
        })
    
    response = app.response_class(
        response=json.dumps(export_data, indent=2),
        status=200,
        mimetype='application/json'
    )
    response.headers['Content-Disposition'] = 'attachment; filename=conversations_export.json'
    return response

# Initialize database and run
with app.app_context():
    db.create_all()
    
    # Add some initial test data if database is empty
    if Conversation.query.count() == 0:
        for _ in range(5):
            conversation = generate_mock_conversation()
            db.session.add(conversation)
        db.session.commit()
        print("✓ Added initial test data")

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)