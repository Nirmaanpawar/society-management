from django.db import migrations, models


def preserve_platform_admins(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    User.objects.filter(role="ADMIN").update(is_platform_admin=True)


def restore_admin_roles(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    User.objects.filter(is_platform_admin=True).update(role="ADMIN")


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="is_platform_admin",
            field=models.BooleanField(default=False),
        ),
        migrations.RunPython(preserve_platform_admins, restore_admin_roles),
        migrations.RemoveField(
            model_name="user",
            name="role",
        ),
    ]
