from django.contrib import admin

from .models import Owner


@admin.register(Owner)
class OwnerAdmin(admin.ModelAdmin):
    list_display = ("id", "full_name", "phone", "email", "user")
    search_fields = ("full_name", "phone", "email")
