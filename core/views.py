import logging

from django.contrib.auth import authenticate, login, logout
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import SuspiciousFileOperation
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods, require_POST

from .forms import EnquiryForm, LoginForm, ProfileForm, RoomForm, SignupForm
from .models import Enquiry, Profile, Room

logger = logging.getLogger(__name__)


def home(request):
    """
    Home page for Shivom Living Spaces.
    """

    triple_room_price = Room.objects.filter(
        is_available=True,
        sharing_type__icontains="triple",
        price__gt=0,
    ).order_by("price").values_list("price", flat=True).first()

    context = {
        "page_title": "Home",
        "triple_room_price": (
            f"{triple_room_price:,.0f}" if triple_room_price is not None else None
        ),
    }

    return render(
        request,
        "core/home.html",
        context
    )


def about(request):
    """
    About Shivom Living Spaces page.
    """

    return render(
        request,
        "core/about.html",
        {
            "page_title": "About"
        }
    )


def rooms(request):
    """Display available room records with six rooms per page."""
    room_queryset = Room.objects.filter(is_available=True).order_by(
        "room_number"
    )
    paginator = Paginator(room_queryset, 6)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "core/rooms.html",
        {
            "page_obj": page_obj,
            "rooms": page_obj.object_list,
            "page_title": "Rooms"
        }
    )


def facilities(request):
    """
    Facilities page.
    """

    return render(
        request,
        "core/facilities.html",
        {
            "page_title": "Facilities"
        }
    )


def food(request):
    """
    Food menu page.
    """

    return render(
        request,
        "core/food.html",
        {
            "page_title": "Food Menu"
        }
    )


def gallery(request):
    """
    Gallery page.
    """

    return render(
        request,
        "core/gallery.html",
        {
            "page_title": "Gallery"
        }
    )


def location(request):
    """
    Location page.
    """

    return render(
        request,
        "core/location.html",
        {
            "page_title": "Location"
        }
    )


def _contact_form_initial(request):
    initial = {"enquiry_type": "general"}
    room = request.GET.get("room", "").strip().lower()

    for room_type in ("single", "double", "triple"):
        if room == room_type or room.startswith(f"{room_type}-"):
            initial.update(
                {
                    "enquiry_type": "room_booking",
                    "room_type": room_type,
                }
            )
            return initial

    requested_type = request.GET.get("type", "").strip().lower()
    if requested_type == "room":
        requested_type = "room_booking"
    if requested_type in dict(Enquiry.ENQUIRY_TYPE_CHOICES):
        initial["enquiry_type"] = requested_type

    return initial


def _handle_enquiry_form(request, form):
    if form.is_valid():
        enquiry = form.save()
        messages.success(
            request,
            f"Thank you, {enquiry.name}. Your enquiry has been received. "
            "The Shivom Living Spaces team will contact you shortly.",
        )
        return redirect("contact")

    return render(
        request,
        "core/contact.html",
        {
            "form": form,
            "page_title": "Contact",
        },
    )


def contact(request):
    """Display and process the unified contact and room enquiry form."""
    if request.method == "POST":
        form = EnquiryForm(request.POST)
        return _handle_enquiry_form(request, form)

    form = EnquiryForm(initial=_contact_form_initial(request))
    return render(
        request,
        "core/contact.html",
        {
            "form": form,
            "page_title": "Contact",
        },
    )


def enquiry_submit(request):
    """Keep the original submission URL working for existing integrations."""
    if request.method != "POST":
        return redirect("contact")

    post_data = request.POST.copy()
    if not post_data.get("enquiry_type") and post_data.get("room_type"):
        post_data["enquiry_type"] = "room_booking"
    return _handle_enquiry_form(request, EnquiryForm(post_data))


def signup(request):
    if request.user.is_authenticated:
        return redirect("account")

    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(
            request,
            "Your account has been created. You can now log in.",
        )
        return redirect("login")

    return render(request, "core/signup.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("account")

    form = LoginForm(request.POST or None)
    next_url = request.POST.get("next") or request.GET.get("next", "")
    if request.method == "POST" and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data["username"],
            password=form.cleaned_data["password"],
        )
        if user is None:
            form.add_error(None, "Invalid username or password.")
        else:
            login(request, user)
            if url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect("home")

    return render(
        request,
        "core/login.html",
        {"form": form, "next_url": next_url},
    )


@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect("home")


@login_required(login_url="login")
def account(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        old_image_name = profile.image.name if profile.image else None
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            if not request.FILES.get("image"):
                form.add_error("image", "Choose an image file to upload.")
            else:
                updated_profile = form.save()
                old_image_removed = (
                    not old_image_name
                    or old_image_name == updated_profile.image.name
                    or _delete_unreferenced_profile_image(profile, old_image_name)
                )
                if old_image_removed:
                    messages.success(
                        request,
                        "Profile image updated successfully.",
                    )
                else:
                    messages.error(
                        request,
                        "Profile image updated, but the previous file could not be deleted.",
                    )
                return redirect("account")
    else:
        form = ProfileForm(instance=profile)

    return render(
        request,
        "core/account.html",
        {"profile": profile, "profile_form": form},
    )


def _delete_unreferenced_profile_image(profile, image_name):
    if not image_name:
        return True
    if Profile.objects.exclude(pk=profile.pk).filter(image=image_name).exists():
        return True

    try:
        storage = Profile._meta.get_field("image").storage
        storage.delete(image_name)
        if storage.exists(image_name):
            logger.error("Profile image still exists after cleanup: %s", image_name)
            return False
    except (OSError, SuspiciousFileOperation, ValueError):
        logger.exception("Could not delete old profile image %s", image_name)
        return False
    return True


@login_required(login_url="login")
@require_POST
def remove_profile_image(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    if not profile.image:
        messages.info(request, "No profile image is set; the default avatar is displayed.")
        return redirect("account")

    image_name = profile.image.name
    profile.image = None
    profile.save(update_fields=["image"])

    if _delete_unreferenced_profile_image(profile, image_name):
        messages.success(
            request,
            "Profile image removed. The default avatar is now displayed.",
        )
    else:
        messages.error(
            request,
            "Profile image removed from your account, but the old file could not be deleted.",
        )
    return redirect("account")


@staff_member_required(login_url="login")
def management_dashboard(request):
    return render(
        request,
        "core/management_dashboard.html",
        {"room_count": Room.objects.count()},
    )


@staff_member_required(login_url="login")
def room_list(request):
    room_queryset = Room.objects.all().order_by("room_number")
    paginator = Paginator(room_queryset, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "core/room_list.html",
        {
            "page_obj": page_obj,
            "rooms": page_obj.object_list,
        },
    )


@staff_member_required(login_url="login")
@require_http_methods(["GET", "POST"])
def room_create(request):
    form = RoomForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Room added successfully.")
        return redirect("management_records")

    return render(
        request,
        "core/room_form.html",
        {"form": form, "page_title": "Add Room", "submit_label": "Add Room"},
    )


@staff_member_required(login_url="login")
@require_http_methods(["GET", "POST"])
def room_update(request, room_id):
    room = get_object_or_404(Room, pk=room_id)
    form = RoomForm(request.POST or None, request.FILES or None, instance=room)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Room updated successfully.")
        return redirect("management_records")

    return render(
        request,
        "core/room_form.html",
        {"form": form, "page_title": "Edit Room", "submit_label": "Save Changes"},
    )


@staff_member_required(login_url="login")
@require_http_methods(["GET", "POST"])
def room_delete(request, room_id):
    room = get_object_or_404(Room, pk=room_id)
    if request.method == "POST":
        room.delete()
        messages.success(request, "Room deleted successfully.")
        return redirect("management_records")

    return render(request, "core/room_confirm_delete.html", {"room": room})