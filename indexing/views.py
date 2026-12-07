import io

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.translation import gettext as _
from PIL import Image

from indexing.models import Album, Face, Person, Photo
from indexing.tasks import index_photo


@login_required
def index(request):
    if not request.user.is_staff:
        raise PermissionDenied("You do not have permission to access this page.")

    albums = Album.objects.order_by("-event_date")

    if request.method == "POST":
        album_id = request.POST.get("album_id")
        album_name = request.POST.get("album_name", "").strip()
        event_date_str = request.POST.get("event_date")

        album = None

        if album_name and event_date_str:
            try:
                event_date = parse_datetime(event_date_str)
                if event_date is None:
                    raise ValueError(_("Invalid date format."))
                if timezone.is_naive(event_date):
                    event_date = timezone.make_aware(
                        event_date, timezone.get_current_timezone()
                    )
                album, created = Album.objects.get_or_create(
                    name=album_name, event_date=event_date
                )
            except ValueError as e:
                return render(
                    request,
                    "indexing/index.html",
                    {"albums": albums, "error": str(e)},
                )
        elif album_id:
            try:
                album = Album.objects.get(id=album_id)
            except Album.DoesNotExist:
                return render(
                    request,
                    "indexing/index.html",
                    {"albums": albums, "error": _("Selected album does not exist.")},
                )

        uploaded_files = request.FILES.getlist("photos")

        for uploaded_file in uploaded_files:
            photo_obj = Photo.objects.create(
                image=uploaded_file, album=album, uploaded_by=request.user
            )
            index_photo.apply_async(args=[photo_obj.id], queue="indexing")

        albums = Album.objects.order_by("-event_date")

        return render(
            request,
            "indexing/index.html",
            {
                "message": _("%(count)d photos uploaded and queued for indexing.")
                % {"count": len(uploaded_files)},
                "albums": albums,
            },
        )
    return render(request, "indexing/index.html", {"albums": albums})


@login_required
def unlinked_faces(request):
    if not request.user.is_staff:
        raise PermissionDenied("You do not have permission to access this page.")
    people = (
        Person.objects.filter(user__isnull=True, faces__isnull=False)
        .distinct()
        .annotate(photo_count=Count("faces__photo", distinct=True))
        .prefetch_related("faces")
        .order_by("-photo_count", "id")
    )
    people_cards = []
    for person in people:
        faces = list(person.faces.all())
        best_face = max(faces, key=lambda f: f.box_w * f.box_h)
        people_cards.append(
            {
                "person": person,
                "face_id": best_face.id,
                "photo_count": person.photo_count,
            }
        )

    return render(request, "indexing/faces.html", {"people": people_cards})


@login_required
def face_crop(request, face_id):
    if not request.user.is_staff:
        raise PermissionDenied("You do not have permission to access this page.")
    face = get_object_or_404(Face.objects.select_related("photo"), pk=face_id)
    with Image.open(face.photo.image.path) as img:
        img = img.convert("RGB")
        img_w, img_h = img.size
        cx = face.box_x + face.box_w / 2
        cy = face.box_y + face.box_h / 2
        half = int(max(face.box_w, face.box_h) * 0.7)

        left = max(0, int(cx - half))
        top = max(0, int(cy - half))
        right = min(img_w, int(cx + half))
        bottom = min(img_h, int(cy + half))

        cropped = img.crop((left, top, right, bottom)).resize(
            (256, 256), Image.Resampling.LANCZOS
        )

        buffer = io.BytesIO()
        cropped.save(buffer, format="JPEG", quality=85)

    response = HttpResponse(buffer.getvalue(), content_type="image/jpeg")
    response["Cache-Control"] = "private, max-age=3600"
    return response


@login_required
def person_photos(request, person_id):
    if not request.user.is_staff:
        raise PermissionDenied("You do not have permission to access this page.")
    person = get_object_or_404(
        Person.objects.prefetch_related("faces"), pk=person_id, user__isnull=True
    )
    photos = (
        Photo.objects.filter(faces__person=person)
        .select_related("album")
        .distinct()
        .order_by("-uploaded_at")
    )
    cover_face = max(person.faces.all(), key=lambda f: f.box_w * f.box_h, default=None)
    return render(
        request,
        "indexing/person_detail.html",
        {"person": person, "photos": photos, "cover_face": cover_face},
    )
