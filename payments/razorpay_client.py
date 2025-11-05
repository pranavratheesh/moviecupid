# payments/razorpay_client.py
import razorpay
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

class RazorpayService:
    _client = None
    _is_initialized = False
    
    @classmethod
    def initialize(cls):
        """Initialize Razorpay client with proper error handling"""
        if cls._is_initialized:
            return cls._client
            
        try:
            if not settings.RAZORPAY_ENABLED:
                logger.warning("Razorpay is disabled - missing API keys")
                cls._is_initialized = True
                return None
                
            cls._client = razorpay.Client(auth=(
                settings.RAZORPAY_KEY_ID, 
                settings.RAZORPAY_KEY_SECRET
            ))
            
            # Test the connection
            cls._client.utility.health_check()
            logger.info("✅ Razorpay client initialized successfully")
            cls._is_initialized = True
            
        except razorpay.errors.BadRequestError as e:
            logger.error(f"❌ Razorpay authentication failed: {e}")
            cls._client = None
            cls._is_initialized = True
        except Exception as e:
            logger.error(f"❌ Razorpay initialization error: {e}")
            cls._client = None
            cls._is_initialized = True
            
        return cls._client
    
    @classmethod
    def get_client(cls):
        """Get Razorpay client instance"""
        if not cls._is_initialized:
            return cls.initialize()
        return cls._client
    
    @classmethod
    def is_available(cls):
        """Check if Razorpay is available"""
        return cls.get_client() is not None

# Initialize on import
razorpay_client = RazorpayService.get_client()