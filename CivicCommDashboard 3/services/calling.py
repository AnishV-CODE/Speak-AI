"""
Voice Calling Service using Twilio for CivicComm Dashboard
Handles voice calls with real-time translation between government officials and citizens
"""

import os
import logging
from datetime import datetime
from twilio.rest import Client
from twilio.twiml import VoiceResponse
from flask import current_app, request, url_for

from models import Call, User, db
from services.voice_translation import VoiceTranslationService


class CallingService:
    """Service for managing voice calls with translation capabilities"""
    
    def __init__(self):
        self.client = Client(
            os.environ.get('TWILIO_ACCOUNT_SID'),
            os.environ.get('TWILIO_AUTH_TOKEN')
        )
        self.twilio_number = os.environ.get('TWILIO_PHONE_NUMBER')
        self.translation_service = VoiceTranslationService()
        
    def initiate_call(self, caller_id, receiver_phone, caller_language='en', receiver_language='hi'):
        """Initiate a new call with translation support"""
        try:
            # Create call record
            call = Call(
                caller_id=caller_id,
                receiver_phone=receiver_phone,
                caller_language=caller_language,
                receiver_language=receiver_language,
                status='initiated'
            )
            db.session.add(call)
            db.session.commit()
            
            # Create TwiML for the call
            callback_url = url_for('call_webhook', call_id=call.id, _external=True)
            status_callback = url_for('call_status_webhook', call_id=call.id, _external=True)
            
            # Initiate Twilio call
            twilio_call = self.client.calls.create(
                to=receiver_phone,
                from_=self.twilio_number,
                url=callback_url,
                status_callback=status_callback,
                status_callback_event=['initiated', 'ringing', 'answered', 'completed'],
                record=True,
                machine_detection='Enable'
            )
            
            # Update call with Twilio SID
            call.call_sid = twilio_call.sid
            call.status = 'ringing'
            db.session.commit()
            
            return {
                'success': True,
                'call_id': call.id,
                'call_sid': twilio_call.sid,
                'status': 'initiated'
            }
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Call initiation failed: {str(e)}")
            return {
                'success': False,
                'error': f"Failed to initiate call: {str(e)}"
            }
    
    def create_conference_call(self, call_id, enable_translation=True):
        """Create a conference call for translation support"""
        try:
            call = Call.query.get(call_id)
            if not call:
                return {'success': False, 'error': 'Call not found'}
            
            # Create conference
            conference = self.client.conferences.create(
                friendly_name=f"CivicComm-{call_id}",
                record=True,
                status_callback=url_for('conference_webhook', call_id=call_id, _external=True)
            )
            
            call.conference_sid = conference.sid
            db.session.commit()
            
            return {
                'success': True,
                'conference_sid': conference.sid,
                'conference_name': conference.friendly_name
            }
            
        except Exception as e:
            current_app.logger.error(f"Conference creation failed: {str(e)}")
            return {
                'success': False,
                'error': f"Failed to create conference: {str(e)}"
            }
    
    def generate_call_twiml(self, call_id, participant_type='caller'):
        """Generate TwiML for call handling with translation"""
        try:
            call = Call.query.get(call_id)
            if not call:
                response = VoiceResponse()
                response.say("Call not found. Please try again.")
                response.hangup()
                return str(response)
            
            response = VoiceResponse()
            
            if participant_type == 'caller':
                # Greeting for caller (government official)
                if call.caller_language == 'hi':
                    greeting = "नमस्ते, आपका कॉल कनेक्ट हो रहा है। कृपया प्रतीक्षा करें।"
                elif call.caller_language == 'bn':
                    greeting = "নমস্কার, আপনার কল সংযোগ হচ্ছে। অনুগ্রহ করে অপেক্ষা করুন।"
                elif call.caller_language == 'ta':
                    greeting = "வணக்கம், உங்கள் அழைப்பு இணைக்கப்படுகிறது. தயவுசெய்து காத்திருங்கள்।"
                else:
                    greeting = "Hello, your call is being connected. Please wait."
                
                response.say(greeting, language=call.caller_language)
                
            else:
                # Greeting for receiver (citizen)
                if call.receiver_language == 'hi':
                    greeting = "नमस्ते, यह सरकारी हेल्पलाइन से कॉल है। आपकी बात का अनुवाद किया जाएगा।"
                elif call.receiver_language == 'bn':
                    greeting = "নমস্কার, এটি সরকারি হেল্পলাইন থেকে কল। আপনার কথার অনুবাদ করা হবে।"
                elif call.receiver_language == 'ta':
                    greeting = "வணக்கம், இது அரசு உதவி எண்ணிலிருந்து வரும் அழைப்பு। உங்கள் பேச்சு மொழிபெயர்க்கப்படும்।"
                else:
                    greeting = "Hello, this is a call from government helpline. Your speech will be translated."
                
                response.say(greeting, language=call.receiver_language)
            
            # Join conference for real-time translation
            if call.conference_sid:
                response.dial().conference(
                    call.conference_sid,
                    start_conference_on_enter=True,
                    end_conference_on_exit=True,
                    record="record-from-start"
                )
            else:
                # Create new conference if not exists
                conf_result = self.create_conference_call(call_id)
                if conf_result['success']:
                    response.dial().conference(
                        conf_result['conference_sid'],
                        start_conference_on_enter=True,
                        end_conference_on_exit=True,
                        record="record-from-start"
                    )
                else:
                    response.say("Technical difficulties. Please try again later.")
                    response.hangup()
            
            return str(response)
            
        except Exception as e:
            current_app.logger.error(f"TwiML generation failed: {str(e)}")
            response = VoiceResponse()
            response.say("Technical error occurred. Please try again.")
            response.hangup()
            return str(response)
    
    def handle_call_status_update(self, call_id, status, duration=None):
        """Handle call status updates from Twilio"""
        try:
            call = Call.query.get(call_id)
            if not call:
                return {'success': False, 'error': 'Call not found'}
            
            call.status = status
            
            if status == 'in-progress' and not call.started_at:
                call.started_at = datetime.utcnow()
            elif status == 'completed':
                call.ended_at = datetime.utcnow()
                if duration:
                    call.duration = int(duration)
                elif call.started_at:
                    call.duration = int((datetime.utcnow() - call.started_at).total_seconds())
            
            db.session.commit()
            
            return {
                'success': True,
                'call_id': call_id,
                'status': status
            }
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Call status update failed: {str(e)}")
            return {
                'success': False,
                'error': f"Status update failed: {str(e)}"
            }
    
    def end_call(self, call_id):
        """End an active call"""
        try:
            call = Call.query.get(call_id)
            if not call:
                return {'success': False, 'error': 'Call not found'}
            
            # End Twilio call if active
            if call.call_sid and call.status in ['ringing', 'in-progress']:
                try:
                    twilio_call = self.client.calls(call.call_sid).fetch()
                    if twilio_call.status in ['ringing', 'in-progress']:
                        self.client.calls(call.call_sid).update(status='completed')
                except Exception as e:
                    current_app.logger.error(f"Failed to end Twilio call: {str(e)}")
            
            # Update call status
            call.status = 'completed'
            call.ended_at = datetime.utcnow()
            if call.started_at:
                call.duration = int((call.ended_at - call.started_at).total_seconds())
            
            db.session.commit()
            
            return {
                'success': True,
                'call_id': call_id,
                'duration': call.duration
            }
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Call termination failed: {str(e)}")
            return {
                'success': False,
                'error': f"Failed to end call: {str(e)}"
            }
    
    def get_call_history(self, user_id, limit=50):
        """Get call history for a user"""
        try:
            calls = Call.query.filter_by(caller_id=user_id).order_by(Call.created_at.desc()).limit(limit).all()
            
            call_history = []
            for call in calls:
                call_data = call.to_dict()
                call_data['receiver_name'] = 'External Number'  # Could be enhanced with contact lookup
                call_history.append(call_data)
            
            return {
                'success': True,
                'calls': call_history,
                'total': len(call_history)
            }
            
        except Exception as e:
            current_app.logger.error(f"Call history retrieval failed: {str(e)}")
            return {
                'success': False,
                'error': f"Failed to retrieve call history: {str(e)}"
            }
    
    def get_active_calls(self):
        """Get all currently active calls"""
        try:
            active_calls = Call.query.filter(
                Call.status.in_(['initiated', 'ringing', 'in-progress'])
            ).all()
            
            calls_data = []
            for call in active_calls:
                call_data = call.to_dict()
                if call.caller:
                    call_data['caller_name'] = call.caller.get_full_name()
                    call_data['caller_role'] = call.caller.role
                calls_data.append(call_data)
            
            return {
                'success': True,
                'active_calls': calls_data,
                'count': len(calls_data)
            }
            
        except Exception as e:
            current_app.logger.error(f"Active calls retrieval failed: {str(e)}")
            return {
                'success': False,
                'error': f"Failed to retrieve active calls: {str(e)}"
            }