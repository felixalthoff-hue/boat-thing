from django.urls import path

from . import views

# <int:...> takes a number from the address and passes it to the view
urlpatterns = [
    path("", views.home, name="home"),
    path("signup/", views.signup, name="signup"),
    path("boats/add/", views.boat_add, name="boat_add"),
    path("boats/<int:boat_id>/", views.boat_detail, name="boat_detail"),
    path("boats/<int:boat_id>/edit/", views.boat_edit, name="boat_edit"),
    path("boats/<int:boat_id>/delete/", views.boat_delete, name="boat_delete"),
    path("boats/<int:boat_id>/engines/add/", views.engine_add, name="engine_add"),
    path("boats/<int:boat_id>/trips/add/", views.trip_add, name="trip_add"),
    path("trips/<int:trip_id>/edit/", views.trip_edit, name="trip_edit"),
    path("trips/<int:trip_id>/delete/", views.trip_delete, name="trip_delete"),
    path("engines/<int:engine_id>/edit/", views.engine_edit, name="engine_edit"),
    path("engines/<int:engine_id>/delete/", views.engine_delete, name="engine_delete"),
]
