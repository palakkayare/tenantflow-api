from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers
from .models import Organization, Membership

User = get_user_model()

class OrganizationSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()

    class Meta:
        model = Organization
        fields = ('id', 'name', 'slug', 'role', 'created_at')
        read_only_fields = ('id', 'created_at')

    def get_role(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            membership = Membership.objects.filter(user=request.user, organization=obj).first()
            return membership.role if membership else None
        return None

    def create(self, validated_data):
        # Transaction ensures that both Organization and OWNER Membership are created simultaneously 
        with transaction.atomic():
            user = self.context['request'].user
            org = Organization.objects.create(**validated_data)
            Membership.objects.create(
                user=user,
                organization=org,
                role=Membership.Role.OWNER
            )
            return org

class MembershipSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source='user.email', read_only=True)
    full_name = serializers.CharField(source='user.full_name', read_only=True)

    class Meta:
        model = Membership
        fields = ('id', 'email', 'full_name', 'role', 'joined_at')

class InviteMemberSerializer(serializers.Serializer):
    email = serializers.EmailField()
    role = serializers.ChoiceField(choices=Membership.Role.choices, default=Membership.Role.MEMBER)

    def validate_email(self, value):
        if not User.objects.filter(email=value).exists():
            raise serializers.ValidationError("Is no user registered with email. How to register them first.")
        return value
