from django.urls import path
from .views import OrganizationListCreateView, TenantMemberListView, InviteMemberView

urlpatterns = [
    path('organizations/', OrganizationListCreateView.as_view(), name='org-list-create'),
    path('members/', TenantMemberListView.as_view(), name='tenant-members'),
    path('members/invite/', InviteMemberView.as_view(), name='invite-member'),
]
