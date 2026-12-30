"""A view takes a web request and returns a page."""
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import redirect, render


@login_required  # visitors who aren't logged in are sent to the login page
def home(request):
    return render(request, "home.html")


def signup(request):
    # POST means the form was submitted; otherwise show an empty form
    form = UserCreationForm(request.POST or None)
    if form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("home")
    return render(request, "registration/signup.html", {"form": form})
