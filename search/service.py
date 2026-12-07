import cv2
import numpy as np

from indexing.faces import (
    SIMILARITY_THRESHOLD,
    detect_faces,
    extract_embedding,
    get_face_recognizer,
    load_image_from_bytes,
)
from indexing.models import Face, Person


def _confidence_level(score):
    if score >= 0.60:
        return "high"
    if score >= 0.45:
        return "medium"
    return "low"


def research(photo, user=None):
    """
    Search for similar faces in the database based on the provided photo.

    @param photo: The uploaded photo file.
    """

    img = load_image_from_bytes(photo.read())
    if img is None:
        return []

    detected_faces = detect_faces(img)

    results = []

    if len(detected_faces) == 0:
        return results
    else:
        primary_face = max(detected_faces, key=lambda face: face[2] * face[3])
        query_bytes = extract_embedding(img, primary_face)
        query_embedding = np.frombuffer(query_bytes, dtype=np.float32).reshape(1, -1)
        faces = Face.objects.select_related("photo", "photo__album").all()

        recognizer = get_face_recognizer()

        person = None
        if user and user.is_authenticated:
            person, _ = Person.objects.get_or_create(
                user=user, defaults={"name": user.username}
            )

        matched_face_ids = []
        for face in faces:
            db_embedding = np.frombuffer(face.embedding, dtype=np.float32).reshape(
                1, -1
            )
            score = recognizer.match(
                query_embedding, db_embedding, cv2.FaceRecognizerSF_FR_COSINE
            )
            if score >= SIMILARITY_THRESHOLD:
                if person and face.person_id != person.id:
                    matched_face_ids.append(face.id)
                results.append(
                    {
                        "photo_id": face.photo_id,
                        "photo": face.photo.image.url,
                        "event": (
                            face.photo.album.name if face.photo.album else "no-album"
                        ),
                        "date": (
                            face.photo.album.event_date.strftime("%Y-%m-%d")
                            if face.photo.album
                            else face.photo.uploaded_at.strftime("%Y-%m-%d")
                        ),
                        "score": round(float(score), 2),
                        "score_percent": round(float(score) * 100),
                        "confidence_level": _confidence_level(float(score)),
                    }
                )

        if matched_face_ids:
            Face.objects.filter(id__in=matched_face_ids).update(person=person)

        results.sort(key=lambda x: x["score"], reverse=True)
        return results
