from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Profile, ConversionTask

class UserSerializer(serializers.ModelSerializer):
    credits = serializers.IntegerField(source='profile.credits', read_only=True)

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'credits')

class ConversionTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConversionTask
        fields = ('id', 'pcd_file', 'dxf_file', 'status', 'created_at', 'updated_at', 'error_message')
        read_only_fields = ('id', 'dxf_file', 'status', 'created_at', 'updated_at', 'error_message')
