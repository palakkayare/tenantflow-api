from rest_framework import viewsets, permissions
from apps.tenants.permissions import HasTenantHeader, CanWriteTenantData
from .models import Project, Issue
from .serializers import ProjectSerializer, IssueSerializer

class ProjectViewSet(viewsets.ModelViewSet):
    serializer_class = ProjectSerializer
    permission_classes = [permissions.IsAuthenticated, HasTenantHeader, CanWriteTenantData]

    def get_queryset(self):
        
        # Due to 'tenant_id', it will only fetch projects belonging to active companies!
        # # Using 'select_related('lead')' avoids N+1 total queries.
        return Project.objects.select_related('lead').all()


class IssueViewSet(viewsets.ModelViewSet):
    serializer_class = IssueSerializer
    permission_classes = [permissions.IsAuthenticated, HasTenantHeader, CanWriteTenantData]

    def get_queryset(self):
        queryset = Issue.objects.select_related('project', 'assignee', 'reporter').all()
        
        # Optional query filtering: ?project=<uuid>&status=TODO
        project_id = self.request.query_params.get('project')
        status_param = self.request.query_params.get('status')
        
        if project_id:
            queryset = queryset.filter(project_id=project_id)
        if status_param:
            queryset = queryset.filter(status=status_param)
            
        return queryset
