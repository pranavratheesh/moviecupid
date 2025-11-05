import os
import logging
from django.conf import settings

logger = logging.getLogger(__name__)

class AskCupidGroq:
    def __init__(self):
        self.name = "AskCupid"
        self.client = None
        self.is_initialized = False
        
        # Available Groq models (updated)
        self.available_models = [
            "llama-3.1-8b-instant",  # Fast and efficient
            "llama-3.1-70b-versatile",  # More powerful
            "mixtral-8x7b-32768",  # Large context
            "gemma2-9b-it"  # Google's model
        ]
        
        # Check if API key exists
        if not hasattr(settings, 'GROQ_API_KEY') or not settings.GROQ_API_KEY:
            logger.error("❌ GROQ_API_KEY not found in settings")
            return
        
        try:
            from groq import Groq
            self.client = Groq(api_key=settings.GROQ_API_KEY)
            
            # Test with available models
            working_model = self._test_connection()
            if working_model:
                self.model = working_model
                self.is_initialized = True
                logger.info(f"✅ AskCupid Groq initialized successfully with model: {self.model}")
            else:
                logger.error("❌ All Groq models failed")
                
        except ImportError:
            logger.error("❌ groq package not installed. Run: pip install groq")
        except Exception as e:
            logger.error(f"❌ AskCupid Groq initialization failed: {e}")

    def _test_connection(self):
        """Test if Groq API is accessible with available models"""
        for model in self.available_models:
            try:
                logger.info(f"🔄 Testing model: {model}")
                chat_completion = self.client.chat.completions.create(
                    messages=[{"role": "user", "content": "Say 'OK'"}],
                    model=model,
                    max_tokens=5,
                )
                result = chat_completion.choices[0].message.content
                logger.info(f"✅ Model {model} test successful: {result}")
                return model
            except Exception as e:
                logger.warning(f"❌ Model {model} failed: {str(e)[:100]}...")
                continue
        return None

    def get_response(self, user_message):
        """Get response from Groq API"""
        if not user_message or not user_message.strip():
            return self._get_welcome_message()
        
        user_message = user_message.strip()
        logger.info(f"🎬 User asked: {user_message}")
        
        # Try Groq API first
        if self.client and self.is_initialized:
            try:
                response = self._call_groq_api(user_message)
                if response and self._is_valid_response(response):
                    logger.info(f"✅ Groq API response successful")
                    return response
                else:
                    logger.warning("⚠️ Groq API returned invalid response")
            except Exception as e:
                logger.error(f"❌ Groq API call failed: {e}")
        
        # Fallback to local responses
        logger.info("🔄 Using fallback response")
        return self.get_fallback_response(user_message)
    
    def _call_groq_api(self, user_message):
        """Make actual API call to Groq"""
        try:
            messages = [
                {
                    "role": "system",
                    "content": """You are AskCupid, an enthusiastic movie expert chatbot. You provide detailed information about movies, actors, directors, and film trivia.

CRITICAL RULES:
1. NEVER say "I can help with movies" or similar generic phrases
2. ALWAYS provide specific movie information, facts, or details
3. If asked about actors, list their films and achievements
4. If asked about movies, provide plot, cast, director, and interesting facts
5. Use emojis occasionally (🎬⭐🎭🏆)
6. Be conversational but informative
7. Provide bullet points for lists when appropriate
8. Keep responses engaging and detailed

BAD RESPONSE: "I can help you with movie information"
GOOD RESPONSE: "**Shah Rukh Khan** 🎭 - King of Bollywood! Known for Dilwale Dulhania Le Jayenge, Chak De India, and over 80 films..."

If you don't know something, be honest and suggest related topics."""
                },
                {
                    "role": "user", 
                    "content": user_message
                }
            ]
            
            chat_completion = self.client.chat.completions.create(
                messages=messages,
                model=self.model,  # Use the working model
                temperature=0.8,
                max_tokens=800,
            )
            
            response = chat_completion.choices[0].message.content.strip()
            logger.info(f"📝 Raw Groq response: {response[:200]}...")
            return response
            
        except Exception as e:
            logger.error(f"❌ Groq API call error: {e}")
            return None
    
    def _is_valid_response(self, response):
        """Check if response is not generic"""
        if not response or len(response.strip()) < 10:
            return False
            
        generic_phrases = [
            "i can help",
            "i'm here to help", 
            "ask me about",
            "i can tell you about",
            "feel free to ask",
            "how can i assist",
            "what would you like to know"
        ]
        response_lower = response.lower()
        return not any(phrase in response_lower for phrase in generic_phrases)
    
    def _get_welcome_message(self):
        return "Hello! I'm AskCupid 🎬, your movie expert! Ask me about specific films, actors, or directors!"
    
    def get_fallback_response(self, user_message):
        """Local fallback responses"""
        user_lower = user_message.lower()
        
        # Enhanced fallback responses
        fallback_responses = {
            'shah rukh khan': """**Shah Rukh Khan** 🎭 - King of Bollywood!

• **Career**: 80+ films since 1992
• **Best Films**: Dilwale Dulhania Le Jayenge, Chak De! India, My Name is Khan, Chennai Express
• **Awards**: 14 Filmfare Awards, Padma Shri, Legion of Honour
• **Interesting Fact**: World's second-richest actor and owns Kolkata Knight Riders IPL team!

Want to know about any specific SRK movie? 😊""",

            'inception': """**Inception** (2010) 🌀 - Christopher Nolan's mind-bending sci-fi!

**Plot**: Dom Cobb leads a team that enters dreams to plant ideas in people's subconscious across multiple dream layers.

**Cast**: Leonardo DiCaprio, Marion Cotillard, Tom Hardy, Ellen Page

**Achievements**: Won 4 Oscars, $836 million box office

Interested in similar mind-bending films? 🎥""",

            'christopher nolan': """**Christopher Nolan** 🎬 - Visionary filmmaker!

**Notable Films**:
• The Dark Knight Trilogy
• Inception
• Interstellar
• Tenet
• Oppenheimer

**Style**: Practical effects, complex narratives, philosophical themes

Which Nolan film interests you? 📽️""",

            'dark knight': """**The Dark Knight** (2008) 🦇

**Director**: Christopher Nolan
**Starring**: Christian Bale, Heath Ledger, Aaron Eckhart
**Joker**: Heath Ledger won posthumous Oscar
**Rating**: 9.0/10 IMDb

One of the greatest superhero films ever made! 🏆""",

            'best movie': """**Must-Watch Films** 🏆:

**Hollywood**:
• The Godfather (1972)
• The Shawshank Redemption (1994)
• The Dark Knight (2008)

**Bollywood**:
• 3 Idiots (2009)
• Dangal (2016)
• Lagaan (2001)

Looking for a specific genre? 🎬"""
        }
        
        for key, response in fallback_responses.items():
            if key in user_lower:
                return response
        
        # Smart fallback based on query type
        if any(word in user_lower for word in ['actor', 'actress', 'star']):
            return "I know about many actors! 🎭 Try asking about:\n• Shah Rukh Khan\n• Aamir Khan\n• Leonardo DiCaprio\n• Tom Hardy\n\nWhich actor would you like to know about?"
        
        elif any(word in user_lower for word in ['director', 'filmmaker']):
            return "Great directors make great films! 🎬 I can tell you about:\n• Christopher Nolan\n• Rajkumar Hirani\n• Steven Spielberg\n• Quentin Tarantino\n\nWhich director interests you?"
        
        elif any(word in user_lower for word in ['movie', 'film', 'bollywood', 'hollywood']):
            return "I'd love to discuss movies! 🎬 Try asking about:\n• 'Inception plot'\n• 'Shah Rukh Khan movies'\n• 'Christopher Nolan best films'\n• 'The Dark Knight cast'\n\nOr ask for movie recommendations!"
        
        return "Hello! I'm AskCupid 🎬, your movie expert! Ask me about specific movies, actors, or directors for detailed information! 🍿"