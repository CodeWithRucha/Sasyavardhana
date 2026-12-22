"""Image preprocessing and quick checks that run before the disease model.

The disease model only knows 4 grape leaf classes, so it will always answer
one of them. These checks stop obvious non-leaf photos (people, objects,
screenshots) from getting a confident-looking but meaningless diagnosis.
"""
from functools import lru_cache

import cv2
import numpy as np


def preprocess_image(image_path, target_size=(224, 224)):
    """224x224 RGB, scaled to 0-1, batch of one (the format the model was trained on)."""
    from tensorflow.keras.preprocessing.image import load_img, img_to_array
    img = load_img(image_path, target_size=target_size)
    x = img_to_array(img).astype('float32') / 255.0
    return np.expand_dims(x, axis=0)


@lru_cache(maxsize=1)
def _face_detector():
    if not hasattr(cv2, 'CascadeClassifier'):  # OpenCV 5 moved it out of the main package
        return None
    path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    detector = cv2.CascadeClassifier(path)
    return None if detector.empty() else detector


def _fraction(mask):
    return float(np.count_nonzero(mask)) / mask.size


def leaf_colour_stats(img_bgr):
    """Share of the picture that is leaf green, diseased-leaf brown/yellow, and skin."""
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    ycrcb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2YCrCb)
    green = cv2.inRange(hsv, (28, 40, 35), (95, 255, 255))
    lesion = cv2.inRange(hsv, (8, 70, 40), (27, 255, 230))
    skin = cv2.inRange(ycrcb, (0, 138, 80), (255, 173, 125)) & cv2.inRange(hsv, (0, 25, 60), (25, 200, 255))
    h, w = green.shape
    centre = (slice(h // 4, 3 * h // 4), slice(w // 4, 3 * w // 4))
    return {
        'green': _fraction(green),
        'lesion': _fraction(lesion),
        'skin': _fraction(skin),
        'centre_plant': _fraction(green[centre] | lesion[centre]),
    }


def is_grape_leaf_image(image_path):
    """Return (looks_like_a_leaf, message)."""
    img = cv2.imread(image_path)
    if img is None:
        return False, "Could not read the image file. Please upload a JPG or PNG photo."

    # Work on a small copy: faster and makes thresholds independent of photo size
    scale = 512.0 / max(img.shape[:2])
    if scale < 1:
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

    detector = _face_detector()
    if detector is not None:
        grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        min_side = max(40, min(grey.shape) // 6)
        faces = detector.detectMultiScale(grey, scaleFactor=1.1, minNeighbors=6, minSize=(min_side, min_side))
        for (x, y, w, h) in faces:
            # Leaf veins can fool the face detector, so also require skin colour inside the box
            if leaf_colour_stats(img[y:y + h, x:x + w])['skin'] > 0.30:
                return False, "This looks like a photo of a person. Please upload a close-up of a single grape leaf."

    s = leaf_colour_stats(img)
    plant = s['green'] + s['lesion']
    if s['skin'] > 0.25 and s['green'] < 0.20:
        return False, "This does not look like a leaf. Please upload a close-up of a single grape leaf."
    if s['green'] < 0.08 or plant < 0.20 or s['centre_plant'] < 0.25:
        return False, "No grape leaf found. Place one leaf in the middle of the photo, in good light, and try again."
    return True, "Grape leaf detected"


# Below this confidence the result is shown as "not sure" instead of a diagnosis
MIN_CONFIDENCE = 0.55
