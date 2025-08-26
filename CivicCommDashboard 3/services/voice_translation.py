"""
Voice Translation Service for real-time voice-to-voice translation
Uses OpenAI Whisper for speech-to-text and TTS for text-to-speech
"""

import os
import openai
import tempfile
import requests
from io import BytesIO
from datetime import datetime
from flask import current_app

from models import VoiceSegment, db


class VoiceTranslationService:
    """Service for voice-to-voice translation using OpenAI"""
    
    def __init__(self):
        self.client = openai.OpenAI(api_key=os.environ.get('OPENAI_API_KEY'))
        self.supported_languages = {
            'en': 'English',
            'hi': 'Hindi', 
            'bn': 'Bengali',
            'ta': 'Tamil',
            'te': 'Telugu',
            'mr': 'Marathi',
            'gu': 'Gujarati',
            'pa': 'Punjabi',
            'kn': 'Kannada',
            'ml': 'Malayalam',
            'or': 'Odia',
            'as': 'Assamese'
        }
    
    def transcribe_audio(self, audio_data, language='auto'):
        """Convert speech to text using OpenAI Whisper"""
        try:
            # Create temporary file for audio data
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                temp_file.write(audio_data)
                temp_file.flush()
                
                # Transcribe using OpenAI Whisper
                with open(temp_file.name, 'rb') as audio_file:
                    transcript = self.client.audio.transcriptions.create(
                        model="whisper-1",
                        file=audio_file,
                        language=language if language != 'auto' else None,
                        response_format="verbose_json"
                    )
                
                # Clean up temporary file
                os.unlink(temp_file.name)
                
                return {
                    'success': True,
                    'text': transcript.text,
                    'language': transcript.language,
                    'confidence': getattr(transcript, 'confidence', 0.9),
                    'duration': getattr(transcript, 'duration', 0.0)
                }
                
        except Exception as e:
            current_app.logger.error(f"Speech-to-text failed: {str(e)}")
            return {
                'success': False,
                'error': f"Transcription failed: {str(e)}"
            }
    
    def translate_text(self, text, source_language, target_language, context=None):
        """Translate text using OpenAI GPT models"""
        try:
            # Create translation prompt with context
            system_prompt = f"""You are a professional translator specializing in government and healthcare communication. 
            Translate the following text from {self.supported_languages.get(source_language, source_language)} 
            to {self.supported_languages.get(target_language, target_language)}.
            
            Maintain:
            - Professional tone appropriate for government/healthcare settings
            - Cultural sensitivity and respect
            - Accuracy of medical/legal terminology
            - Natural flow in the target language
            
            Respond only with the translation, no explanations."""
            
            if context:
                system_prompt += f"\n\nContext: {context}"
            
            # Use GPT-4o for high-quality translation
            response = self.client.chat.completions.create(
                model="gpt-4o",  # newest OpenAI model released May 13, 2024
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": text}
                ],
                temperature=0.3,
                max_tokens=1000
            )
            
            translated_text = response.choices[0].message.content.strip()
            
            # Calculate confidence based on response quality
            confidence = min(0.95, len(translated_text) / max(len(text), 1) * 0.9)
            
            return {
                'success': True,
                'translated_text': translated_text,
                'confidence': confidence,
                'model_used': 'gpt-4o'
            }
            
        except Exception as e:
            current_app.logger.error(f"Translation failed: {str(e)}")
            return {
                'success': False,
                'error': f"Translation failed: {str(e)}"
            }
    
    def text_to_speech(self, text, language='en', voice='alloy'):
        """Convert text to speech using OpenAI TTS"""
        try:
            # Map languages to appropriate voices
            voice_mapping = {
                'en': 'alloy',    # Clear English voice
                'hi': 'nova',     # Good for Hindi
                'bn': 'shimmer',  # Good for Bengali
                'ta': 'echo',     # Good for Tamil
                'te': 'fable',    # Good for Telugu
                'mr': 'onyx',     # Good for Marathi
                'gu': 'alloy',    # Good for Gujarati
                'pa': 'nova',     # Good for Punjabi
                'kn': 'shimmer',  # Good for Kannada
                'ml': 'echo',     # Good for Malayalam
                'or': 'fable',    # Good for Odia
                'as': 'onyx'      # Good for Assamese
            }
            
            selected_voice = voice_mapping.get(language, 'alloy')
            
            # Generate speech using OpenAI TTS
            response = self.client.audio.speech.create(
                model="tts-1-hd",  # High quality TTS model
                voice=selected_voice,
                input=text,
                response_format="mp3"
            )
            
            return {
                'success': True,
                'audio_data': response.content,
                'format': 'mp3',
                'voice_used': selected_voice
            }
            
        except Exception as e:
            current_app.logger.error(f"Text-to-speech failed: {str(e)}")
            return {
                'success': False,
                'error': f"TTS failed: {str(e)}"
            }
    
    def process_voice_segment(self, call_id, audio_data, speaker, source_language, target_language):
        """Process complete voice segment: STT -> Translation -> TTS"""
        try:
            # Step 1: Speech to Text
            stt_result = self.transcribe_audio(audio_data, source_language)
            if not stt_result['success']:
                return stt_result
            
            original_text = stt_result['text']
            detected_language = stt_result.get('language', source_language)
            
            # Step 2: Translation
            translation_result = self.translate_text(
                original_text, 
                detected_language, 
                target_language
            )
            if not translation_result['success']:
                return translation_result
            
            translated_text = translation_result['translated_text']
            
            # Step 3: Text to Speech
            tts_result = self.text_to_speech(translated_text, target_language)
            if not tts_result['success']:
                return tts_result
            
            # Step 4: Save to database
            voice_segment = VoiceSegment(
                call_id=call_id,
                speaker=speaker,
                original_text=original_text,
                translated_text=translated_text,
                source_language=detected_language,
                target_language=target_language,
                confidence_score=min(stt_result.get('confidence', 0.9), 
                                   translation_result.get('confidence', 0.9)),
                processing_status='completed',
                duration=stt_result.get('duration', 0.0)
            )
            
            db.session.add(voice_segment)
            db.session.commit()
            
            return {
                'success': True,
                'segment_id': voice_segment.id,
                'original_text': original_text,
                'translated_text': translated_text,
                'translated_audio': tts_result['audio_data'],
                'confidence': voice_segment.confidence_score,
                'processing_time': datetime.utcnow()
            }
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Voice segment processing failed: {str(e)}")
            return {
                'success': False,
                'error': f"Voice processing failed: {str(e)}"
            }
    
    def get_language_name(self, language_code):
        """Get full language name from code"""
        return self.supported_languages.get(language_code, language_code)
    
    def detect_language(self, text):
        """Detect language of given text using OpenAI"""
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system", 
                        "content": "Detect the language of the following text. Respond only with the ISO 639-1 language code (e.g., 'en', 'hi', 'bn', 'ta')."
                    },
                    {"role": "user", "content": text}
                ],
                temperature=0.1,
                max_tokens=10
            )
            
            detected_language = response.choices[0].message.content.strip().lower()
            
            if detected_language in self.supported_languages:
                return {
                    'success': True,
                    'language': detected_language,
                    'confidence': 0.9
                }
            else:
                return {
                    'success': False,
                    'error': 'Language not supported'
                }
                
        except Exception as e:
            current_app.logger.error(f"Language detection failed: {str(e)}")
            return {
                'success': False,
                'error': f"Language detection failed: {str(e)}"
            }