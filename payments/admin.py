# payments/admin.py

from django.contrib import admin
from .models import Payment, PlanOption, ProcessedWebhookEvent


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('user', 'plan', 'option', 'checkout_session_id', 'purchased_at')
    list_filter = ('plan', 'option', 'purchased_at')
    search_fields = ('user__username', 'user__email', 'checkout_session_id')
    list_select_related = ('user',)


@admin.register(PlanOption)
class PlanOptionAdmin(admin.ModelAdmin):
    list_display = ('category', 'code', 'name', 'base_days', 'extra_days')
    list_filter = ('category', 'code')


@admin.register(ProcessedWebhookEvent)
class ProcessedWebhookEventAdmin(admin.ModelAdmin):
    list_display = ('event_id', 'event_type', 'processed_at')
    list_filter = ('event_type', 'processed_at')
    search_fields = ('event_id', 'event_type')
    readonly_fields = ('event_id', 'event_type', 'processed_at')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
