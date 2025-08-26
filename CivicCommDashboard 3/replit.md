# CivicComm Dashboard

## Overview

CivicComm Dashboard is a real-time voice translation web application designed for government officials to communicate with citizens across language barriers. The system provides live translation capabilities, conversation management, and administrative tools to improve accessibility and transparency in government services. The application serves as a bridge between citizens speaking local languages and government officials, enabling seamless two-way communication through automated voice-to-text translation and response capabilities.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
- **Technology Stack**: HTML5, Bootstrap 5, JavaScript (ES6+), Socket.IO client
- **Design Pattern**: Traditional server-rendered templates with progressive enhancement
- **Real-time Updates**: WebSocket-based live updates for conversation status and new messages
- **Responsive Design**: Mobile-first Bootstrap grid system for cross-device compatibility
- **Theme Support**: Light/dark mode toggle with localStorage persistence

### Backend Architecture
- **Framework**: Flask (Python) with modular route organization
- **Real-time Communication**: Flask-SocketIO for WebSocket support
- **Database ORM**: SQLAlchemy with declarative base model pattern
- **Session Management**: Flask sessions with configurable secret keys
- **Proxy Support**: Werkzeug ProxyFix middleware for deployment behind reverse proxies

### Data Storage Solutions
- **Primary Database**: SQLite for development with PostgreSQL readiness
- **Connection Pooling**: SQLAlchemy engine with pool recycling and pre-ping health checks
- **Schema Design**: Three core models:
  - `Conversation`: Main conversation tracking with metadata
  - `ConversationMessage`: Individual message history within conversations
  - `SystemSettings`: Application configuration storage

### Authentication and Authorization
- **Current State**: Basic admin interface without authentication (development phase)
- **Session Security**: Environment-based secret key configuration
- **Future Considerations**: Role-based access control for government officials

### Translation and Communication Features
- **Mock Data System**: Simulated multi-language conversation data for development
- **Language Support**: Hindi, Bengali, Tamil with English translation capabilities
- **Message Flow**: Bidirectional translation between citizen native languages and official languages
- **Confidence Scoring**: Translation quality metrics for reliability assessment
- **Sentiment Analysis**: Emotional tone detection for priority assessment

### Administrative Features
- **Dashboard Analytics**: Real-time metrics for active conversations, completion rates, and response times
- **Conversation Management**: Status tracking (active, completed, flagged) with priority levels
- **Export Capabilities**: Conversation transcript downloads for record-keeping
- **System Monitoring**: Health checks for translation services and database connectivity

## External Dependencies

### Core Framework Dependencies
- **Flask**: Web application framework
- **Flask-SQLAlchemy**: Database ORM integration
- **Flask-SocketIO**: Real-time WebSocket communication
- **Werkzeug**: WSGI utilities and proxy handling

### Frontend Dependencies
- **Bootstrap 5**: CSS framework for responsive design
- **Font Awesome 6**: Icon library for UI elements
- **Google Fonts (Inter)**: Typography enhancement
- **Socket.IO Client**: WebSocket client library

### Development and Deployment
- **SQLite**: Default development database
- **Environment Variables**: Database URL and session secret configuration
- **CORS Support**: Configured for cross-origin WebSocket connections

### Future Integration Points
- **Translation APIs**: Google Translate, Azure Translator, or custom LLM backends
- **Speech Recognition Services**: Web Speech API or cloud-based STT services
- **Voice Synthesis**: Text-to-speech services for audio responses
- **Authentication Providers**: Government SSO or OAuth integration
- **Analytics Services**: Conversation analytics and reporting tools