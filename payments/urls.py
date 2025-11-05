from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    path('plans/', views.premium_plans, name='premium_plans'),
    path('payment/<int:plan_id>/', views.razorpay_payment, name='razorpay_payment'),  # NEW - Add this line
    path('create-order/<int:plan_id>/', views.create_order, name='create_order'),
    path('payment-verification/', views.payment_verification, name='payment_verification'),
    path('success/', views.subscription_success, name='subscription_success'),
    path('failed/', views.subscription_failed, name='subscription_failed'),
    path('premium-features/', views.premium_features, name='premium_features'),
    path('payment-history/', views.payment_history, name='payment_history'),
    path('cancel-subscription/', views.cancel_subscription, name='cancel_subscription'),
]