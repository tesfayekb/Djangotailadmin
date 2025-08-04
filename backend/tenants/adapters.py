"""
Custom Allauth Adapters for Multi-Tenant Authentication
"""

from allauth.account.adapter import DefaultAccountAdapter
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import HttpRequest
from django.utils.translation import gettext_lazy as _
from .models import Client
from django.contrib.sites.shortcuts import get_current_site
from django.utils import timezone

User = get_user_model()


class CustomAccountAdapter(DefaultAccountAdapter):
    """Custom account adapter for tenant-aware authentication"""
    
    def is_open_for_signup(self, request: HttpRequest) -> bool:
        """Allow signup for all users"""
        return True
    
    def save_user(self, request, user, form, commit=True):
        """Save user with tenant information"""
        user = super().save_user(request, user, form, commit=False)
        
        # Set tenant if available in request
        if hasattr(request, 'tenant'):
            user.tenant = request.tenant
        else:
            # For public signup, create a new tenant
            company_name = form.cleaned_data.get('company_name', '')
            if company_name:
                # Create new tenant for the user
                tenant = Client.objects.create(
                    name=company_name,
                    paid_until=timezone.now().date() + timezone.timedelta(days=30),  # 30-day trial
                    on_trial=True
                )
                user.tenant = tenant
        
        if commit:
            user.save()
        
        return user
    
    def get_login_redirect_url(self, request):
        """Custom login redirect URL"""
        if hasattr(request, 'tenant'):
            return f'/tenant/{request.tenant.schema_name}/dashboard/'
        return '/dashboard/'
    
    def get_logout_redirect_url(self, request):
        """Custom logout redirect URL"""
        return '/'
    
    def send_confirmation_mail(self, request, emailconfirmation, signup):
        """Custom email confirmation"""
        current_site = get_current_site(request)
        activate_url = self.get_email_confirmation_url(request, emailconfirmation)
        
        ctx = {
            "user": emailconfirmation.email_address.user,
            "activate_url": activate_url,
            "current_site": current_site,
            "key": emailconfirmation.key,
        }
        
        if signup:
            email_template = 'account/email/email_confirmation_signup'
        else:
            email_template = 'account/email/email_confirmation'
        
        self.send_mail(email_template, emailconfirmation.email_address.email, ctx)
    
    def send_mail(self, template_prefix, email, context):
        """Custom email sending with tenant context"""
        msg = self.render_mail(template_prefix, email, context)
        msg.send()


class CustomSocialAccountAdapter(DefaultSocialAccountAdapter):
    """Custom social account adapter for tenant-aware authentication"""
    
    def is_open_for_signup(self, request, sociallogin):
        """Allow social signup for all users"""
        return True
    
    def save_user(self, request, sociallogin, form=None):
        """Save social user with tenant information"""
        user = super().save_user(request, sociallogin, form)
        
        # Set tenant if available in request
        if hasattr(request, 'tenant'):
            user.tenant = request.tenant
            user.save()
        
        return user
    
    def populate_user(self, request, sociallogin, data):
        """Populate user data from social login"""
        user = super().populate_user(request, sociallogin, data)
        
        # Set tenant if available in request
        if hasattr(request, 'tenant'):
            user.tenant = request.tenant
        
        return user 