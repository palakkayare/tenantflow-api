from django.http import JsonResponse
from rest_framework_simplejwt.authentication import JWTAuthentication
from .context import set_current_tenant
from .models import Membership

class TenantMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        set_current_tenant(None) # Rest current tenant on every request
        tenant_id = request.headers.get('X-Tenant-ID')

        if tenant_id:
            # # Extract the token from the request (since it runs after the DRF Auth middleware)
            user = getattr(request, 'user', None)
            if not user or not user.is_authenticated:
                try:
                    auth_result = JWTAuthentication().authenticate(request)
                    if auth_result:
                        user, _ = auth_result
                        request.user = user
                except Exception:
                    return JsonResponse({'error': 'Invalid Token'}, status=401)

            if not user or not user.is_authenticated:
                return JsonResponse({'error': 'Authentication required for tenant access'}, status=401)

            # Check whether the user is a member of this company or not
            membership = Membership.objects.select_related('organization').filter(
                user=user, organization_id=tenant_id
            ).first()

            if not membership:
                return JsonResponse({'error': 'Aap is organization ke member nahi hain'}, status=403)

            request.tenant = membership.organization
            request.tenant_role = membership.role
            set_current_tenant(membership.organization)

        response = self.get_response(request)
        set_current_tenant(None) # Clean up when the request is finished
        return response
