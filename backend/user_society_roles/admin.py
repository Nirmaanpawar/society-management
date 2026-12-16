from django.contrib import admin
from .models import UserSocietyRole


@admin.register(UserSocietyRole)
class UserSocietyRoleAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "society",
        "role",
        "start_date",
        "end_date",
    )
    list_filter = ("role", "society", "start_date", "end_date")
    search_fields = ("user__username", "user__email", "society__name", "role")
