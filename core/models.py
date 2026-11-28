from django.db import models
from django.contrib.auth.models import User


class Room(models.Model):
    room_number = models.CharField(max_length=20)
    room_type = models.CharField(max_length=100)
    sharing_type = models.CharField(max_length=50)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    total_beds = models.PositiveIntegerField()
    available_beds = models.PositiveIntegerField()
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="rooms/", blank=True, null=True)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.room_number} - {self.room_type}"


class Facility(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class FoodMenu(models.Model):
    day = models.CharField(max_length=20)
    meal_type = models.CharField(max_length=30)
    items = models.TextField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.day} - {self.meal_type}"


class Enquiry(models.Model):

    ENQUIRY_TYPE_CHOICES = [
        ("room_booking", "Room Availability / Booking"),
        ("general", "General Enquiry"),
        ("facilities", "Facilities and Amenities"),
        ("other", "Other"),
    ]

    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("New", "New"),
        ("Contacted", "Contacted"),
        ("Closed", "Closed"),
    ]

    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=15)
    enquiry_type = models.CharField(
        max_length=30,
        choices=ENQUIRY_TYPE_CHOICES,
        default="general",
    )
    room_type = models.CharField(max_length=100, blank=True, null=True)
    move_in_date = models.DateField(blank=True, null=True)
    subject = models.CharField(max_length=200, blank=True, null=True)
    message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Pending"
    )

    def __str__(self):
        return f"{self.name} - {self.get_enquiry_type_display()}"


class Contact(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=10)
    subject = models.CharField(max_length=200)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} - {self.subject}"


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    image = models.ImageField(upload_to="profile_images/", blank=True, null=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"