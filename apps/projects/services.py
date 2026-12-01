from django.db import transaction
from .models import Project, Issue

def create_issue_safe(*, organization, project_id, reporter, title, description="", priority="MEDIUM", assignee=None):
    """
    Creates sequential tickets (e.g., Ing-1, Ing-2) in a concurrency-safe manner.
    """
    with transaction.atomic():
       # select_for_update() locks this specific project row until the transaction is complete.
        project = Project.objects.select_for_update().get(id=project_id, organization=organization)
        
        project.issue_sequence += 1
        project.save(update_fields=['issue_sequence'])

        issue = Issue.objects.create(
            organization=organization,
            project=project,
            number=project.issue_sequence,
            title=title,
            description=description,
            priority=priority,
            assignee=assignee,
            reporter=reporter
        )
        return issue
