from django import forms
import datetime
import os
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Contact, Enquiry, Profile, Room


class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = (
            "room_number",
            "room_type",
            "sharing_type",
            "price",
            "total_beds",
            "available_beds",
            "description",
            "image",
            "is_available",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if not isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs["class"] = "form-control"

    def clean(self):
        cleaned_data = super().clean()
        total_beds = cleaned_data.get("total_beds")
        available_beds = cleaned_data.get("available_beds")

        if (
            total_beds is not None
            and available_beds is not None
            and available_beds > total_beds
        ):
            self.add_error(
                "available_beds",
                "Available beds cannot exceed the total number of beds.",
            )

        return cleaned_data


class SignupForm(UserCreationForm):
    first_name = forms.CharField(
        label="Full name",
        max_length=150,
        widget=forms.TextInput(attrs={"autocomplete": "name"}),
    )
    email = forms.EmailField(widget=forms.EmailInput(attrs={"autocomplete": "email"}))

    class Meta:
        model = User
        fields = ("first_name", "username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.order_fields(
            ("first_name", "username", "email", "password1", "password2")
        )
        for field in self.fields.values():
            if not isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs["class"] = "form-control"

    def clean_first_name(self):
        return self.cleaned_data["first_name"].strip()

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data["first_name"].strip()
        user.email = self.cleaned_data["email"]
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    username = forms.CharField(
        widget=forms.TextInput(attrs={"class": "form-control", "autocomplete": "username"})
    )
    password = forms.CharField(
        strip=False,
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "autocomplete": "current-password"}
        ),
    )


class EnquiryForm(forms.ModelForm):
    name = forms.CharField(
        max_length=100,
        error_messages={"required": "Full name is required."},
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Your full name",
                "autocomplete": "name",
            }
        ),
    )
    email = forms.EmailField(
        error_messages={
            "required": "Email address is required.",
            "invalid": "Enter a valid email address.",
        },
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "placeholder": "you@example.com",
                "autocomplete": "email",
            }
        ),
    )
    phone = forms.CharField(
        max_length=15,
        error_messages={"required": "Phone number is required."},
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "10-digit mobile number",
                "maxlength": "10",
                "inputmode": "numeric",
                "autocomplete": "tel",
            }
        ),
    )
    enquiry_type = forms.ChoiceField(
        choices=[("", "Choose an enquiry type")] + Enquiry.ENQUIRY_TYPE_CHOICES,
        label="Enquiry Type",
        error_messages={
            "required": "Select an enquiry type.",
            "invalid_choice": "Select a valid enquiry type.",
        },
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    room_type = forms.ChoiceField(
        choices=[
            ("", "Select a room type"),
            ("single", "Single Sharing"),
            ("double", "Double Sharing"),
            ("triple", "Triple Sharing"),
        ],
        required=False,
        label="Preferred Room Type",
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    subject = forms.CharField(
        max_length=200,
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "What is your enquiry about?",
            }
        ),
    )
    message = forms.CharField(
        required=True,
        error_messages={"required": "Message cannot be empty."},
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": "Tell us how we can help.",
            }
        ),
    )

    class Meta:
        model = Enquiry
        fields = (
            "name",
            "email",
            "phone",
            "enquiry_type",
            "room_type",
            "move_in_date",
            "subject",
            "message",
        )
        widgets = {
            "move_in_date": forms.DateInput(
                attrs={
                    "class": "form-control",
                    "id": "id_move_in_date",
                    "type": "date",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")

    def clean_name(self):
        name = self.cleaned_data.get("name", "").strip()
        if len(name) < 3:
            raise forms.ValidationError("Name must be at least 3 characters long.")
        return name

    def clean_phone(self):
        phone = "".join(self.cleaned_data.get("phone", "").split())
        if not (
            phone.isdigit()
            and len(phone) == 10
            and phone[0] in "6789"
        ):
            raise forms.ValidationError(
                "Enter a valid 10-digit Indian mobile number starting with 6-9."
            )
        return phone

    def clean_move_in_date(self):
        move_in_date = self.cleaned_data.get("move_in_date")
        if move_in_date and move_in_date < datetime.date.today():
            raise forms.ValidationError("Move-in date cannot be in the past.")
        return move_in_date

    def clean_subject(self):
        subject = self.cleaned_data.get("subject", "").strip()
        return subject or None

    def clean_message(self):
        message = self.cleaned_data.get("message", "").strip()
        if not message:
            raise forms.ValidationError("Message cannot be empty.")
        return message

    def clean(self):
        cleaned_data = super().clean()
        enquiry_type = cleaned_data.get("enquiry_type")

        if enquiry_type == "room_booking":
            if not cleaned_data.get("room_type"):
                self.add_error("room_type", "Select your preferred room type.")
            if not cleaned_data.get("move_in_date"):
                self.add_error("move_in_date", "Expected move-in date is required.")
            cleaned_data["subject"] = None
        elif enquiry_type:
            cleaned_data["room_type"] = None
            cleaned_data["move_in_date"] = None

        return cleaned_data


class ContactForm(forms.ModelForm):
    class Meta:
        model = Contact
        fields = ("name", "email", "phone", "subject", "message")
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Aswath S", "autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"class": "form-control", "placeholder": "you@example.com", "autocomplete": "email"}),
            "phone": forms.TextInput(attrs={"class": "form-control", "placeholder": "9876543210", "maxlength": "10", "autocomplete": "tel"}),
            "subject": forms.TextInput(attrs={"class": "form-control", "placeholder": "How can we help?"}),
            "message": forms.Textarea(attrs={"class": "form-control", "rows": 5, "placeholder": "Write your message here..."}),
        }

    def clean_name(self):
        name = self.cleaned_data.get("name", "").strip()
        if len(name) < 3:
            raise forms.ValidationError("Name must be at least 3 characters long.")
        return name

    def clean_phone(self):
        phone = self.cleaned_data.get("phone", "").strip()
        if not (phone.isdigit() and len(phone) == 10):
            raise forms.ValidationError("Phone number must contain exactly 10 digits.")
        return phone

    def clean_subject(self):
        subject = self.cleaned_data.get("subject", "").strip()
        if not subject:
            raise forms.ValidationError("Subject cannot be empty.")
        return subject

    def clean_message(self):
        message = self.cleaned_data.get("message", "").strip()
        if len(message) < 10:
            raise forms.ValidationError("Message must be at least 10 characters long.")
        return message


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ("image",)
        widgets = {
            "image": forms.FileInput(
                attrs={
                    "class": "form-control profile-file-input",
                    "accept": ".jpg,.jpeg,.png,image/jpeg,image/png",
                }
            ),
        }

    def clean_image(self):
        image = self.cleaned_data.get("image")
        if not image:
            return image

        extension = os.path.splitext(image.name)[1].lower()
        if extension not in (".jpg", ".jpeg", ".png"):
            raise forms.ValidationError("Only JPG, JPEG, and PNG images are allowed.")
        if image.size > 5 * 1024 * 1024:
            raise forms.ValidationError("The profile image must not exceed 5 MB.")
        return image