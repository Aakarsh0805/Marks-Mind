from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model


class Command(BaseCommand):
    help = "Create the Marks-Mind admin user if it does not already exist."

    def handle(self, *args, **options):
        User = get_user_model()

        email = "aakarsh@gmail.com"
        name = "Aakarsh"
        password = "123456"

        user = User.objects.filter(email=email).first()

        if user:
            updated = False

            if user.role != "admin":
                user.role = "admin"
                updated = True

            if not user.is_staff:
                user.is_staff = True
                updated = True

            if not user.is_superuser:
                user.is_superuser = True
                updated = True

            if updated:
                user.save()
                self.stdout.write(
                    self.style.SUCCESS(
                        f"Existing user {email} has been updated as an admin."
                    )
                )
            else:
                self.stdout.write(
                    self.style.WARNING(
                        f"Admin user {email} already exists. No changes were needed."
                    )
                )

            return

        user = User.objects.create_superuser(
            email=email,
            password=password,
            name=name,
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"Admin user {email} was created successfully."
            )
        )