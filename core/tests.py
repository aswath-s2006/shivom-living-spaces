from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image
from io import BytesIO
from tempfile import TemporaryDirectory

from .models import Contact, Enquiry, Profile, Room


class AuthenticationTests(TestCase):
    def setUp(self):
        self.signup_data = {
            "first_name": "Test Resident",
            "username": "testresident",
            "email": "resident@example.com",
            "password1": "A-strong-test-password-482!",
            "password2": "A-strong-test-password-482!",
        }

    def test_signup_creates_non_staff_user_with_hashed_password(self):
        response = self.client.post(
            reverse("signup"),
            {
                **self.signup_data,
                "is_staff": "on",
                "is_superuser": "on",
            },
        )

        self.assertRedirects(response, reverse("login"))
        user = User.objects.get(username="testresident")
        self.assertEqual(user.first_name, "Test Resident")
        self.assertEqual(user.email, "resident@example.com")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertNotEqual(user.password, self.signup_data["password1"])
        self.assertTrue(user.check_password(self.signup_data["password1"]))

    def test_signup_rejects_mismatched_passwords_and_duplicate_username(self):
        response = self.client.post(
            reverse("signup"),
            {
                **self.signup_data,
                "password1": "short",
                "password2": "short",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="testresident").exists())

        response = self.client.post(
            reverse("signup"),
            {**self.signup_data, "password2": "Different-password-321!"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="testresident").exists())

        User.objects.create_user(
            username="testresident",
            password=self.signup_data["password1"],
        )
        response = self.client.post(reverse("signup"), self.signup_data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already exists")

    def test_login_rejects_invalid_credentials_and_logout_requires_post(self):
        User.objects.create_user(
            username="testresident",
            password=self.signup_data["password1"],
        )
        response = self.client.post(
            reverse("login"),
            {"username": "testresident", "password": "incorrect"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Invalid username or password.")
        self.assertFalse(response.wsgi_request.user.is_authenticated)

        login_response = self.client.post(
            reverse("login"),
            {
                "username": "testresident",
                "password": self.signup_data["password1"],
            },
        )
        self.assertRedirects(login_response, reverse("home"))
        self.assertTrue(
            self.client.get(reverse("account")).wsgi_request.user.is_authenticated
        )
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("home"))
        self.assertFalse(
            self.client.get(reverse("account")).wsgi_request.user.is_authenticated
        )


class RoomManagementTests(TestCase):
    def setUp(self):
        self.staff_user = User.objects.create_user(
            username="roommanager",
            password="A-strong-test-password-482!",
            is_staff=True,
        )
        self.client.force_login(self.staff_user)
        self.room_data = {
            "room_number": "A-101",
            "room_type": "Deluxe",
            "sharing_type": "Double",
            "price": "12000.00",
            "total_beds": "2",
            "available_beds": "1",
            "description": "Bright room near the common area.",
            "is_available": "on",
        }

    def test_room_create_list_update_and_post_delete(self):
        response = self.client.post(reverse("room_add"), self.room_data)
        self.assertRedirects(response, reverse("management_records"))
        room = Room.objects.get(room_number="A-101")

        response = self.client.get(reverse("management_records"))
        self.assertContains(response, "A-101")
        self.assertContains(response, "Deluxe")

        updated_data = {**self.room_data, "room_type": "Premium"}
        response = self.client.post(
            reverse("room_edit", args=[room.pk]),
            updated_data,
        )
        self.assertRedirects(response, reverse("management_records"))
        room.refresh_from_db()
        self.assertEqual(room.room_type, "Premium")

        response = self.client.get(reverse("room_delete", args=[room.pk]))
        self.assertContains(response, "Are you sure")
        self.assertTrue(Room.objects.filter(pk=room.pk).exists())

        response = self.client.post(reverse("room_delete", args=[room.pk]))
        self.assertRedirects(response, reverse("management_records"))
        self.assertFalse(Room.objects.filter(pk=room.pk).exists())

    def test_room_form_validates_available_beds(self):
        invalid_data = {**self.room_data, "available_beds": "3"}
        response = self.client.post(reverse("room_add"), invalid_data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Available beds cannot exceed")
        self.assertFalse(Room.objects.exists())

    def test_non_staff_cannot_view_or_change_room_records(self):
        self.client.logout()
        ordinary_user = User.objects.create_user(
            username="resident",
            password="A-strong-test-password-482!",
        )
        self.client.force_login(ordinary_user)

        response = self.client.get(reverse("management_dashboard"))
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('management_dashboard')}",
            fetch_redirect_response=False,
        )
        response = self.client.post(reverse("room_add"), self.room_data)
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('room_add')}",
            fetch_redirect_response=False,
        )
        self.assertFalse(Room.objects.exists())

    def test_account_and_management_are_protected_after_logout(self):
        self.client.post(reverse("logout"))
        for url_name in ("account", "management_dashboard", "management_records"):
            with self.subTest(url_name=url_name):
                response = self.client.get(reverse(url_name))
                self.assertEqual(response.status_code, 302)


class ExistingSiteTests(TestCase):
    def test_existing_pages_and_enquiry_submission(self):
        for url_name in (
            "home",
            "about",
            "rooms",
            "facilities",
            "food",
            "gallery",
            "location",
            "contact",
        ):
            with self.subTest(url_name=url_name):
                self.assertEqual(
                    self.client.get(reverse(url_name)).status_code,
                    200,
                )

        response = self.client.post(
            reverse("enquiry_submit"),
            {
                "name": "Test Visitor",
                "email": "visitor@example.com",
                "phone": "9876543210",
                "room_type": "single",
                "move_in_date": (date.today() + timedelta(days=1)).isoformat(),
                "message": "Please share details.",
            },
        )
        self.assertRedirects(response, reverse("contact"))
        self.assertEqual(Enquiry.objects.count(), 1)

    def test_homepage_food_and_location_use_the_confirmed_assets_and_address(self):
        address = (
            "Shivom Living Spaces, Sangam Building, 194, Nelagadaranahalli Main Rd, "
            "opposite to Christ college Campus Road, Block II, HMT Layout, "
            "Bengaluru, Karnataka 560073, India."
        )

        homepage = self.client.get(reverse("home"))
        self.assertContains(homepage, "17,000")
        self.assertContains(homepage, "14,000")
        self.assertNotContains(homepage, "XX,XXX")
        self.assertNotContains(homepage, "Rent TBD")
        for image in (
            "core/images/facilities/Single-sharing.png",
            "core/images/facilities/Double-Sharing.png",
            "core/images/facilities/Triple-Sharing.png",
            "core/images/food/Breakfast.png",
            "core/images/food/Lunch.png",
            "core/images/food/Snacks.png",
            "core/images/food/Dinner.png",
        ):
            with self.subTest(image=image):
                self.assertContains(homepage, f"/static/{image}")
        self.assertContains(homepage, address)
        self.assertContains(homepage, "output=embed")
        self.assertContains(homepage, "maps/dir/")
        self.assertContains(homepage, "View Larger Map")

        food_page = self.client.get(reverse("food"))
        self.assertNotContains(food_page, "menu placeholder")
        for image in (
            "core/images/food/Breakfast.png",
            "core/images/food/Lunch.png",
            "core/images/food/Snacks.png",
            "core/images/food/Dinner.png",
        ):
            with self.subTest(food_image=image):
                self.assertContains(food_page, f"/static/{image}")

        location_page = self.client.get(reverse("location"))
        self.assertContains(location_page, address)
        self.assertContains(location_page, "class=\"location-map-frame\"")
        self.assertContains(location_page, "View Larger Map")
        self.assertContains(location_page, "maps/dir/")

    def test_gallery_uses_six_distinct_photos_without_placeholder_copy(self):
        response = self.client.get(reverse("gallery"))
        for image in (
            "core/images/gallery/exterior.jpeg",
            "core/images/gallery/rooms.avif",
            "core/images/gallery/kitchen-dining.webp",
            "core/images/gallery/gym.jpg",
            "core/images/gallery/gaming.jpg",
            "core/images/gallery/common-laundry.webp",
        ):
            with self.subTest(image=image):
                self.assertContains(response, f"/static/{image}")
        self.assertContains(response, 'class="gallery-grid"')
        self.assertNotContains(response, "placeholder")
        self.assertNotContains(response, "Real photograph to be added")

    def test_triple_room_price_uses_database_or_contact_fallback(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Contact for pricing")

        Room.objects.create(
            room_number="T-101",
            room_type="Triple Sharing",
            sharing_type="Triple",
            price="12500.00",
            total_beds=3,
            available_beds=2,
            is_available=True,
        )
        response = self.client.get(reverse("home"))
        self.assertContains(response, "From")
        self.assertContains(response, "12,500")
        self.assertNotContains(response, "Contact for pricing")

        room_list = self.client.get(reverse("rooms"))
        self.assertContains(
            room_list,
            "/static/core/images/facilities/Triple-Sharing.png",
        )


class NavbarUITests(TestCase):
    def test_logged_out_navigation_shows_login_and_signup(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Login")
        self.assertContains(response, "Signup")
        self.assertContains(response, "/static/core/images/logo/shivom_logo.svg")
        self.assertNotContains(response, "account-dropdown")
        self.assertNotContains(response, "Logout")
        self.assertContains(response, "pg-hero-bedroom.jpg")

    def test_staff_and_non_staff_navigation_states(self):
        ordinary_user = User.objects.create_user(
            username="ordinaryresident",
            password="A-strong-test-password-482!",
        )
        self.client.force_login(ordinary_user)
        response = self.client.get(reverse("home"))
        self.assertContains(response, "account-dropdown")
        self.assertContains(response, "My Account")
        self.assertContains(response, "Logout")
        self.assertNotContains(response, "Room Management")
        self.assertNotContains(response, ">Management<")

        staff_user = User.objects.create_user(
            username="staffresident",
            password="A-strong-test-password-482!",
            is_staff=True,
        )
        self.client.force_login(staff_user)
        response = self.client.get(reverse("home"))
        self.assertContains(response, "account-dropdown")
        self.assertContains(response, "My Account")
        self.assertContains(response, "Room Management")
        self.assertContains(response, "Logout")


class PaginationTests(TestCase):
    def setUp(self):
        for index in range(17):
            Room.objects.create(
                room_number=f"A-{index + 1:03}",
                room_type="Deluxe",
                sharing_type="Double",
                price="12000.00",
                total_beds=2,
                available_beds=1,
                is_available=True,
            )

    def test_public_rooms_page_has_six_records_and_safe_pages(self):
        response = self.client.get(reverse("rooms"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["rooms"]), 6)
        self.assertEqual(response.context["page_obj"].number, 1)
        self.assertEqual(response.context["page_obj"].paginator.num_pages, 3)

        response = self.client.get(reverse("rooms"), {"page": "999"})
        self.assertEqual(response.context["page_obj"].number, 3)

        response = self.client.get(reverse("rooms"), {"page": "invalid"})
        self.assertEqual(response.context["page_obj"].number, 1)

    def test_management_page_has_ten_records_and_preserves_staff_crud(self):
        staff_user = User.objects.create_user(
            username="paginationmanager",
            password="A-strong-test-password-482!",
            is_staff=True,
        )
        self.client.force_login(staff_user)

        response = self.client.get(reverse("management_records"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["rooms"]), 10)
        self.assertEqual(response.context["page_obj"].paginator.num_pages, 2)

        response = self.client.get(reverse("room_add"))
        self.assertEqual(response.status_code, 200)

        response = self.client.get(reverse("room_edit", args=[1]))
        self.assertEqual(response.status_code, 200)


class ContactAndProfileTests(TestCase):
    def test_contact_form_submission_and_validation(self):
        response = self.client.post(
            reverse("contact"),
            {
                "name": "Test Visitor",
                "email": "visitor@example.com",
                "phone": "9876543210",
                "enquiry_type": "general",
                "subject": "Room availability",
                "message": "Please send room availability details.",
            },
        )
        self.assertRedirects(response, reverse("contact"))
        self.assertEqual(Contact.objects.count(), 0)
        self.assertEqual(Enquiry.objects.count(), 1)
        enquiry = Enquiry.objects.get()
        self.assertEqual(enquiry.enquiry_type, "general")
        self.assertEqual(enquiry.subject, "Room availability")
        self.assertIsNone(enquiry.room_type)
        self.assertIsNone(enquiry.move_in_date)
        self.assertEqual(enquiry.status, "Pending")

        response = self.client.post(
            reverse("contact"),
            {
                "name": "A",
                "email": "invalid",
                "phone": "1234567890",
                "enquiry_type": "general",
                "subject": "",
                "message": "Message for testing.",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Enquiry.objects.count(), 1)
        self.assertContains(response, "Name must be at least 3 characters")
        self.assertContains(response, "Enter a valid email address")
        self.assertEqual(response.context["form"]["name"].value(), "A")
        self.assertEqual(response.context["form"]["phone"].value(), "1234567890")

    def test_room_enquiry_requires_conditional_fields_and_saves_booking(self):
        incomplete = self.client.post(
            reverse("contact"),
            {
                "name": "Test Visitor",
                "email": "visitor@example.com",
                "phone": "9876543210",
                "enquiry_type": "room_booking",
                "room_type": "",
                "move_in_date": "",
                "message": "I would like to know about rooms.",
            },
        )
        self.assertEqual(incomplete.status_code, 200)
        self.assertContains(incomplete, "Select your preferred room type")
        self.assertContains(incomplete, "Expected move-in date is required")
        self.assertEqual(Enquiry.objects.count(), 0)

        response = self.client.post(
            reverse("contact"),
            {
                "name": "Test Visitor",
                "email": "visitor@example.com",
                "phone": "9876543210",
                "enquiry_type": "room_booking",
                "room_type": "triple",
                "move_in_date": (date.today() + timedelta(days=1)).isoformat(),
                "message": "Please share triple room availability.",
            },
        )
        self.assertRedirects(response, reverse("contact"))
        enquiry = Enquiry.objects.get()
        self.assertEqual(enquiry.enquiry_type, "room_booking")
        self.assertEqual(enquiry.room_type, "triple")
        self.assertIsNotNone(enquiry.move_in_date)
        self.assertIsNone(enquiry.subject)
        self.assertEqual(enquiry.status, "Pending")

    def test_unified_form_reports_missing_message_and_invalid_indian_phone(self):
        response = self.client.post(
            reverse("contact"),
            {
                "name": "Test Visitor",
                "email": "visitor@example.com",
                "phone": "1234567890",
                "enquiry_type": "facilities",
                "subject": "Facilities",
                "message": "   ",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Enter a valid 10-digit Indian mobile number")
        self.assertContains(response, "Message cannot be empty")
        self.assertEqual(Enquiry.objects.count(), 0)

    def test_unified_form_requires_name_email_and_phone(self):
        response = self.client.post(
            reverse("contact"),
            {
                "enquiry_type": "general",
                "message": "Please contact me.",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Full name is required")
        self.assertContains(response, "Email address is required")
        self.assertContains(response, "Phone number is required")
        self.assertEqual(Enquiry.objects.count(), 0)

    def test_contact_page_has_one_form_and_prefills_room_requests(self):
        response = self.client.get(reverse("contact"), {"room": "triple-sharing-room"})
        self.assertEqual(response.content.decode().count("<form"), 1)

        homepage = self.client.get(reverse("home"))
        for room_type in ("single", "double", "triple"):
            with self.subTest(room_type=room_type):
                self.assertContains(
                    homepage,
                    f'href="/contact/?room={room_type}#enquirySection"',
                )
                response = self.client.get(
                    reverse("contact"),
                    {"room": f"{room_type}-sharing"},
                )
                self.assertEqual(
                    response.context["form"]["enquiry_type"].value(),
                    "room_booking",
                )
                self.assertEqual(
                    response.context["form"]["room_type"].value(),
                    room_type,
                )

    def test_unified_enquiries_remain_available_in_django_admin(self):
        Enquiry.objects.create(
            name="Admin Visitor",
            email="adminvisitor@example.com",
            phone="9876543210",
            enquiry_type="general",
            subject="Admin visibility",
            message="Please confirm this appears in admin.",
        )
        admin_user = User.objects.create_superuser(
            username="enquirysuperuser",
            email="admin@example.com",
            password="A-strong-test-password-482!",
        )
        self.client.force_login(admin_user)

        response = self.client.get(reverse("admin:core_enquiry_changelist"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Pending")
        self.assertContains(response, "General Enquiry")

    def test_profile_upload_remove_and_account_protection(self):
        user = User.objects.create_user(
            username="profileuser",
            password="A-strong-test-password-482!",
        )
        self.client.logout()
        response = self.client.get(reverse("account"))
        self.assertEqual(response.status_code, 302)

        self.client.force_login(user)
        with TemporaryDirectory() as media_directory:
            with override_settings(MEDIA_ROOT=media_directory):
                gif_bytes = BytesIO()
                Image.new("RGB", (20, 20), "red").save(gif_bytes, format="GIF")
                invalid_upload = SimpleUploadedFile(
                    "avatar.gif",
                    gif_bytes.getvalue(),
                    content_type="image/gif",
                )
                response = self.client.post(
                    reverse("account"),
                    {"image": invalid_upload},
                )
                self.assertEqual(response.status_code, 200)
                self.assertContains(
                    response,
                    "Only JPG, JPEG, and PNG images are allowed.",
                )

                image_bytes = BytesIO()
                Image.new("RGB", (20, 20), "green").save(image_bytes, format="PNG")
                upload = SimpleUploadedFile(
                    "avatar.png",
                    image_bytes.getvalue(),
                    content_type="image/png",
                )
                response = self.client.post(
                    reverse("account"),
                    {"image": upload},
                )
                self.assertRedirects(response, reverse("account"))

                profile = Profile.objects.get(user=user)
                self.assertTrue(profile.image)
                first_image_name = profile.image.name

                response = self.client.get(reverse("account"))
                self.assertContains(response, profile.image.url)
                self.assertNotContains(response, 'type="checkbox"')
                self.assertNotContains(response, ">Clear<")
                self.assertEqual(
                    response.content.decode().count("Remove Profile Image"),
                    1,
                )

                replacement_bytes = BytesIO()
                Image.new("RGB", (24, 24), "blue").save(
                    replacement_bytes,
                    format="PNG",
                )
                replacement = SimpleUploadedFile(
                    "replacement.png",
                    replacement_bytes.getvalue(),
                    content_type="image/png",
                )
                response = self.client.post(
                    reverse("account"),
                    {"image": replacement},
                    follow=True,
                )
                self.assertContains(response, "Profile image updated successfully.")
                profile.refresh_from_db()
                self.assertNotEqual(profile.image.name, first_image_name)
                self.assertFalse(
                    Profile.objects.exclude(pk=profile.pk)
                    .filter(image=first_image_name)
                    .exists(),
                    "Another profile still references the old image.",
                )
                self.assertFalse(
                    profile.image.storage.exists(first_image_name),
                )
                replacement_name = profile.image.name
                self.assertTrue(profile.image.storage.exists(replacement_name))

                response = self.client.post(reverse("remove_profile_image"))
                self.assertRedirects(response, reverse("account"))
                profile.refresh_from_db()
                self.assertFalse(profile.image)
                self.assertFalse(profile.image.storage.exists(replacement_name))

                response = self.client.get(reverse("account"))
                self.assertContains(response, "core/images/default-profile.svg")
                self.assertContains(response, "My Account | Shivom Living Spaces")
                user.refresh_from_db()
                self.assertEqual(user.username, "profileuser")

    def test_removing_profile_image_keeps_files_referenced_by_other_users(self):
        user = User.objects.create_user(
            username="sharedimageowner",
            password="A-strong-test-password-482!",
        )
        other_user = User.objects.create_user(
            username="otherimageowner",
            password="A-strong-test-password-482!",
        )

        with TemporaryDirectory() as media_directory:
            with override_settings(MEDIA_ROOT=media_directory):
                image_bytes = BytesIO()
                Image.new("RGB", (20, 20), "purple").save(
                    image_bytes,
                    format="PNG",
                )
                image_upload = SimpleUploadedFile(
                    "shared.png",
                    image_bytes.getvalue(),
                    content_type="image/png",
                )
                first_profile = Profile.objects.get(user=user)
                first_profile.image.save(image_upload.name, image_upload)
                shared_name = first_profile.image.name
                other_profile = Profile.objects.get(user=other_user)
                other_profile.image = shared_name
                other_profile.save(update_fields=["image"])
                self.client.force_login(user)

                response = self.client.post(reverse("remove_profile_image"))
                self.assertRedirects(response, reverse("account"))
                first_profile.refresh_from_db()
                other_profile.refresh_from_db()
                self.assertFalse(first_profile.image)
                self.assertEqual(other_profile.image.name, shared_name)
                self.assertTrue(other_profile.image.storage.exists(shared_name))
