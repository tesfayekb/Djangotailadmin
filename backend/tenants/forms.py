"""
Custom Allauth Forms for Multi-Tenant Authentication
"""

from allauth.account.forms import (
    SignupForm, LoginForm, ChangePasswordForm, 
    ResetPasswordForm, ResetPasswordKeyForm
)
from django import forms
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _

User = get_user_model()


class CustomSignupForm(SignupForm):
    """Custom signup form with tenant awareness"""
    
    first_name = forms.CharField(
        max_length=30,
        required=True,
        label=_('First Name'),
        widget=forms.TextInput(attrs={'placeholder': _('First Name')})
    )
    last_name = forms.CharField(
        max_length=30,
        required=True,
        label=_('Last Name'),
        widget=forms.TextInput(attrs={'placeholder': _('Last Name')})
    )
    company_name = forms.CharField(
        max_length=100,
        required=True,
        label=_('Company Name'),
        widget=forms.TextInput(attrs={'placeholder': _('Company Name')})
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Remove username field if not required
        if not self.fields.get('username').required:
            del self.fields['username']
    
    def save(self, request):
        user = super().save(request)
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        
        # Set tenant if available in request
        if hasattr(request, 'tenant'):
            user.tenant = request.tenant
        else:
            # For public signup, we'll need to handle tenant creation
            # This will be handled by the adapter
            pass
        
        user.save()
        return user


class CustomLoginForm(LoginForm):
    """Custom login form with tenant awareness"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add tenant field if needed
        if hasattr(self, 'request') and hasattr(self.request, 'tenant'):
            self.fields['tenant'] = forms.CharField(
                initial=self.request.tenant.name if self.request.tenant else '',
                widget=forms.HiddenInput()
            )
    
    def clean(self):
        cleaned_data = super().clean()
        # Add tenant validation if needed
        return cleaned_data


class CustomChangePasswordForm(ChangePasswordForm):
    """Custom change password form"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Customize password validation if needed
        pass


class CustomResetPasswordForm(ResetPasswordForm):
    """Custom password reset form"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add tenant field if needed
        if hasattr(self, 'request') and hasattr(self.request, 'tenant'):
            self.fields['tenant'] = forms.CharField(
                initial=self.request.tenant.name if self.request.tenant else '',
                widget=forms.HiddenInput()
            )
    
    def clean_email(self):
        email = self.cleaned_data['email']
        # Add tenant-specific email validation if needed
        return email


class CustomResetPasswordKeyForm(ResetPasswordKeyForm):
    """Custom password reset key form"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Customize form if needed
        pass 