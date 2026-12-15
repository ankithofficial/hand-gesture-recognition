"""
Gesture Recognition Module
==========================
This module handles hand landmark detection using MediaPipe and
gesture classification based on finger positions.

Supported Gestures:
- Thumbs Up 👍
- Peace ✌️
- Open Palm 🖐️
- Fist ✊
- OK 👌
"""

import cv2
import numpy as np
from typing import Dict, List, Optional, Tuple

# Import only the solutions module to avoid TensorFlow dependency issues
import mediapipe.python.solutions.hands as mp_hands
import mediapipe.python.solutions.drawing_utils as mp_drawing
import mediapipe.python.solutions.drawing_styles as mp_drawing_styles


class GestureRecognizer:
    """
    Hand gesture recognizer using MediaPipe Hands.
    
    This class detects hand landmarks and classifies gestures
    based on the relative positions of finger joints.
    """
    
    # Gesture definitions
    GESTURES = {
        "thumbs_up": "👍 Thumbs Up",
        "peace": "✌️ Peace",
        "open_palm": "🖐️ Open Palm",
        "fist": "✊ Fist",
        "ok": "👌 OK",
        "unknown": "❓ Unknown"
    }
    
    # MediaPipe hand landmark indices
    # Thumb: 1-4, Index: 5-8, Middle: 9-12, Ring: 13-16, Pinky: 17-20
    FINGER_TIPS = [4, 8, 12, 16, 20]  # Tip landmarks
    FINGER_PIPS = [3, 6, 10, 14, 18]  # PIP joint landmarks (for comparison)
    FINGER_MCPS = [2, 5, 9, 13, 17]   # MCP joint landmarks
    
    def __init__(self, 
                 static_image_mode: bool = False,
                 max_num_hands: int = 1,
                 min_detection_confidence: float = 0.7,
                 min_tracking_confidence: float = 0.5):
        """
        Initialize the gesture recognizer.
        
        Args:
            static_image_mode: If True, treats each image independently
            max_num_hands: Maximum number of hands to detect
            min_detection_confidence: Minimum confidence for detection
            min_tracking_confidence: Minimum confidence for tracking
        """
        # Initialize MediaPipe Hands
        self.mp_hands = mp_hands
        self.mp_drawing = mp_drawing
        self.mp_drawing_styles = mp_drawing_styles
        
        self.hands = mp_hands.Hands(
            static_image_mode=static_image_mode,
            max_num_hands=max_num_hands,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence
        )
        
        # Custom drawing specs for better visualization
        self.landmark_drawing_spec = self.mp_drawing.DrawingSpec(
            color=(0, 255, 0), thickness=2, circle_radius=3
        )
        self.connection_drawing_spec = self.mp_drawing.DrawingSpec(
            color=(255, 255, 255), thickness=2
        )
    
    def process_frame(self, frame: np.ndarray) -> Dict:
        """
        Process a single frame and return gesture recognition results.
        
        Args:
            frame: BGR image from OpenCV
            
        Returns:
            Dictionary containing:
                - gesture: Recognized gesture name
                - confidence: Confidence score
                - landmarks: List of landmark coordinates
                - hand_detected: Boolean indicating if hand was detected
                - processed_frame: Frame with landmarks drawn
                - finger_states: Dictionary of finger up/down states
        """
        # Convert BGR to RGB for MediaPipe
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Process the frame
        results = self.hands.process(rgb_frame)
        
        # Initialize response
        response = {
            "gesture": "No Hand Detected",
            "confidence": 0.0,
            "landmarks": [],
            "hand_detected": False,
            "processed_frame": frame.copy(),
            "finger_states": {}
        }
        
        # Check if hand landmarks were detected
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                response["hand_detected"] = True
                
                # Extract landmark coordinates
                landmarks = self._extract_landmarks(hand_landmarks, frame.shape)
                response["landmarks"] = landmarks
                
                # Determine finger states (up or down)
                finger_states = self._get_finger_states(hand_landmarks)
                response["finger_states"] = finger_states
                
                # Classify gesture based on finger states
                gesture, confidence = self._classify_gesture(hand_landmarks, finger_states)
                response["gesture"] = gesture
                response["confidence"] = confidence
                
                # Draw landmarks on frame
                self.mp_drawing.draw_landmarks(
                    response["processed_frame"],
                    hand_landmarks,
                    mp_hands.HAND_CONNECTIONS,
                    self.landmark_drawing_spec,
                    self.connection_drawing_spec
                )
                
                # Only process first hand
                break
        
        return response
    
    def _extract_landmarks(self, hand_landmarks, frame_shape: Tuple) -> List[Dict]:
        """
        Extract landmark coordinates as a list of dictionaries.
        
        Args:
            hand_landmarks: MediaPipe hand landmarks
            frame_shape: Shape of the frame (height, width, channels)
            
        Returns:
            List of landmark dictionaries with x, y, z coordinates
        """
        h, w, _ = frame_shape
        landmarks = []
        
        for idx, landmark in enumerate(hand_landmarks.landmark):
            landmarks.append({
                "id": idx,
                "x": landmark.x,  # Normalized 0-1
                "y": landmark.y,  # Normalized 0-1
                "z": landmark.z,  # Depth
                "px": int(landmark.x * w),  # Pixel x
                "py": int(landmark.y * h)   # Pixel y
            })
        
        return landmarks
    
    def _get_finger_states(self, hand_landmarks) -> Dict[str, bool]:
        """
        Determine which fingers are extended (up) or closed (down).
        
        The logic:
        - For thumb: Compare tip x-position with IP joint (different axis)
        - For other fingers: Compare tip y-position with PIP joint
        
        Args:
            hand_landmarks: MediaPipe hand landmarks
            
        Returns:
            Dictionary with finger names and their states (True = up)
        """
        landmarks = hand_landmarks.landmark
        
        finger_states = {}
        
        # Thumb: Special case - compare x coordinates
        # Check if thumb tip is to the left/right of thumb IP joint
        # This works for both left and right hands
        thumb_tip = landmarks[4]
        thumb_ip = landmarks[3]
        thumb_mcp = landmarks[2]
        
        # Determine hand orientation (left or right)
        wrist = landmarks[0]
        index_mcp = landmarks[5]
        
        # If wrist x < index_mcp x, it's likely a right hand (palm facing camera)
        is_right_hand = wrist.x < index_mcp.x
        
        if is_right_hand:
            finger_states["thumb"] = thumb_tip.x < thumb_ip.x
        else:
            finger_states["thumb"] = thumb_tip.x > thumb_ip.x
        
        # Index finger: tip above PIP joint means finger is up
        finger_states["index"] = landmarks[8].y < landmarks[6].y
        
        # Middle finger
        finger_states["middle"] = landmarks[12].y < landmarks[10].y
        
        # Ring finger
        finger_states["ring"] = landmarks[16].y < landmarks[14].y
        
        # Pinky finger
        finger_states["pinky"] = landmarks[20].y < landmarks[18].y
        
        return finger_states
    
    def _classify_gesture(self, hand_landmarks, finger_states: Dict[str, bool]) -> Tuple[str, float]:
        """
        Classify the gesture based on finger states and positions.
        
        Args:
            hand_landmarks: MediaPipe hand landmarks
            finger_states: Dictionary of finger up/down states
            
        Returns:
            Tuple of (gesture_name, confidence_score)
        """
        landmarks = hand_landmarks.landmark
        
        thumb_up = finger_states["thumb"]
        index_up = finger_states["index"]
        middle_up = finger_states["middle"]
        ring_up = finger_states["ring"]
        pinky_up = finger_states["pinky"]
        
        # Count extended fingers
        fingers_up = sum([thumb_up, index_up, middle_up, ring_up, pinky_up])
        
        # ===== GESTURE CLASSIFICATION =====
        
        # 1. FIST ✊: All fingers closed
        if fingers_up == 0:
            return self.GESTURES["fist"], 0.95
        
        # 2. THUMBS UP 👍: Only thumb extended, hand relatively vertical
        if thumb_up and not index_up and not middle_up and not ring_up and not pinky_up:
            # Additional check: thumb should be pointing upward
            thumb_tip_y = landmarks[4].y
            thumb_mcp_y = landmarks[2].y
            if thumb_tip_y < thumb_mcp_y:  # Thumb pointing up
                return self.GESTURES["thumbs_up"], 0.90
        
        # 3. PEACE ✌️: Index and middle fingers extended
        if index_up and middle_up and not ring_up and not pinky_up:
            # Check if index and middle are spread apart
            index_tip = landmarks[8]
            middle_tip = landmarks[12]
            spread = abs(index_tip.x - middle_tip.x)
            if spread > 0.03:  # Fingers are spread
                return self.GESTURES["peace"], 0.90
        
        # 4. OK 👌: Thumb and index form a circle, other fingers extended
        # Check if thumb tip and index tip are close together
        thumb_tip = landmarks[4]
        index_tip = landmarks[8]
        distance = np.sqrt(
            (thumb_tip.x - index_tip.x) ** 2 + 
            (thumb_tip.y - index_tip.y) ** 2
        )
        
        if distance < 0.08 and middle_up and ring_up and pinky_up:
            return self.GESTURES["ok"], 0.85
        
        # 5. OPEN PALM 🖐️: All fingers extended
        if fingers_up >= 4 and index_up and middle_up and ring_up:
            return self.GESTURES["open_palm"], 0.90
        
        # Unknown gesture
        return self.GESTURES["unknown"], 0.5
    
    def __del__(self):
        """Cleanup MediaPipe resources"""
        if hasattr(self, 'hands'):
            self.hands.close()
