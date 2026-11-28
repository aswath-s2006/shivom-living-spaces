from django.contrib import admin
from .models import Contact, Enquiry, Facility, FoodMenu, Profile, Room


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = (
        "room_number",
        "room_type",
        "sharing_type",
        "price",
        "available_beds",
        "is_available",
    )

    search_fields = (
        "room_number",
        "room_type",
    )

    list_filter = (
        "room_type",
        "is_available",
    )


@admin.register(Facility)
class FacilityAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "is_active",
    )

    list_filter = (
        "is_active",
    )


@admin.register(FoodMenu)
class FoodMenuAdmin(admin.ModelAdmin):
    list_display = (
        "day",
        "meal_type",
        "items",
        "is_active",
    )

    list_filter = (
        "day",
        "meal_type",
        "is_active",
    )


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "email",
        "phone",
        "enquiry_type",
        "subject",
        "room_type",
        "move_in_date",
        "status",
        "created_at",
    )

    search_fields = (
        "name",
        "email",
        "phone",
        "subject",
    )

    list_filter = (
        "status",
        "enquiry_type",
        "room_type",
    )


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "subject", "created_at")
    search_fields = ("name", "email", "subject")
    list_filter = ("created_at",)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "image")
    search_fields = ("user__username", "user__first_name", "user__email")