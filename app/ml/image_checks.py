"""Image preprocessing and simple colour checks run before a model prediction."""
import cv2
import numpy as np


def preprocess_image(image_path, target_size=(224, 224)):
    from tensorflow.keras.preprocessing.image import load_img, img_to_array
    img = load_img(image_path, target_size=target_size)
    x = img_to_array(img)
    x = x.astype('float32') / 255.
    x = np.expand_dims(x, axis=0)
    return x

def is_grape_leaf_image(image_path):
    """
    Check if the image is a grape leaf and not a human, clothing, or fruit.
    Returns: (is_leaf, message)
    """
    img = cv2.imread(image_path)
    if img is None:
        return False, "Could not read image file"
    
    # Convert to HSV for color analysis
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    
    # Define color ranges for unsupported objects
    # Human skin tones
    lower_skin = np.array([0, 20, 70], dtype=np.uint8)
    upper_skin = np.array([20, 255, 255], dtype=np.uint8)
    skin_mask = cv2.inRange(hsv, lower_skin, upper_skin)
    skin_percentage = np.sum(skin_mask > 0) / (skin_mask.shape[0] * skin_mask.shape[1])
    
    # Clothing colors (e.g., blue for jeans, red for shirts)
    lower_blue = np.array([90, 50, 50], dtype=np.uint8)
    upper_blue = np.array([130, 255, 255], dtype=np.uint8)
    blue_mask = cv2.inRange(hsv, lower_blue, upper_blue)
    blue_percentage = np.sum(blue_mask > 0) / (blue_mask.shape[0] * blue_mask.shape[1])
    
    lower_red1 = np.array([0, 70, 50], dtype=np.uint8)
    upper_red1 = np.array([10, 255, 255], dtype=np.uint8)
    lower_red2 = np.array([170, 70, 50], dtype=np.uint8)
    upper_red2 = np.array([180, 255, 255], dtype=np.uint8)
    red_mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
    red_mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
    red_mask = cv2.bitwise_or(red_mask1, red_mask2)
    red_percentage = np.sum(red_mask > 0) / (red_mask.shape[0] * red_mask.shape[1])
    
    # Fruit-like structures (based on color and shape)
    fruit_color_ranges = [
        (np.array([0, 70, 50]), np.array([10, 255, 255])),  # Red
        (np.array([170, 70, 50]), np.array([180, 255, 255])),  # Red (wrapped)
        (np.array([10, 70, 50]), np.array([30, 255, 255])),  # Orange
        (np.array([25, 50, 50]), np.array([35, 255, 255])),  # Yellow
        (np.array([130, 30, 30]), np.array([160, 255, 255]))  # Purple
    ]
    combined_fruit_mask = np.zeros((img.shape[0], img.shape[1]), dtype=np.uint8)
    for lower, upper in fruit_color_ranges:
        color_mask = cv2.inRange(hsv, lower, upper)
        combined_fruit_mask = cv2.bitwise_or(combined_fruit_mask, color_mask)
    fruit_color_percentage = np.sum(combined_fruit_mask > 0) / (combined_fruit_mask.shape[0] * combined_fruit_mask.shape[1])
    
    # Grape leaf detection (based on green color)
    lower_green = np.array([25, 30, 30], dtype=np.uint8)
    upper_green = np.array([95, 255, 255], dtype=np.uint8)
    green_mask = cv2.inRange(hsv, lower_green, upper_green)
    green_percentage = np.sum(green_mask > 0) / (green_mask.shape[0] * green_mask.shape[1])
    
    # Check for unsupported objects
    if skin_percentage > 0.15:  # Significant skin tone detected
        return False, "Unsupported image: Human detected"
    if blue_percentage > 0.25 or red_percentage > 0.25:  # Significant clothing colors detected
        return False, "Unsupported image: Clothing detected"
    if fruit_color_percentage > 0.4:  # Significant fruit-like colors detected
        return False, "Unsupported image: Fruit detected"
    
    # Check for grape leaf
    if green_percentage > 0.15:  # At least 15% green pixels
        return True, "Grape leaf detected"
    else:
        return False, "Unsupported image: Not a grape leaf"

def is_apple_image(img_path):
    """
    Check if the image is of an apple.
    """
    img = cv2.imread(img_path)
    if img is None:
        return False
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    lower_red = np.array([0, 50, 50])
    upper_red = np.array([10, 255, 255])
    mask = cv2.inRange(hsv, lower_red, upper_red)
    if np.sum(mask) > 10000:  # Threshold for red pixels
        return True
    return False
