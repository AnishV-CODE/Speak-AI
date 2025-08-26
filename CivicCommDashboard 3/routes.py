from flask import render_template, request, jsonify, redirect, url_for
from flask_socketio import emit
from app import app, db, socketio
from models import Conversation, ConversationMessage, SystemSettings
from mock_data import generate_mock_conversation, get_language_stats, get_system_metrics
from datetime import datetime, timedelta
import json

@app.route('/')
def dashboard():
    """Main dashboard view"""
    # Get recent conversations
    conversations = Conversation.query.order_by(Conversation.created_at.desc()).limit(20).all()
    
    # Get system metrics
    metrics = get_system_metrics()
    
    return render_template('dashboard.html', 
                         conversations=conversations, 
                         metrics=metrics)

@app.route('/conversation/<int:conversation_id>')
def conversation_detail(conversation_id):
    """Detailed view of a specific conversation"""
    conversation = Conversation.query.get_or_404(conversation_id)
    messages = ConversationMessage.query.filter_by(conversation_id=conversation_id)\
                                      .order_by(ConversationMessage.timestamp).all()
    
    return render_template('conversation.html', 
                         conversation=conversation, 
                         messages=messages)

@app.route('/admin')
def admin_panel():
    """Administrative panel"""
    settings = SystemSettings.query.all()
    language_stats = get_language_stats()
    
    return render_template('admin.html', 
                         settings=settings, 
                         language_stats=language_stats)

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
    
    # Emit real-time update
    socketio.emit('conversation_flagged', {
        'conversation_id': conversation_id,
        'status': 'flagged'
    })
    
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
    message.translated_text = response_text  # In real app, this would be translated
    message.confidence_score = 0.95
    message.message_type = 'text'
    
    # Update conversation
    conversation.agent_response = response_text
    conversation.status = 'responded'
    conversation.updated_at = datetime.utcnow()
    
    db.session.add(message)
    db.session.commit()
    
    # Emit real-time update
    socketio.emit('new_response', {
        'conversation_id': conversation_id,
        'message': {
            'id': message.id,
            'sender': message.sender,
            'text': message.original_text,
            'timestamp': message.timestamp.isoformat()
        }
    })
    
    return jsonify({'success': True})

@app.route('/generate_mock_data')
def generate_mock_data_route():
    """Generate mock conversation data for demonstration"""
    conversation = generate_mock_conversation()
    db.session.add(conversation)
    db.session.commit()
    
    # Emit real-time update
    socketio.emit('new_conversation', {
        'id': conversation.id,
        'caller_id': conversation.caller_id,
        'source_language': conversation.source_language,
        'status': conversation.status,
        'priority': conversation.priority
    })
    
    return redirect(url_for('dashboard'))

@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    print('Client connected')
    emit('status', {'msg': 'Connected to CivicComm Dashboard'})

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    print('Client disconnected')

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
