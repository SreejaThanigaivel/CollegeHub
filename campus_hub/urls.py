from django.urls import path
from . import views

urlpatterns = [
    path("", views.timetable_view, name="timetable"),
    path("quiz/", views.quiz_view, name="quiz"),
    path("free-rooms/", views.free_rooms_view, name="free_rooms"),
    path("uploads/", views.image_timetables_view, name="image_timetables"),
]
