from django.contrib import admin, messages

from atlas.models import Cuisine, Dish, Recipe, Restaurant, Submission

admin.site.register([Dish, Recipe, Restaurant])


@admin.register(Cuisine)
class CuisineAdmin(admin.ModelAdmin):
    list_display = ['name', 'country']
    list_editable = ['country']


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ['name', 'kind', 'cuisine', 'status', 'created']
    list_filter = ['status', 'kind']
    search_fields = ['name', 'cuisine', 'dish']
    readonly_fields = ['kind', 'status', 'created', 'reviewed']
    actions = ['approve', 'reject']

    def has_add_permission(self, request):
        return False

    @admin.action(description='Approve and publish selected submissions', permissions=['change'])
    def approve(self, request, queryset):
        self._review(request, queryset, Submission.approve, 'approved')
        unset = Cuisine.objects.filter(country='').values_list('name', flat=True)
        if unset:
            self.message_user(
                request,
                f"Set a country under Cuisines so these can be filtered: {', '.join(unset)}.",
                messages.WARNING,
            )

    @admin.action(description='Reject selected submissions', permissions=['change'])
    def reject(self, request, queryset):
        self._review(request, queryset, Submission.reject, 'rejected')

    def _review(self, request, queryset, review, verb):
        pending = list(queryset.filter(status=Submission.Status.PENDING))
        for submission in pending:
            review(submission)
        self.message_user(request, f'{len(pending)} {verb}.')
        skipped = queryset.exclude(pk__in=[s.pk for s in pending]).count()
        if skipped:
            self.message_user(request, f'{skipped} already reviewed, so skipped.', messages.WARNING)
