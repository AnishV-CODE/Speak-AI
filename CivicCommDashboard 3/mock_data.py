from models import Conversation, ConversationMessage
from datetime import datetime, timedelta
import random

# Language pairs and sample phrases for demonstration
LANGUAGE_PAIRS = {
    'hindi': {
        'code': 'hi',
        'name': 'Hindi',
        'sample_phrases': [
            "मुझे सरकारी योजना के बारे में जानकारी चाहिए",
            "मेरे दस्तावेज़ में समस्या है",
            "कृषि सब्सिडी के लिए आवेदन कैसे करें"
        ]
    },
    'bengali': {
        'code': 'bn',
        'name': 'Bengali',
        'sample_phrases': [
            "আমার রেশন কার্ডের সমস্যা আছে",
            "স্বাস্থ্য বীমা সম্পর্কে জানতে চাই",
            "পেনশন আবেদনের স্থিতি জানতে চাই"
        ]
    },
    'tamil': {
        'code': 'ta',
        'name': 'Tamil',
        'sample_phrases': [
            "என் வேலை அட்டையில் பிரச்சினை உள்ளது",
            "கல்வி உதவித்தொகை பற்றி தெரிந்து கொள்ள வேண்டும்",
            "சொத்து பதிவு செய்வது எப்படி"
        ]
    }
}

ENGLISH_TRANSLATIONS = {
    "मुझे सरकारी योजना के बारे में जानकारी चाहिए": "I need information about government schemes",
    "मेरे दस्तावेज़ में समस्या है": "There is a problem with my documents",
    "कृषि सब्सिडी के लिए आवेदन कैसे करें": "How to apply for agricultural subsidy",
    "আমার রেশন কার্ডের সমস্যা আছে": "I have a problem with my ration card",
    "স্বাস্থ্য বীমা সম্পর্কে জানতে চাই": "I want to know about health insurance",
    "পেনশন আবেদনের স্থিতি জানতে চাই": "I want to know the status of pension application",
    "என் வேலை அட்டையில் பிரச்சினை உள்ளது": "There is a problem with my job card",
    "கல்வி உதவித்தொகை பற்றி தெரிந்து கொள்ள வேண்டும்": "I need to know about educational scholarship",
    "சொத்து பதிவு செய்வது எப்படி": "How to register property"
}

CALLER_LOCATIONS = [
    "New Delhi, Delhi",
    "Mumbai, Maharashtra",
    "Kolkata, West Bengal",
    "Chennai, Tamil Nadu",
    "Bangalore, Karnataka",
    "Hyderabad, Telangana",
    "Pune, Maharashtra",
    "Ahmedabad, Gujarat",
    "Jaipur, Rajasthan",
    "Lucknow, Uttar Pradesh"
]

PRIORITIES = ['low', 'normal', 'high', 'urgent']
SENTIMENTS = ['positive', 'neutral', 'negative']
STATUSES = ['active', 'responded', 'completed', 'flagged']

def generate_mock_conversation():
    """Generate a mock conversation with realistic data structure"""
    source_lang = random.choice(list(LANGUAGE_PAIRS.keys()))
    lang_data = LANGUAGE_PAIRS[source_lang]
    
    original_text = random.choice(lang_data['sample_phrases'])
    translated_text = ENGLISH_TRANSLATIONS.get(original_text, "Translation not available")
    
    conversation = Conversation()
    conversation.caller_id = f"CALL_{random.randint(1000, 9999)}"
    conversation.caller_location = random.choice(CALLER_LOCATIONS)
    conversation.source_language = lang_data['name']
    conversation.target_language = 'English'
    conversation.original_text = original_text
    conversation.translated_text = translated_text
    conversation.confidence_score = round(random.uniform(0.75, 0.98), 2)
    conversation.status = random.choice(STATUSES)
    conversation.priority = random.choice(PRIORITIES)
    conversation.sentiment = random.choice(SENTIMENTS)
    conversation.created_at = datetime.utcnow() - timedelta(minutes=random.randint(0, 120))
    conversation.duration = random.randint(60, 600)
    
    return conversation

def get_language_stats():
    """Get statistics about language usage"""
    return {
        'total_languages': len(LANGUAGE_PAIRS),
        'most_used': 'Hindi',
        'language_distribution': {
            'Hindi': 35,
            'Bengali': 25,
            'Tamil': 20,
            'English': 15,
            'Others': 5
        }
    }

def get_system_metrics():
    """Get system performance metrics"""
    return {
        'active_conversations': random.randint(15, 45),
        'completed_today': random.randint(150, 300),
        'avg_response_time': f"{random.randint(30, 90)} seconds",
        'translation_accuracy': f"{random.randint(92, 98)}%",
        'languages_supported': len(LANGUAGE_PAIRS),
        'uptime': "99.8%"
    }
