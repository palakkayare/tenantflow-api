from concurrent.futures import ThreadPoolExecutor
from django.contrib.auth import get_user_model
from django.db import connections
from rest_framework.test import APITestCase, APITransactionTestCase
from rest_framework_simplejwt.tokens import RefreshToken
from apps.tenants.models import Organization, Membership
from apps.projects.models import Project, Issue
from apps.projects.services import create_issue_safe

User = get_user_model()

class TenantSecurityAndRBACTests(APITestCase):
    def setUp(self):
        # 2 Organizations
        self.org_a = Organization.objects.create(name="Company A", slug="company-a")
        self.org_b = Organization.objects.create(name="Company B", slug="company-b")

        # Users with different roles
        self.owner_a = User.objects.create_user(email="owner@a.com", full_name="Owner A", password="pass123")
        self.admin_a = User.objects.create_user(email="admin@a.com", full_name="Admin A", password="pass123")
        self.member_a = User.objects.create_user(email="member@a.com", full_name="Member A", password="pass123")
        self.viewer_a = User.objects.create_user(email="viewer@a.com", full_name="Viewer A", password="pass123")
        self.owner_b = User.objects.create_user(email="owner@b.com", full_name="Owner B", password="pass123")

        # Assign Roles
        Membership.objects.create(user=self.owner_a, organization=self.org_a, role=Membership.Role.OWNER)
        Membership.objects.create(user=self.admin_a, organization=self.org_a, role=Membership.Role.ADMIN)
        Membership.objects.create(user=self.member_a, organization=self.org_a, role=Membership.Role.MEMBER)
        Membership.objects.create(user=self.viewer_a, organization=self.org_a, role=Membership.Role.VIEWER)
        Membership.objects.create(user=self.owner_b, organization=self.org_b, role=Membership.Role.OWNER)

        # Project & Issue in Org A
                # Project & Issue in Org A (using service so issue_sequence increments to 1)
        self.project_a = Project.all_objects.create(organization=self.org_a, name="Core API", key="CORE")
        self.issue_a = create_issue_safe(
            organization=self.org_a, project_id=self.project_a.id, reporter=self.owner_a, title="Secret Bug"
        )


    def _auth_headers(self, user, org):
        token = str(RefreshToken.for_user(user).access_token)
        return {
            "HTTP_AUTHORIZATION": f"Bearer {token}",
            "HTTP_X_TENANT_ID": str(org.id)
        }

    # --- 1. TENANT ISOLATION TESTS ---
    def test_cross_tenant_header_blocked(self):
        """Company B ka user Company A ka X-Tenant-ID bheje toh 403 Forbidden mile."""
        res = self.client.get("/api/issues/", **self._auth_headers(self.owner_b, self.org_a))
        self.assertEqual(res.status_code, 403)

    def test_tenant_data_isolation_in_queries(self):
        """Company B ko sirf apna data dikhe, Company A ka ticket nahi."""
        res = self.client.get("/api/issues/", **self._auth_headers(self.owner_b, self.org_b))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data), 0)

    # --- 2. RBAC ROLE TESTS (OWNER, ADMIN, MEMBER, VIEWER) ---
    def test_viewer_read_only_permission(self):
        """VIEWER tickets dekh sakta hai (200), par create/edit nahi kar sakta (403)."""
        headers = self._auth_headers(self.viewer_a, self.org_a)
        get_res = self.client.get("/api/issues/", **headers)
        self.assertEqual(get_res.status_code, 200)

        post_res = self.client.post(
            "/api/issues/",
            {"project": str(self.project_a.id), "title": "Viewer Hack"},
            **headers
        )
        self.assertEqual(post_res.status_code, 403)

    def test_member_can_create_issue_but_cannot_invite(self):
        """MEMBER ticket bana sakta hai (201), par naye team member ko invite nahi kar sakta (403)."""
        headers = self._auth_headers(self.member_a, self.org_a)
        issue_res = self.client.post(
            "/api/issues/",
            {"project": str(self.project_a.id), "title": "Member Task"},
            **headers
        )
        self.assertEqual(issue_res.status_code, 201)

        invite_res = self.client.post(
            "/api/tenants/members/invite/",
            {"email": "owner@b.com", "role": "MEMBER"},
            **headers
        )
        self.assertEqual(invite_res.status_code, 403)

    def test_admin_can_invite_members(self):
        """ADMIN aur OWNER naye members ko invite kar sakte hain (201)."""
        headers = self._auth_headers(self.admin_a, self.org_a)
        invite_res = self.client.post(
            "/api/tenants/members/invite/",
            {"email": "owner@b.com", "role": "VIEWER"},
            **headers
        )
        self.assertEqual(invite_res.status_code, 201)


# --- 3. CONCURRENCY / RACE CONDITION TEST ---
class ConcurrencyIssueCreationTest(APITransactionTestCase):
    def setUp(self):
        self.org = Organization.objects.create(name="Concurrent Corp", slug="concurrent-corp")
        self.user = User.objects.create_user(email="dev@corp.com", full_name="Dev", password="pass123")
        self.project = Project.all_objects.create(organization=self.org, name="Engine", key="ENG")

    def test_concurrent_issue_creation_no_duplicate_keys(self):
        """10 concurrent threads ek saath ticket banayein -> ENG-1 se ENG-10 tak bina duplicate ke banein."""
        def worker(i):
            try:
                issue = create_issue_safe(
                    organization=self.org,
                    project_id=self.project.id,
                    reporter=self.user,
                    title=f"Concurrent Bug {i}"
                )
                return issue.number
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=10) as executor:
            results = list(executor.map(worker, range(10)))

        # Verify: 10 unique sequential numbers [1, 2, ..., 10] generate hone chahiye
        self.assertEqual(sorted(results), list(range(1, 11)))
        self.assertEqual(Issue.all_objects.filter(project=self.project).count(), 10)
