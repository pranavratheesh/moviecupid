from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_protect
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from django.utils import timezone
import uuid

from .models import UserProfile, EmailVerification
from movies.models import UserPreferences

def send_verification_email(user, request):
    """Send email verification link to user"""
    try:
        # Create verification token
        verification = EmailVerification.objects.create(
            user=user,
            token=uuid.uuid4()
        )
        
        # Update profile
        profile = user.profile
        profile.verification_sent_at = timezone.now()
        profile.save()
        
        # Build verification URL
        verification_url = request.build_absolute_uri(
            f'/auth/verify-email/{verification.token}/'
        )
        
        # Email content
        subject = 'Verify your MovieHub account'
        html_message = render_to_string('authentication/verification_email.html', {
            'user': user,
            'verification_url': verification_url,
        })
        plain_message = strip_tags(html_message)
        
        # Send email
        send_mail(
            subject,
            plain_message,
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
            html_message=html_message,
            fail_silently=False,
        )
        
        return True
    except Exception as e:
        print(f"Error sending verification email: {e}")
        return False

@csrf_protect
def register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        user_type = request.POST.get('user_type', 'viewer')
        
        # Validation
        errors = []
        
        if not all([username, email, password, confirm_password]):
            errors.append('Please fill in all required fields')
        
        if len(username) < 3:
            errors.append('Username must be at least 3 characters long')
        
        if len(password) < 6:
            errors.append('Password must be at least 6 characters long')
        
        if password != confirm_password:
            errors.append('Passwords do not match')
        
        if User.objects.filter(username=username).exists():
            errors.append('Username already exists')
        
        if User.objects.filter(email=email).exists():
            errors.append('Email already exists')
        
        if errors:
            for error in errors:
                messages.error(request, error)
            return render(request, 'authentication/register.html', {
                'username': username,
                'email': email,
                'user_type': user_type,
            })
        
        # Create user
        try:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password
            )
            
            # Create user profile
            profile = UserProfile.objects.create(
                user=user,
                user_type=user_type
            )
            
            # Set moderator permissions
            if user_type == 'moderator':
                profile.can_manage_content = True
                profile.can_manage_users = True
                profile.save()
            
            # Create default preferences
            UserPreferences.objects.create(user=user)
            
            # Send verification email
            if send_verification_email(user, request):
                messages.success(request, 
                    f'Account created successfully! Please check your email ({email}) to verify your account. You can use Mailinator for testing.'
                )
            else:
                messages.warning(request,
                    'Account created but we could not send verification email. Please try logging in directly.'
                )
            
            return redirect('login')
            
        except Exception as e:
            print(f"Registration error: {e}")
            messages.error(request, f'An error occurred during registration: {str(e)}')
            return render(request, 'authentication/register.html')
    
    return render(request, 'authentication/register.html')

def verify_email(request, token):
    """Verify user's email address"""
    try:
        verification = EmailVerification.objects.get(token=token, is_used=False)
        
        if verification.is_expired():
            messages.error(request, 'Verification link has expired. Please register again.')
            return redirect('register')
        
        # Mark email as verified
        user = verification.user
        user.profile.email_verified = True
        user.profile.save()
        
        # Mark verification as used
        verification.is_used = True
        verification.save()
        
        messages.success(request, 'Email verified successfully! You can now log in.')
        return redirect('login')
        
    except EmailVerification.DoesNotExist:
        messages.error(request, 'Invalid verification link.')
        return redirect('register')

@csrf_protect
def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        if not username or not password:
            messages.error(request, 'Please fill in all fields')
            return render(request, 'authentication/login.html')
        
        # Authenticate user
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            # Check if email is verified
            if hasattr(user, 'profile') and not user.profile.email_verified:
                messages.error(request, 
                    'Please verify your email address before logging in. '
                    'Check your email (including spam folder) for the verification link.'
                )
                return render(request, 'authentication/login.html')
            
            # Login successful
            login(request, user)
            user_type = user.profile.get_user_type_display() if hasattr(user, 'profile') else 'Viewer'
            messages.success(request, f'Welcome back, {username}! ({user_type})')
            
            next_page = request.GET.get('next', 'home')
            return redirect(next_page)
        else:
            messages.error(request, 'Invalid username or password')
            return render(request, 'authentication/login.html')
    
    return render(request, 'authentication/login.html')

def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully')
    return redirect('home')

@login_required
def profile(request):
    user = request.user
    context = {
        'user': user,
    }
    return render(request, 'authentication/profile.html', context)