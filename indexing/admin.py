from django.contrib import admin

from .models import Album, Face, Person, Photo


@admin.register(Album)
class AlbumAdmin(admin.ModelAdmin):
    list_display = ("name", "event_date", "published_date")


@admin.register(Photo)
class PhotoAdmin(admin.ModelAdmin):
    list_display = ("id", "album", "uploaded_by", "uploaded_at")
    list_select_related = ("album", "uploaded_by")


@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "user", "created_at")
    list_select_related = ("user",)


@admin.register(Face)
class FaceAdmin(admin.ModelAdmin):
    list_display = ("id", "photo", "person", "box_x", "box_y")
    list_select_related = ("photo", "photo__album", "person")
