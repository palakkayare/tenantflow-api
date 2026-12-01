from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken
from apps.tenants.models import Organization, Membership
from apps.projects.models import Project, Issue

User = get_user_model()

class TenantIsolationTestCase(APITestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(email="alice@companya.com", full_name="Alice", password="password123")
        self.user_b = User.objects.create_user(email="bob@companyb.com", full_name="Bob", password="password123")

        self.org_a = Organization.objects.create(name="Company A", slug="company-a")
        self.org_b = Organization.objects.create(name="Company B", slug="company-b")

        Membership.objects.create(user=self.user_a, organization=self.org_a, role=Membership.Role.OWNER)
        Membership.objects.create(user=self.user_b, organization=self.org_b, role=Membership.Role.OWNER)

        self.project_a = Project.all_objects.create(organization=self.org_a, name="Secret Project", key="SEC")
        self.issue_a = Issue.all_objects.create(
            organization=self.org_a, project=self.project_a, number=1, title="Confidential Bug", reporter=self.user_a
        )

        
        # Create a valid access token for Bob
        self.bob_token = str(RefreshToken.for_user(self.user_b).access_token)

    def test_cross_tenant_access_blocked(self):
        # Bob (Company B) attempts to access Company A's tenant ID by sending his token.
        response = self.client.get(
            "/api/issues/",
            HTTP_AUTHORIZATION=f"Bearer {self.bob_token}",
            HTTP_X_TENANT_ID=str(self.org_a.id)
        )
        
        # Should get a 403 Forbidden
        self.assertEqual(response.status_code, 403)

    def test_tenant_data_isolation(self):
        # Bob sees issues in his own tenant -> 0 issues should be visible (not Alice's ticket)
        response = self.client.get(
            "/api/issues/",
            HTTP_AUTHORIZATION=f"Bearer {self.bob_token}",
            HTTP_X_TENANT_ID=str(self.org_b.id)
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 0)
