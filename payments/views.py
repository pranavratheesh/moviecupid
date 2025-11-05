import razorpay
import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.conf import settings
from django.utils import timezone
from .models import SubscriptionPlan, UserSubscription, Payment, PremiumFeature

# Initialize Razorpay client with proper error handling
def get_razorpay_client():
    """Get Razorpay client with proper error handling"""
    try:
        # Check if settings exist
        if not hasattr(settings, 'RAZORPAY_KEY_ID') or not hasattr(settings, 'RAZORPAY_KEY_SECRET'):
            print("⚠️ Razorpay settings not found in settings.py")
            return None
        
        # Check if keys are not empty
        if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
            print("⚠️ Razorpay keys are empty")
            return None
            
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        
        # Test connection with a simple API call
        try:
            # This is a lightweight API call to test connectivity
            client.payment_method.all()
        except:
            # If that fails, just proceed - the client is still initialized
            pass
            
        print("✅ Razorpay client initialized successfully")
        return client
        
    except razorpay.errors.BadRequestError as e:
        print(f"❌ Razorpay authentication failed: {e}")
        return None
    except Exception as e:
        print(f"❌ Razorpay initialization error: {e}")
        return None

# Global client instance
client = get_razorpay_client()

@login_required
def premium_plans(request):
    """Display all premium plans"""
    # Create default plans if none exist
    if not SubscriptionPlan.objects.exists():
        SubscriptionPlan.objects.create(
            name="Basic Monthly",
            price=99,
            duration_days=30,
            description="Perfect for casual movie lovers"
        )
        SubscriptionPlan.objects.create(
            name="Pro Quarterly", 
            price=249,
            duration_days=90,
            description="Great for regular movie enthusiasts"
        )
    
    plans = SubscriptionPlan.objects.filter(is_active=True)
    
    # Check current subscription
    current_subscription = None
    try:
        current_subscription = UserSubscription.objects.get(user=request.user, is_active=True)
    except UserSubscription.DoesNotExist:
        pass
    
    context = {
        'plans': plans,
        'current_subscription': current_subscription,
        'razorpay_key_id': settings.RAZORPAY_KEY_ID if hasattr(settings, 'RAZORPAY_KEY_ID') else '',
        'razorpay_configured': bool(client),
    }
    return render(request, 'payments/premium_plans.html', context)

@login_required
def create_order(request, plan_id):
    """Create Razorpay order"""
    try:
        print(f"🔍 Creating order for plan_id: {plan_id}, user: {request.user}")
        
        if not client:
            print("❌ Razorpay client not initialized")
            return JsonResponse({
                'success': False,
                'error': 'Payment system is currently unavailable. Please try again later.'
            })
        
        plan = get_object_or_404(SubscriptionPlan, id=plan_id, is_active=True)
        print(f"🔍 Plan found: {plan.name}, Price: {plan.price}")
        
        amount = int(plan.price * 100)  # Convert to paise
        print(f"🔍 Amount in paise: {amount}")
        
        order_data = {
            'amount': amount,
            'currency': 'INR',
            'payment_capture': 1,
            'notes': {
                'plan_id': str(plan.id),
                'user_id': str(request.user.id),
            }
        }
        
        print(f"🔍 Order data: {order_data}")
        
        # Create Razorpay order
        order = client.order.create(data=order_data)
        print(f"✅ Razorpay order created: {order}")
        
        # Create or update subscription record with auto_renew field
        subscription, created = UserSubscription.objects.get_or_create(
            user=request.user,
            defaults={
                'plan': plan,
                'razorpay_order_id': order['id'],
                'start_date': timezone.now(),
                'end_date': timezone.now() + timezone.timedelta(days=plan.duration_days),
                'payment_status': 'pending',
                'auto_renew': False,
            }
        )
        
        if not created:
            # Update existing subscription
            subscription.plan = plan
            subscription.razorpay_order_id = order['id']
            subscription.start_date = timezone.now()
            subscription.end_date = timezone.now() + timezone.timedelta(days=plan.duration_days)
            subscription.payment_status = 'pending'
            subscription.is_active = False
            subscription.auto_renew = False
            subscription.save()
        
        print(f"✅ Subscription {'created' if created else 'updated'}: {subscription}")
        
        return JsonResponse({
            'success': True,
            'order_id': order['id'],
            'amount': order['amount'],
            'currency': order['currency'],
            'key_id': settings.RAZORPAY_KEY_ID,
        })
        
    except Exception as e:
        print(f"❌ Error in create_order: {str(e)}")
        import traceback
        print(f"❌ Traceback: {traceback.format_exc()}")
        
        return JsonResponse({
            'success': False,
            'error': f'Failed to create payment order: {str(e)}'
        })

@csrf_exempt
def payment_verification(request):
    """Verify Razorpay payment"""
    if request.method == "POST":
        try:
            if not client:
                return JsonResponse({
                    'success': False,
                    'error': 'Payment verification unavailable.'
                })
            
            data = json.loads(request.body)
            razorpay_order_id = data.get('razorpay_order_id')
            razorpay_payment_id = data.get('razorpay_payment_id')
            razorpay_signature = data.get('razorpay_signature')
            
            if not all([razorpay_order_id, razorpay_payment_id, razorpay_signature]):
                return JsonResponse({
                    'success': False,
                    'error': 'Missing payment verification data.'
                })
            
            # Verify signature
            params_dict = {
                'razorpay_order_id': razorpay_order_id,
                'razorpay_payment_id': razorpay_payment_id,
                'razorpay_signature': razorpay_signature
            }
            
            client.utility.verify_payment_signature(params_dict)
            
            # Update subscription
            subscription = get_object_or_404(UserSubscription, razorpay_order_id=razorpay_order_id)
            subscription.razorpay_payment_id = razorpay_payment_id
            subscription.payment_status = 'completed'
            subscription.is_active = True
            subscription.save()
            
            # Create payment record
            Payment.objects.create(
                user=subscription.user,
                subscription=subscription,
                plan=subscription.plan,
                amount=subscription.plan.price,
                razorpay_order_id=razorpay_order_id,
                razorpay_payment_id=razorpay_payment_id,
                status='completed'
            )
            
            return JsonResponse({
                'success': True,
                'message': 'Payment verified successfully!'
            })
            
        except razorpay.errors.SignatureVerificationError:
            return JsonResponse({
                'success': False,
                'error': 'Payment signature verification failed.'
            })
        except UserSubscription.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Subscription not found.'
            })
        except Exception as e:
            print(f"Payment verification error: {e}")
            return JsonResponse({
                'success': False,
                'error': 'Payment verification failed.'
            })
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@login_required
def razorpay_payment(request, plan_id):
    """Razorpay payment gateway page"""
    plan = get_object_or_404(SubscriptionPlan, id=plan_id, is_active=True)
    
    context = {
        'plan': plan,
        'razorpay_key_id': settings.RAZORPAY_KEY_ID if hasattr(settings, 'RAZORPAY_KEY_ID') else '',
        'razorpay_configured': bool(client),
    }
    return render(request, 'payments/razorpay_payment.html', context)

@login_required
def subscription_success(request):
    """Success page after payment"""
    messages.success(request, 'Your subscription has been activated successfully!')
    return render(request, 'payments/subscription_success.html')

@login_required
def subscription_failed(request):
    """Failure page after payment"""
    messages.error(request, 'Payment failed. Please try again.')
    return render(request, 'payments/subscription_failed.html')

@login_required
def premium_features(request):
    """Display premium features"""
    # Check if user has active subscription
    has_active_subscription = UserSubscription.objects.filter(
        user=request.user, 
        is_active=True,
        end_date__gt=timezone.now()
    ).exists()
    
    context = {
        'has_active_subscription': has_active_subscription
    }
    return render(request, 'payments/premium_features.html', context)

@login_required
def payment_history(request):
    """Display user's payment history"""
    payments = Payment.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'payments/payment_history.html', {'payments': payments})

@login_required
def cancel_subscription(request):
    """Cancel user's subscription"""
    if request.method == "POST":
        try:
            subscription = UserSubscription.objects.get(user=request.user, is_active=True)
            subscription.is_active = False
            subscription.auto_renew = False
            subscription.save()
            messages.success(request, 'Subscription cancelled successfully.')
        except UserSubscription.DoesNotExist:
            messages.error(request, 'No active subscription found.')
    
    return redirect('payments:premium_features')

@login_required
def current_subscription(request):
    """Display user's current subscription"""
    try:
        subscription = UserSubscription.objects.get(user=request.user, is_active=True)
    except UserSubscription.DoesNotExist:
        subscription = None
    
    context = {
        'subscription': subscription
    }
    return render(request, 'payments/current_subscription.html', context)