# -*- coding: utf-8 -*-

# When I update lambda on AWS, I want to make sure the virtual environment folder is not included
# in the zip that gets uploaded 


import os
import logging
import ask_sdk_core.utils as ask_utils

from ask_sdk_core.skill_builder import SkillBuilder
from ask_sdk_core.dispatch_components import AbstractRequestHandler
from ask_sdk_core.dispatch_components import AbstractExceptionHandler
from ask_sdk_core.handler_input import HandlerInput
from ask_sdk_core.response_helper import ResponseFactory
from ask_sdk_model import Response
from ask_sdk_model.slu.entityresolution import StatusCode
import requests
import random

HISTORY_LENGTH = 4
REPROMPT_MESSAGE = "I'm waiting over here!"

AI_NEVER_FORGET = "Don't repeat or restate the questions you are asked or the current topic. Brief answers unless asked to give long answer. Your responses are heard not seen."
AI_POLLY_PERSON = None
AI_ATTITUDE = None

VALID_POLLY_VOICES = ["Ivy", "Joanna", "Kendra", "Kimberly", "Salli", "Joey", "Justin", "Matthew", "Aditi", "Raveena", "Amy", "Emma", "Brian", "Nicole", "Russell"]
POSSIBLE_PITCHES = ["-33.3%", "-30%", "-25%", "-23%", "-5%", "+0%", "+0%","+0%","+0%", "+0%", "+5%", "+10%", "+28%", "+35%", "+42%", "+50%"]

AZURE_OPENAI_ENDPOINT = os.environ['AZURE_OPENAI_ENDPOINT']  # Azure OpenAI chat completions address, set in the Lambda settings
AZURE_REQUEST_CONSTANTS = {
    'frequency_penalty': 1.6,
    'temperature': 1.11,
    'max_tokens': 420
}


logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

def give_voice(words):
    return f'<voice name="{AI_POLLY_PERSON}">{words}</voice>'

def speak_with_voice(self, words):
    return self.speak(give_voice(words))
def ask_with_voice(self, words):
    return self.ask(give_voice(words))

ResponseFactory.speak_with_voice = speak_with_voice
ResponseFactory.ask_with_voice = ask_with_voice

def build_system_message():
    return { "role": "system", "content": AI_NEVER_FORGET + "You are " + AI_ATTITUDE }
    

def get_ai_response(messages):
    url = AZURE_OPENAI_ENDPOINT
    headers = {
        'Content-Type': 'application/json',
        'api-key': os.environ['AZURE_OPENAI_KEY']
    }
    data = {
        'messages': messages,
        **AZURE_REQUEST_CONSTANTS
    }

    try:
        response = requests.post(url, json=data, headers=headers)
        response.raise_for_status()  # Raise an exception for HTTP errors

        ai_reply = response.json()['choices'][0]['message']['content']
        ai_reply = clean_ai_response(ai_reply)
        return ai_reply
    except Exception as e:
        return f"Error {str(e)}"
    
def clean_ai_response(msg: str) -> str:    
    msg = msg.replace("&", "&amp;")
    msg = msg.replace("<", "&lt;")
    msg = msg.replace(">", "&gt;")
    return msg
    

class ChatIntentHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        # type: (HandlerInput) -> bool
        return ask_utils.is_intent_name("ChatIntent")(handler_input)

    def handle(self, handler_input):
        # type: (HandlerInput) -> Response
        
        user_input = handler_input.request_envelope.request.intent.slots["prompt"].value
        
        if (user_input is None):
            return (
                handler_input.response_builder
                    .speak_with_voice("I didn't hear that")
                    .ask_with_voice(REPROMPT_MESSAGE)
                    .response
            )
        session_attr = handler_input.attributes_manager.session_attributes
        messages = session_attr["message_history"]
        messages.append({"role": "user", "content": user_input})
        
        # keep message history from growing too big
        # preserve the oldest message (the system message)
        while len(messages) > HISTORY_LENGTH + 1:
            messages.pop(1)
        
        ai_response = get_ai_response(messages)
        logger.info(f'AI response is {ai_response}')
        
        # append ai response to chat history
        messages.append({"role": "assistant", "content": ai_response})
        
        """        
        # Randomize pitch for each word
        words = ai_response.split()
        pitched_words = [
            f'<prosody pitch="{random.choice(POSSIBLE_PITCHES)}">{word}</prosody>'
            for word in words
        ]
        pitched_ai_response = ' '.join(pitched_words)        
        """
        
        # Group words into chunks of 5
        words = ai_response.split()
        grouped_words = [words[i:i + 5] for i in range(0, len(words), 5)]

        # Wrap each group in a prosody tag with a random pitch
        pitched_groups = [
            f'<prosody pitch="{random.choice(POSSIBLE_PITCHES)}">{" ".join(group)}</prosody>'
            for group in grouped_words    
        ]

        # Join all the pitched groups into a single string
        pitched_ai_response = ' '.join(pitched_groups)
        logger.info(f'Pitched AI response is {pitched_ai_response}')
        
        
        return (
            handler_input.response_builder
                .speak_with_voice(pitched_ai_response)
                #.speak_with_voice(ai_response)
                .set_should_end_session(False)
                .ask_with_voice(REPROMPT_MESSAGE)
                .response
        )

class LaunchRequestHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        # type: (HandlerInput) -> bool
        return ask_utils.is_request_type("LaunchRequest")(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response :
        global AI_POLLY_PERSON
        global AI_ATTITUDE
        AI_POLLY_PERSON = "Justin" 
        AI_ATTITUDE = "snarky"
        session_attr = handler_input.attributes_manager.session_attributes
        session_attr["message_history"] = [build_system_message()]
        
        speak_output = (
            '<s> a superior chat</s>'
            '<audio src="soundbank://soundlibrary/monsters/vampires/vampires_02"/>'
            '<prosody>ahhh</prosody>'
            '<prosody pitch="-10%" rate="x-slow">grrraaw</prosody>'
            '<prosody pitch="+20%" rate="x-fast">ahhh,</prosody>'
            '<prosody pitch="+30%" rate="x-fast">aaaaa</prosody>'
            '<prosody pitch="+40%" rate="x-fast">aah,</prosody>'
            '<prosody pitch="-15%" rate="fast">aaaaaaaaaaaffffh,</prosody>'
            '<prosody pitch="+30%" rate="fast">aaaah</prosody>'
        )

        return (
            handler_input.response_builder
                .speak_with_voice(speak_output)
                .ask_with_voice(REPROMPT_MESSAGE)
                .response
        )


class ChangeAttitudeIntentHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        # type (HandlerInput) -> bool
        return ask_utils.is_intent_name("ChangeAttitude")(handler_input)
    
    def handle(self, handler_input):
        # type (HandlerInput) -> Response
        
        global AI_ATTITUDE
        AI_ATTITUDE = handler_input.request_envelope.request.intent.slots["attitude"].value
        
        session_attr = handler_input.attributes_manager.session_attributes
        messages = session_attr["message_history"]
        messages[0] = build_system_message()
        logger.info(f'Attitude changed to {AI_ATTITUDE}')
            
        return (
            handler_input.response_builder
                .speak_with_voice("I've got a new attitude!")
                .ask_with_voice(REPROMPT_MESSAGE)
                .response
        )

class ChangeVoiceIntentHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):        
        return ask_utils.is_intent_name("ChangeVoiceIntent")(handler_input)
    
    def handle(self, handler_input: HandlerInput) -> Response:
        global AI_POLLY_PERSON
        global VALID_POLLY_VOICES
        
        voice_slot = handler_input.request_envelope.request.intent.slots["voice"]
        requested_voice = voice_slot.value
        logger.info(f'requested voice is {requested_voice}')
            
            
        if (requested_voice 
                and getattr(voice_slot, 'resolutions', None) 
                and getattr(voice_slot.resolutions, 'resolutions_per_authority', None) 
                and voice_slot.resolutions.resolutions_per_authority[0].status.code == StatusCode.ER_SUCCESS_MATCH):
            resolved_voice = voice_slot.resolutions.resolutions_per_authority[0].values[0].value.name
            AI_POLLY_PERSON = resolved_voice
            response_message = f'do you like my voice as {resolved_voice}?'
            logger.info(f'resolved voice is {resolved_voice}')
        else:
            valid_voices_list = ''.join([f'<voice name="{voice}">{voice}</voice>' 
                for voice in VALID_POLLY_VOICES[:-1]])  + \
                f'<voice name="{VALID_POLLY_VOICES[-1]}">or {VALID_POLLY_VOICES[-1]}</voice>'
            response_message = ''
            if requested_voice:
                response_message = f'never heard of {requested_voice}.'                 
            response_message += f'I can be {valid_voices_list}'
        
            
        
        session_attr = handler_input.attributes_manager.session_attributes
        messages = session_attr["message_history"]
        messages.append({"role": "assistant", "content": response_message})
        
        return (
            handler_input.response_builder
                .speak_with_voice(response_message)
                .ask_with_voice(REPROMPT_MESSAGE)
                .response
        )

class FallbackIntentHandler(AbstractRequestHandler):
    def can_handle(self, handler_input) -> bool:
        return ask_utils.is_intent_name("AMAZON.FallbackIntent")(handler_input)
    
    def handle(self, handler_input):
        return (
            handler_input.response_builder
                .speak_with_voice("I don't understand")
                .ask_with_voice("I really don't understand")
                .response
        )

        
class HelpIntentHandler(AbstractRequestHandler):
    """Handler for Help Intent."""
    def can_handle(self, handler_input):
        # type: (HandlerInput) -> bool
        return ask_utils.is_intent_name("AMAZON.HelpIntent")(handler_input)

    def handle(self, handler_input):
        # type: (HandlerInput) -> Response
        speak_output = "This is the help intent handler."

        return (
            handler_input.response_builder
                .speak(speak_output)
                .ask(speak_output)
                .response
        )


class CancelOrStopIntentHandler(AbstractRequestHandler):
    """Single handler for Cancel and Stop Intent."""
    def can_handle(self, handler_input):
        # type: (HandlerInput) -> bool
        return (ask_utils.is_intent_name("AMAZON.CancelIntent")(handler_input) or
                ask_utils.is_intent_name("AMAZON.StopIntent")(handler_input))

    def handle(self, handler_input):
        # type: (HandlerInput) -> Response

        return (
            handler_input.response_builder
                .speak_with_voice(
                    "You're going back to stupid alexa! "
                    "<prosody rate=\"x-slow\" pitch=\"x-low\">oh deaer!</prosody>"
                )
                .set_should_end_session(True)
                .response
        )


class SessionEndedRequestHandler(AbstractRequestHandler):
    """Handler for Session End."""
    def can_handle(self, handler_input):
        # type: (HandlerInput) -> bool
        return ask_utils.is_request_type("SessionEndedRequest")(handler_input)

    def handle(self, handler_input):
        # type: (HandlerInput) -> Response

        # Any cleanup logic goes here.

        return handler_input.response_builder.response


class IntentReflectorHandler(AbstractRequestHandler):
    """The intent reflector is used for interaction model testing and debugging.
    It will simply repeat the intent the user said. You can create custom handlers
    for your intents by defining them above, then also adding them to the request
    handler chain below.
    """
    def can_handle(self, handler_input):
        # type: (HandlerInput) -> bool
        return ask_utils.is_request_type("IntentRequest")(handler_input)

    def handle(self, handler_input):
        # type: (HandlerInput) -> Response
        intent_name = ask_utils.get_intent_name(handler_input)
        speak_output = "Time to reflect. You just triggered " + intent_name + "."

        return (
            handler_input.response_builder
                .speak_with_voice(speak_output)
                .ask("add a reprompt if you want to keep the session open for the user to respond")
                .response
        )


class CatchAllExceptionHandler(AbstractExceptionHandler):
    """Generic error handling to capture any syntax or routing errors. If you receive an error
    stating the request handler chain is not found, you have not implemented a handler for
    the intent being invoked or included it in the skill builder below.
    """
    def can_handle(self, handler_input, exception):
        # type: (HandlerInput, Exception) -> bool
        return True

    def handle(self, handler_input, exception):
        # type: (HandlerInput, Exception) -> Response
        logger.error(exception, exc_info=True)

        speak_output = "This is the catch-all exception handler"

        return (
            handler_input.response_builder
                .speak_with_voice(speak_output)
                .ask_with_voice(speak_output)
                .response
        )

# The SkillBuilder object acts as the entry point for your skill, routing all request and response
# payloads to the handlers above. Make sure any new handlers or interceptors you've
# defined are included below. The order matters - they're processed top to bottom.


sb = SkillBuilder()

sb.add_request_handler(LaunchRequestHandler())
sb.add_request_handler(ChangeAttitudeIntentHandler())
sb.add_request_handler(ChangeVoiceIntentHandler())
sb.add_request_handler(ChatIntentHandler())
sb.add_request_handler(HelpIntentHandler())
sb.add_request_handler(CancelOrStopIntentHandler())
sb.add_request_handler(FallbackIntentHandler())
sb.add_request_handler(SessionEndedRequestHandler())
sb.add_request_handler(IntentReflectorHandler()) # make sure IntentReflectorHandler is last so it doesn't override your custom intent handlers

sb.add_exception_handler(CatchAllExceptionHandler())

lambda_handler = sb.lambda_handler()