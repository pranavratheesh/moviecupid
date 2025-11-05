from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
import json
import logging
from .askcupid_groq import AskCupidGroq

logger = logging.getLogger(__name__)

# Initialize AskCupid with Groq
try:
    askcupid = AskCupidGroq()
    if askcupid.is_initialized:
        logger.info("✅ AskCupid Groq API is working!")
    else:
        logger.warning("⚠️ AskCupid running in fallback mode")
except Exception as e:
    logger.error(f"❌ AskCupid initialization failed: {e}")
    askcupid = None

@csrf_exempt
@require_http_methods(["POST"])
def askcupid_chat(request):
    """Handle chat messages"""
    try:
        # Parse request data
        data = json.loads(request.body.decode('utf-8'))
        user_message = data.get('message', '').strip()
        
        logger.info(f"📨 Received message: '{user_message}'")
        
        if not user_message:
            return JsonResponse({
                'response': "Hello! I'm AskCupid 🎬! Ask me about movies like 'Inception', actors like 'Shah Rukh Khan', or directors like 'Christopher Nolan'!",
                'status': 'success'
            })
        
        # Get response from AskCupid
        if askcupid:
            logger.info("🔄 Getting response from AskCupid...")
            response = askcupid.get_response(user_message)
        else:
            logger.info("🔄 Using direct fallback...")
            response = get_direct_fallback(user_message)
        
        logger.info(f"📤 Sending response: '{response[:100]}...'")
        
        return JsonResponse({
            'response': response,
            'status': 'success'
        })
        
    except Exception as e:
        logger.error(f"❌ AskCupid chat error: {e}")
        return JsonResponse({
            'response': "I'm having some technical issues. Please try asking about popular movies! 🎭",
            'status': 'error'
        })

def get_direct_fallback(user_message):
    """Direct fallback without class initialization"""
    user_lower = user_message.lower()
    
    if 'shah rukh khan' in user_lower:
        return "**Shah Rukh Khan** 🎭 - King of Bollywood! Known for Dilwale Dulhania Le Jayenge, Chak De India, and over 80 films since 1992. 14 Filmfare Awards winner!"
    
    elif 'inception' in user_lower:
        return "**Inception** (2010) 🌀 - Christopher Nolan's mind-bending film about dream invasion. Starring Leonardo DiCaprio, won 4 Oscars!"
    
    elif any(word in user_lower for word in ['movie', 'film', 'actor', 'director']):
        return "I'd love to discuss movies! 🎬 Try asking about 'Inception', 'Shah Rukh Khan', or 'Christopher Nolan' for specific details!"
    
    return "Hello! I'm AskCupid 🎬, your movie expert! Ask me about specific movies, actors, or directors for detailed information! 🍿"

# Test endpoint to verify Groq is working


 
    

@csrf_exempt
def test_groq(request):
    """Test if Groq API is working with current models"""
    try:
        from groq import Groq
        from django.conf import settings
        
        client = Groq(api_key=settings.GROQ_API_KEY)
        
        # Test with current models
        models_to_test = [
            "llama-3.1-8b-instant",
            "llama-3.1-70b-versatile", 
            "mixtral-8x7b-32768",
            "gemma2-9b-it"
        ]
        
        results = {}
        for model in models_to_test:
            try:
                chat_completion = client.chat.completions.create(
                    messages=[{"role": "user", "content": "Say just 'SUCCESS'"}],
                    model=model,
                    max_tokens=10,
                )
                results[model] = {
                    'status': 'success',
                    'response': chat_completion.choices[0].message.content
                }
            except Exception as e:
                results[model] = {
                    'status': 'error',
                    'error': str(e)
                }
        
        return JsonResponse({
            'status': 'test_completed',
            'results': results,
            'message': 'Testing all available Groq models'
        })
    except Exception as e:
        return JsonResponse({
            'status': 'error', 
            'error': str(e),
            'message': 'Failed to test Groq API'
        })