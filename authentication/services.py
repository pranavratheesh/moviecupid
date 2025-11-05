import random
from twilio.rest import Client
from django.conf import settings

class TwilioService:
    def __init__(self):
        self.client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        self.phone_number = settings.TWILIO_PHONE_NUMBER
    
    def generate_otp(self):
        return str(random.randint(100000, 999999))
    
    def send_otp(self, to_phone, otp):
        try:
            message = self.client.messages.create(
                body=f'Your MovieHub verification code is: {otp}',
                from_=self.phone_number,
                to=to_phone
            )
            return True
        except Exception as e:
            print(f"Twilio error: {e}")
            return False

class OTPService:
    def __init__(self):
        self.twilio_service = TwilioService()
    
    def send_verification_otp(self, user, phone_number):
        from .models import OTPVerification
        
        # Delete any existing OTPs for this user
        OTPVerification.objects.filter(user=user).delete()
        
        # Generate new OTP
        otp = self.twilio_service.generate_otp()
        
        # Create OTP record
        otp_record = OTPVerification.objects.create(
            user=user,
            otp=otp,
            phone_number=phone_number
        )
        
        # Send OTP via Twilio
        if self.twilio_service.send_otp(phone_number, otp):
            return otp_record
        return None
    
    def verify_otp(self, user, otp_code):
        from .models import OTPVerification
        
        try:
            otp_record = OTPVerification.objects.get(user=user, otp=otp_code, is_verified=False)
            
            if otp_record.is_expired():
                return False, "OTP has expired"
            
            otp_record.is_verified = True
            otp_record.save()
            
            # Mark user as verified
            user.phone_verified = True
            user.save()
            
            return True, "Phone number verified successfully"
            
        except OTPVerification.DoesNotExist:
            return False, "Invalid OTP"