"""
AI Communication Service for enhanced government-citizen interactions
Provides intelligent suggestions, sentiment analysis, and context-aware responses
"""

import os
import openai
from datetime import datetime
from flask import current_app

from models import AISuggestion, VoiceSegment, Call, db


class AICommunicationService:
    """Service for AI-powered communication assistance"""
    
    def __init__(self):
        self.client = openai.OpenAI(api_key=os.environ.get('OPENAI_API_KEY'))
        self.model = "gpt-4o"  # newest OpenAI model released May 13, 2024
        
    def analyze_sentiment(self, text, language='en'):
        """Analyze sentiment of user message"""
        try:
            system_prompt = f"""You are an expert in sentiment analysis for government and healthcare communications.
            Analyze the sentiment of the following text and provide:
            1. Overall sentiment (positive, neutral, negative, urgent)
            2. Emotional indicators (frustrated, worried, satisfied, angry, confused)
            3. Priority level (low, normal, high, urgent)
            4. Confidence score (0.0 to 1.0)
            
            Respond in JSON format:
            {{
                "sentiment": "positive/neutral/negative/urgent",
                "emotions": ["emotion1", "emotion2"],
                "priority": "low/normal/high/urgent",
                "confidence": 0.0-1.0,
                "reasoning": "brief explanation"
            }}"""
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": text}
                ],
                response_format={"type": "json_object"},
                temperature=0.3
            )
            
            import json
            result = json.loads(response.choices[0].message.content)
            
            return {
                'success': True,
                'sentiment': result.get('sentiment', 'neutral'),
                'emotions': result.get('emotions', []),
                'priority': result.get('priority', 'normal'),
                'confidence': result.get('confidence', 0.8),
                'reasoning': result.get('reasoning', '')
            }
            
        except Exception as e:
            current_app.logger.error(f"Sentiment analysis failed: {str(e)}")
            return {
                'success': False,
                'error': f"Sentiment analysis failed: {str(e)}"
            }
    
    def generate_response_suggestions(self, context, user_role, citizen_message, conversation_history=None):
        """Generate intelligent response suggestions for government officials"""
        try:
            # Build context-aware prompt
            role_context = {
                'doctor': "You are assisting a medical professional in communicating with patients.",
                'government_official': "You are assisting a government official in helping citizens with public services.",
                'hospital_admin': "You are assisting a hospital administrator in managing patient inquiries."
            }
            
            system_prompt = f"""{role_context.get(user_role, 'You are assisting in professional communication.')}
            
            Based on the citizen's message and conversation context, provide 3 helpful response suggestions:
            1. Professional and empathetic response
            2. Information-seeking clarification
            3. Action-oriented next steps
            
            Guidelines:
            - Use professional, respectful tone
            - Show empathy and understanding
            - Provide clear, actionable information
            - Maintain cultural sensitivity
            - Follow government/healthcare communication standards
            
            Citizen's message: "{citizen_message}"
            Context: {context}
            
            Respond in JSON format:
            {{
                "suggestions": [
                    {{
                        "type": "empathetic_response",
                        "text": "response text",
                        "confidence": 0.0-1.0
                    }},
                    {{
                        "type": "clarification",
                        "text": "response text", 
                        "confidence": 0.0-1.0
                    }},
                    {{
                        "type": "action_oriented",
                        "text": "response text",
                        "confidence": 0.0-1.0
                    }}
                ]
            }}"""
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Generate response suggestions for: {citizen_message}"}
                ],
                response_format={"type": "json_object"},
                temperature=0.7
            )
            
            import json
            result = json.loads(response.choices[0].message.content)
            
            return {
                'success': True,
                'suggestions': result.get('suggestions', [])
            }
            
        except Exception as e:
            current_app.logger.error(f"Response suggestion generation failed: {str(e)}")
            return {
                'success': False,
                'error': f"Response suggestion failed: {str(e)}"
            }
    
    def detect_escalation_needed(self, conversation_text, sentiment_data):
        """Detect if conversation needs escalation to supervisor"""
        try:
            system_prompt = """Analyze this government/healthcare conversation to determine if escalation is needed.
            
            Escalation indicators:
            - High urgency medical situations
            - Legal/policy issues beyond front-line scope
            - Repeated unresolved complaints
            - Safety concerns
            - Regulatory compliance issues
            - Aggressive or threatening language
            
            Respond in JSON format:
            {
                "escalate": true/false,
                "reasons": ["reason1", "reason2"],
                "urgency": "low/medium/high/critical",
                "suggested_department": "department name",
                "confidence": 0.0-1.0
            }"""
            
            analysis_text = f"""
            Conversation: {conversation_text}
            Sentiment: {sentiment_data.get('sentiment', 'neutral')}
            Emotions: {sentiment_data.get('emotions', [])}
            Priority: {sentiment_data.get('priority', 'normal')}
            """
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": analysis_text}
                ],
                response_format={"type": "json_object"},
                temperature=0.3
            )
            
            import json
            result = json.loads(response.choices[0].message.content)
            
            return {
                'success': True,
                'escalate': result.get('escalate', False),
                'reasons': result.get('reasons', []),
                'urgency': result.get('urgency', 'low'),
                'suggested_department': result.get('suggested_department', ''),
                'confidence': result.get('confidence', 0.8)
            }
            
        except Exception as e:
            current_app.logger.error(f"Escalation detection failed: {str(e)}")
            return {
                'success': False,
                'error': f"Escalation detection failed: {str(e)}"
            }
    
    def generate_summary(self, call_id):
        """Generate conversation summary for call records"""
        try:
            # Get all voice segments for the call
            voice_segments = VoiceSegment.query.filter_by(call_id=call_id).order_by(VoiceSegment.timestamp).all()
            
            if not voice_segments:
                return {'success': False, 'error': 'No conversation data found'}
            
            # Build conversation transcript
            transcript = []
            for segment in voice_segments:
                transcript.append(f"{segment.speaker}: {segment.original_text}")
                if segment.translated_text != segment.original_text:
                    transcript.append(f"  Translation: {segment.translated_text}")
            
            conversation_text = "\n".join(transcript)
            
            system_prompt = """Create a professional summary of this government/healthcare conversation.
            
            Include:
            1. Main topics discussed
            2. Citizen's primary concerns/requests
            3. Information provided by official
            4. Actions taken or promised
            5. Follow-up requirements
            6. Overall outcome
            
            Format as professional case notes suitable for government records."""
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Summarize this conversation:\n\n{conversation_text}"}
                ],
                temperature=0.3,
                max_tokens=500
            )
            
            summary = response.choices[0].message.content.strip()
            
            return {
                'success': True,
                'summary': summary,
                'transcript': conversation_text,
                'segment_count': len(voice_segments)
            }
            
        except Exception as e:
            current_app.logger.error(f"Summary generation failed: {str(e)}")
            return {
                'success': False,
                'error': f"Summary generation failed: {str(e)}"
            }
    
    def analyze_call_quality(self, call_id):
        """Analyze call quality and translation effectiveness"""
        try:
            call = Call.query.get(call_id)
            if not call:
                return {'success': False, 'error': 'Call not found'}
            
            voice_segments = VoiceSegment.query.filter_by(call_id=call_id).all()
            
            if not voice_segments:
                return {'success': False, 'error': 'No voice data available'}
            
            # Calculate quality metrics
            total_segments = len(voice_segments)
            total_confidence = sum(segment.confidence_score for segment in voice_segments)
            avg_confidence = total_confidence / total_segments if total_segments > 0 else 0
            
            # Count processing issues
            failed_segments = len([s for s in voice_segments if s.processing_status == 'failed'])
            success_rate = (total_segments - failed_segments) / total_segments * 100 if total_segments > 0 else 0
            
            # Language distribution
            languages_used = set(segment.source_language for segment in voice_segments)
            
            # Duration analysis
            total_duration = sum(segment.duration for segment in voice_segments)
            
            quality_report = {
                'call_id': call_id,
                'duration_minutes': call.duration / 60 if call.duration else 0,
                'translation_quality': {
                    'average_confidence': round(avg_confidence, 2),
                    'success_rate': round(success_rate, 1),
                    'total_segments': total_segments,
                    'failed_segments': failed_segments
                },
                'language_analysis': {
                    'languages_detected': list(languages_used),
                    'primary_caller_language': call.caller_language,
                    'primary_receiver_language': call.receiver_language
                },
                'performance_metrics': {
                    'total_audio_duration': round(total_duration, 1),
                    'processing_efficiency': 'Good' if success_rate > 90 else 'Needs Improvement'
                }
            }
            
            return {
                'success': True,
                'quality_report': quality_report
            }
            
        except Exception as e:
            current_app.logger.error(f"Call quality analysis failed: {str(e)}")
            return {
                'success': False,
                'error': f"Call quality analysis failed: {str(e)}"
            }
    
    def save_ai_suggestion(self, call_id, suggestion_type, suggestion_text, confidence, language='en'):
        """Save AI suggestion to database"""
        try:
            suggestion = AISuggestion(
                call_id=call_id,
                context="Live conversation assistance",
                suggestion_type=suggestion_type,
                suggestion_text=suggestion_text,
                confidence_score=confidence,
                language=language
            )
            
            db.session.add(suggestion)
            db.session.commit()
            
            return {
                'success': True,
                'suggestion_id': suggestion.id
            }
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"AI suggestion save failed: {str(e)}")
            return {
                'success': False,
                'error': f"Failed to save suggestion: {str(e)}"
            }