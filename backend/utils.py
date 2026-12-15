"""
Utility Functions
=================
Helper functions for image encoding/decoding and other utilities.
"""

import base64
import cv2
import numpy as np
from typing import Optional


def decode_base64_image(base64_string: str) -> Optional[np.ndarray]:
    """
    Decode a base64-encoded image string to OpenCV format.
    
    Args:
        base64_string: Base64 encoded image (may include data URI prefix)
        
    Returns:
        OpenCV image (BGR format) or None if decoding fails
    """
    try:
        # Remove data URI prefix if present
        if "," in base64_string:
            base64_string = base64_string.split(",")[1]
        
        # Decode base64 to bytes
        image_bytes = base64.b64decode(base64_string)
        
        # Convert bytes to numpy array
        np_array = np.frombuffer(image_bytes, dtype=np.uint8)
        
        # Decode image
        image = cv2.imdecode(np_array, cv2.IMREAD_COLOR)
        
        return image
    except Exception as e:
        print(f"Error decoding base64 image: {e}")
        return None


def encode_image_to_base64(image: np.ndarray, format: str = ".jpg", quality: int = 80) -> str:
    """
    Encode an OpenCV image to base64 string.
    
    Args:
        image: OpenCV image (BGR format)
        format: Image format (.jpg, .png, etc.)
        quality: JPEG quality (0-100)
        
    Returns:
        Base64 encoded string with data URI prefix
    """
    try:
        # Set encoding parameters
        if format == ".jpg":
            encode_params = [cv2.IMWRITE_JPEG_QUALITY, quality]
        else:
            encode_params = []
        
        # Encode image to bytes
        success, buffer = cv2.imencode(format, image, encode_params)
        
        if not success:
            return ""
        
        # Convert to base64
        base64_string = base64.b64encode(buffer).decode("utf-8")
        
        # Add data URI prefix
        mime_type = "image/jpeg" if format == ".jpg" else "image/png"
        return f"data:{mime_type};base64,{base64_string}"
    except Exception as e:
        print(f"Error encoding image to base64: {e}")
        return ""


def resize_image(image: np.ndarray, max_width: int = 640, max_height: int = 480) -> np.ndarray:
    """
    Resize image while maintaining aspect ratio.
    
    Args:
        image: OpenCV image
        max_width: Maximum width
        max_height: Maximum height
        
    Returns:
        Resized image
    """
    h, w = image.shape[:2]
    
    # Calculate scaling factor
    scale = min(max_width / w, max_height / h)
    
    if scale < 1:
        new_w = int(w * scale)
        new_h = int(h * scale)
        return cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)
    
    return image


def calculate_fps(prev_time: float, current_time: float) -> float:
    """
    Calculate frames per second.
    
    Args:
        prev_time: Previous frame timestamp
        current_time: Current frame timestamp
        
    Returns:
        FPS value
    """
    time_diff = current_time - prev_time
    if time_diff > 0:
        return 1.0 / time_diff
    return 0.0
