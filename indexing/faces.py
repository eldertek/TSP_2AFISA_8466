import io
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener

from indexing.models import Face, Person

register_heif_opener()

SIMILARITY_THRESHOLD = 0.363
DETECTION_SCORE_THRESHOLD = 0.75
MAX_IMAGE_DIMENSION = 1600
FALLBACK_IMAGE_DIMENSION = 640


@lru_cache(maxsize=1)
def get_face_recognizer():
    return cv2.FaceRecognizerSF.create("models/face_recognition_sface_2021dec.onnx", "")


def _decode_with_pillow(source):
    try:
        with Image.open(source) as pil_image:
            pil_image = ImageOps.exif_transpose(pil_image).convert("RGB")
            return cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
    except (UnidentifiedImageError, OSError, ValueError):
        return None


def load_image_from_bytes(image_bytes):
    if not image_bytes:
        return None
    buffer = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
    if image is not None:
        return image
    return _decode_with_pillow(io.BytesIO(image_bytes))


def load_image_from_path(path):
    image = cv2.imread(path)
    if image is not None:
        return image
    return _decode_with_pillow(path)


def resize_image_if_needed(image, max_dimension=MAX_IMAGE_DIMENSION):
    """
    Resize the image if its dimensions exceed the maximum allowed size.

    @param image: The input image to be resized.
    """
    height, width = image.shape[:2]
    interpolation = (
        cv2.INTER_AREA if max(height, width) > max_dimension else cv2.INTER_LINEAR
    )

    if max(height, width) > max_dimension:
        scaling_factor = max_dimension / max(height, width)
        new_width = int(width * scaling_factor)
        new_height = int(height * scaling_factor)
        resized_image = cv2.resize(
            image, (new_width, new_height), interpolation=interpolation
        )
        return (resized_image, scaling_factor)

    return (image, 1.0)


def _detect_at_max_dimension(image, max_dimension):
    resized_image, scale = resize_image_if_needed(image, max_dimension=max_dimension)

    height, width = resized_image.shape[:2]
    detector = cv2.FaceDetectorYN.create(
        "models/face_detection_yunet_2026may.onnx",
        "",
        (width, height),
        score_threshold=DETECTION_SCORE_THRESHOLD,
    )

    _, faces = detector.detect(resized_image)

    if faces is None:
        return []

    if scale != 1.0:
        faces[:, :14] /= scale

    return faces


def _merge_detections_nms(primary_faces, secondary_faces, iou_threshold=0.4):
    if len(primary_faces) == 0:
        return secondary_faces
    if len(secondary_faces) == 0:
        return primary_faces

    combined = np.vstack([primary_faces, secondary_faces])
    boxes = [[float(f[0]), float(f[1]), float(f[2]), float(f[3])] for f in combined]
    scores = [float(f[14]) for f in combined]
    keep = cv2.dnn.NMSBoxes(boxes, scores, DETECTION_SCORE_THRESHOLD, iou_threshold)
    if len(keep) == 0:
        return []
    indices = np.array(keep).flatten()
    return combined[indices]


def detect_faces(image):
    """
    Detect faces in an image.

    Uses a multi-scale strategy combining a high-resolution pass (1600 px) for
    distant/group faces with a low-resolution pass (640 px) for close-up
    smartphone portraits, deduplicated with Non-Maximum Suppression (NMS).

    @param image: The input image in which to detect faces.
    """
    if image is None:
        return []

    faces = _detect_at_max_dimension(image, MAX_IMAGE_DIMENSION)

    if max(image.shape[:2]) > FALLBACK_IMAGE_DIMENSION:
        closeup_faces = _detect_at_max_dimension(image, FALLBACK_IMAGE_DIMENSION)
        faces = _merge_detections_nms(faces, closeup_faces)

    return faces


def extract_embedding(image, face):
    """
    Extract the embedding of a detected face.

    @param image: The input image containing the face.
    @param face: The bounding box of the detected face.
    """
    # Load the pre-trained face recognition model
    recognizer = get_face_recognizer()

    # Align the detected face
    aligned_face = recognizer.alignCrop(image, face)

    # Compute the embedding for the extracted face region
    embedding = recognizer.feature(aligned_face)

    return embedding.tobytes()


def assign_person(embedding_bytes):
    """
    Assign a person to a face based on the provided embedding.

    @param embedding_bytes: The embedding of the detected face in bytes.
    """

    vector = np.frombuffer(embedding_bytes, dtype=np.float32).reshape(1, -1)

    recognizer = get_face_recognizer()

    existing_faces = Face.objects.filter(person__isnull=False).select_related("person")

    best_person = None
    best_score = 0.0

    for face in existing_faces:
        db_vector = np.frombuffer(face.embedding, dtype=np.float32).reshape(1, -1)
        score = recognizer.match(vector, db_vector, cv2.FaceRecognizerSF_FR_COSINE)

        if score >= SIMILARITY_THRESHOLD:
            if score > best_score:
                best_score = score
                best_person = face.person

    return best_person if best_person else Person.objects.create(name="")
