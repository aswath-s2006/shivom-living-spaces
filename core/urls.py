from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('rooms/', views.rooms, name='rooms'),
    path('facilities/', views.facilities, name='facilities'),
    path('food/', views.food, name='food'),
    path('gallery/', views.gallery, name='gallery'),
    path('location/', views.location, name='location'),
    path('contact/', views.contact, name='contact'),
    path('enquire/', views.enquiry_submit, name='enquiry_submit'),
    path('signup/', views.signup, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('account/', views.account, name='account'),
    path('account/profile/remove/', views.remove_profile_image, name='remove_profile_image'),
    path('management/', views.management_dashboard, name='management_dashboard'),
    path('management/records/', views.room_list, name='management_records'),
    path('management/add/', views.room_create, name='room_add'),
    path('management/edit/<int:room_id>/', views.room_update, name='room_edit'),
    path('management/delete/<int:room_id>/', views.room_delete, name='room_delete'),
]
