from django.urls import path

from . import views

app_name = "indexing"

urlpatterns = [
    path("", views.index, name="index"),
    path("faces/", views.unlinked_faces, name="faces"),
    path("faces/<int:face_id>/crop/", views.face_crop, name="face_crop"),
    path("faces/person/<int:person_id>/", views.person_photos, name="person_photos"),
]
