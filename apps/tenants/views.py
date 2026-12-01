from django.contrib.auth import get_user_model
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Organization, Membership
from .serializers import OrganizationSerializer, MembershipSerializer, InviteMemberSerializer
from .permissions import HasTenantHeader, IsTenantAdminOrOwner

User = get_user_model()

class OrganizationListCreateView(generics.ListCreateAPIView):
    """User can see his other companies and can create new company."""
    serializer_class = OrganizationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # Show only the organizations of which this user is a member.
        return Organization.objects.filter(memberships__user=self.request.user)

class TenantMemberListView(generics.ListAPIView):
    """List of all team members of active company (X-Tenant-ID)."""
    serializer_class = MembershipSerializer
    permission_classes = [permissions.IsAuthenticated, HasTenantHeader]

    def get_queryset(self):
        return Membership.objects.select_related('user').filter(organization=self.request.tenant)

class InviteMemberView(APIView):
    """Only OWNER or ADMIN can add a registered user to the company."""
    permission_classes = [permissions.IsAuthenticated, HasTenantHeader, IsTenantAdminOrOwner]

    def post(self, request):
        serializer = InviteMemberSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_to_invite = User.objects.get(email=serializer.validated_data['email'])
        role = serializer.validated_data['role']

        membership, created = Membership.objects.get_or_create(
            user=user_to_invite,
            organization=request.tenant,
            defaults={'role': role}
        )

        if not created:
            return Response(
                {"error": "Yes The user is already a member of this organization."},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            MembershipSerializer(membership).data,
            status=status.HTTP_201_CREATED
        )
