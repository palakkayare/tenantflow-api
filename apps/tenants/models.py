import uuid
from django.conf import settings
from django.db import models
from .context import get_current_tenant

class Organization(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class Membership(models.Model):
    class Role(models.TextChoices):
        OWNER = 'OWNER', 'Owner'
        ADMIN = 'ADMIN', 'Admin'
        MEMBER = 'MEMBER', 'Member'
        VIEWER = 'VIEWER', 'Viewer'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='memberships')
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='memberships')
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.MEMBER)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'organization') # Add unique constraint to prevent duplicate memberships

# --- AUTOMATIC DATA ISOLATION LOGIC ---

class TenantManager(models.Manager):
    def get_queryset(self):
        queryset = super().get_queryset()
        tenant = get_current_tenant()
        if tenant:
            return queryset.filter(organization=tenant)
        return queryset

class TenantAwareModel(models.Model):
    """Jo bhi model is class ko inherit karega (jaise Project, Issue), uska data automatically isolate hoga."""
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE)

    objects = TenantManager()      # Auto-filtered manager
    all_objects = models.Manager() # Admin/System level unfiltered manager

    class Meta:
        abstract = True
