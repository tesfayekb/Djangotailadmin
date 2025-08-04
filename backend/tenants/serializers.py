"""
Serializers for Multi-Tenant Authentication API
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model, authenticate
from django.contrib.auth.password_validation import validate_password
from django.utils.translation import gettext_lazy as _
from .models import Client, TenantUser
from django.utils import timezone

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """User serializer for API responses"""
    
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 
                 'is_active', 'date_joined', 'tenant')
        read_only_fields = ('id', 'date_joined', 'tenant')


class UserCreateSerializer(serializers.ModelSerializer):
    """User creation serializer"""
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True)
    company_name = serializers.CharField(max_length=100, required=True)
    
    class Meta:
        model = User
        fields = ('username', 'email', 'password', 'password_confirm', 
                 'first_name', 'last_name', 'company_name')
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError("Passwords don't match")
        return attrs
    
    def create(self, validated_data):
        company_name = validated_data.pop('company_name')
        password_confirm = validated_data.pop('password_confirm')
        
        # Create tenant first
        tenant = Client.objects.create(
            name=company_name,
            paid_until=timezone.now().date() + timezone.timedelta(days=30),
            on_trial=True
        )
        
        # Create user
        user = User.objects.create_user(
            **validated_data,
            tenant=tenant
        )
        
        return user


class LoginSerializer(serializers.Serializer):
    """Login serializer"""
    username = serializers.CharField(max_length=255)
    password = serializers.CharField(max_length=128, write_only=True)
    
    def validate(self, attrs):
        username = attrs.get('username')
        password = attrs.get('password')
        
        if username and password:
            user = authenticate(username=username, password=password)
            if not user:
                raise serializers.ValidationError(
                    _('Unable to log in with provided credentials.')
                )
            if not user.is_active:
                raise serializers.ValidationError(
                    _('User account is disabled.')
                )
        else:
            raise serializers.ValidationError(
                _('Must include "username" and "password".')
            )
        
        attrs['user'] = user
        return attrs


class PasswordChangeSerializer(serializers.Serializer):
    """Password change serializer"""
    old_password = serializers.CharField(max_length=128, write_only=True)
    new_password = serializers.CharField(max_length=128, write_only=True, validators=[validate_password])
    new_password_confirm = serializers.CharField(max_length=128, write_only=True)
    
    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError("New passwords don't match")
        return attrs
    
    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError("Old password is incorrect")
        return value


class PasswordResetSerializer(serializers.Serializer):
    """Password reset serializer"""
    email = serializers.EmailField()
    
    def validate_email(self, value):
        try:
            User.objects.get(email=value)
        except User.DoesNotExist:
            raise serializers.ValidationError("No user found with this email address")
        return value


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Password reset confirmation serializer"""
    token = serializers.CharField()
    uid = serializers.CharField()
    new_password = serializers.CharField(max_length=128, write_only=True, validators=[validate_password])
    new_password_confirm = serializers.CharField(max_length=128, write_only=True)
    
    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError("Passwords don't match")
        return attrs


class TenantSerializer(serializers.ModelSerializer):
    """Tenant serializer"""
    
    class Meta:
        model = Client
        fields = ('id', 'name', 'paid_until', 'on_trial', 'created_on')
        read_only_fields = ('id', 'created_on')


class UserProfileSerializer(serializers.ModelSerializer):
    """User profile serializer"""
    tenant = TenantSerializer(read_only=True)
    
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 
                 'is_active', 'date_joined', 'tenant', 'is_tenant_admin')
        read_only_fields = ('id', 'date_joined', 'tenant', 'is_tenant_admin') 