from django.contrib.auth import get_user_model
from rest_framework import serializers
from apps.tenants.models import Membership
from .models import Project, Issue
from .services import create_issue_safe

User = get_user_model()

class ProjectSerializer(serializers.ModelSerializer):
    lead_email = serializers.EmailField(source='lead.email', read_only=True)

    class Meta:
        model = Project
        fields = ('id', 'name', 'key', 'description', 'issue_sequence', 'lead', 'lead_email', 'created_at')
        read_only_fields = ('id', 'issue_sequence', 'created_at')

    def validate_key(self, value):
        return value.upper()  # 'eng' will automatically become 'ENG'

    def create(self, validated_data):
        request = self.context['request']
        validated_data['organization'] = request.tenant
        if 'lead' not in validated_data:
            validated_data['lead'] = request.user
        return super().create(validated_data)


class IssueSerializer(serializers.ModelSerializer):
    ticket_key = serializers.CharField(read_only=True)  # e.g., ENG-1
    assignee_email = serializers.EmailField(source='assignee.email', read_only=True)
    reporter_email = serializers.EmailField(source='reporter.email', read_only=True)

    class Meta:
        model = Issue
        fields = (
            'id', 'ticket_key', 'project', 'number', 'title', 'description',
            'status', 'priority', 'assignee', 'assignee_email',
            'reporter', 'reporter_email', 'created_at', 'updated_at'
        )
        read_only_fields = ('id', 'ticket_key', 'number', 'reporter', 'created_at', 'updated_at')

    def validate_project(self, project):
        # Verify that the project belongs to this company
        if project.organization != self.context['request'].tenant:
            raise serializers.ValidationError("Project is organization mein nahi mila.")
        return project

    def validate_assignee(self, assignee):
        # Verify that the person to whom the ticket is being assigned is a member of this company.
        if assignee and not Membership.objects.filter(user=assignee, organization=self.context['request'].tenant).exists():
            raise serializers.ValidationError("Assignee is organization ka member nahi hai.")
        return assignee

    def create(self, validated_data):
        request = self.context['request']
        return create_issue_safe(
            organization=request.tenant,
            project_id=validated_data['project'].id,
            reporter=request.user,
            title=validated_data['title'],
            description=validated_data.get('description', ''),
            priority=validated_data.get('priority', Issue.Priority.MEDIUM),
            assignee=validated_data.get('assignee')
        )
        
    def update(self, instance, validated_data):
        from .models import ActivityLog
        tracked_fields = ['status', 'priority', 'assignee', 'title']
        changes = {}

        for field in tracked_fields:
            if field in validated_data:
                old_val = getattr(instance, field)
                new_val = validated_data[field]
                if old_val != new_val:
                    changes[field] = [str(old_val) if old_val else None, str(new_val) if new_val else None]

        updated_issue = super().update(instance, validated_data)

        if changes:
            ActivityLog.objects.create(
                organization=instance.organization,
                issue=updated_issue,
                actor=self.context['request'].user,
                changes=changes
            )
        return updated_issue

