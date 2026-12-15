# 🖐️ Hand Gesture Recognition

Real-time hand gesture recognition web application using FastAPI, MediaPipe, and WebSockets.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109-green.svg)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10-orange.svg)

## ✨ Features

- **Real-time webcam capture** from browser using WebRTC
- **WebSocket streaming** for low-latency communication
- **Hand landmark detection** using MediaPipe Hands
- **5 gesture recognition**:
  - 👍 Thumbs Up
  - ✌️ Peace
  - 🖐️ Open Palm
  - ✊ Fist
  - 👌 OK
- **Live hand landmarks overlay** on video feed
- **FPS counter** for performance monitoring
- **Modern dark theme UI** with smooth animations
- **Finger state indicators** showing which fingers are up/down

## 📁 Project Structure

```
Hand Gesture Recognition/
├── backend/
│   ├── main.py          # FastAPI application with WebSocket endpoint
│   ├── gesture.py       # Gesture recognition logic using MediaPipe
│   └── utils.py         # Utility functions for image processing
├── frontend/
│   ├── templates/
│   │   └── index.html   # Main HTML page
│   └── static/
│       ├── css/
│       │   └── style.css    # Dark theme styles
│       └── js/
│           └── app.js       # Frontend JavaScript application
├── requirements.txt     # Python dependencies
└── README.md           # This file
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- Webcam
- Modern web browser (Chrome, Firefox, Edge)

### Installation

1. **Clone or navigate to the project directory**:
   ```bash
   cd "Hand Gesture Recognition"
   ```

2. **Create a virtual environment** (recommended):
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

### Running the Application

1. **Start the backend server**:
   ```bash
   cd backend
   python main.py
   ```
   
   Or using uvicorn directly:
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000 --reload
   ```

2. **Open your browser** and navigate to:
   ```
   http://localhost:8000
   ```

3. **Click "Start Camera"** and allow camera access when prompted.

4. **Show hand gestures** to the camera and see real-time recognition!

## 🔧 How It Works

### Architecture Overview

```
┌─────────────────┐     WebSocket      ┌─────────────────┐
│                 │  ───────────────►  │                 │
│    Frontend     │   Base64 Frames    │    Backend      │
│   (Browser)     │  ◄───────────────  │   (FastAPI)     │
│                 │   JSON Response    │                 │
└─────────────────┘                    └─────────────────┘
        │                                      │
        ▼                                      ▼
┌─────────────────┐                    ┌─────────────────┐
│  getUserMedia   │                    │   MediaPipe     │
│  WebRTC API     │                    │   Hands Model   │
└─────────────────┘                    └─────────────────┘
```

### Data Flow

1. **Frontend captures webcam** using `getUserMedia()` API
2. **Frames are encoded** as base64 JPEG images
3. **WebSocket sends frames** to backend at ~15 FPS
4. **Backend processes frames** using MediaPipe Hands:
   - Detects hand landmarks (21 points)
   - Determines finger states (up/down)
   - Classifies gesture based on finger positions
5. **Response sent back** with gesture name, confidence, and landmarks
6. **Frontend renders** landmarks overlay and updates UI

### Gesture Classification Logic

Gestures are classified based on finger states:

| Gesture | Thumb | Index | Middle | Ring | Pinky |
|---------|-------|-------|--------|------|-------|
| Fist ✊ | Down | Down | Down | Down | Down |
| Thumbs Up 👍 | Up | Down | Down | Down | Down |
| Peace ✌️ | - | Up | Up | Down | Down |
| OK 👌 | Touch Index | - | Up | Up | Up |
| Open Palm 🖐️ | Up | Up | Up | Up | Up |

## ⚙️ Configuration

### Frontend Configuration (`app.js`)

```javascript
this.config = {
    wsUrl: `ws://${window.location.host}/ws`,
    frameRate: 15,        // Frames per second to send
    imageQuality: 0.7,    // JPEG quality (0-1)
    maxWidth: 640,        // Max video width
    maxHeight: 480        // Max video height
};
```

### Backend Configuration (`gesture.py`)

```python
GestureRecognizer(
    static_image_mode=False,      # Video mode for tracking
    max_num_hands=1,              # Detect single hand
    min_detection_confidence=0.7, # Detection threshold
    min_tracking_confidence=0.5   # Tracking threshold
)
```

## 🎨 UI Features

- **Dark theme** with gradient accents
- **Responsive design** for mobile and desktop
- **Real-time FPS counter**
- **Camera status indicator** (ON/OFF)
- **WebSocket connection status**
- **Finger state indicators**
- **Gesture cards** showing supported gestures
- **Error handling** with retry option

## 🔍 Troubleshooting

### Camera not working
- Ensure you've granted camera permissions
- Check if another application is using the camera
- Try refreshing the page

### WebSocket connection failed
- Verify the backend server is running
- Check if port 8000 is available
- Look for errors in the browser console

### Low FPS
- Reduce `frameRate` in frontend config
- Lower `imageQuality` for smaller payloads
- Close other resource-intensive applications

### Gesture not recognized
- Ensure good lighting conditions
- Keep hand within camera frame
- Make gestures clearly and hold briefly

## 📈 Suggestions for Improvement

1. **Add more gestures**: Implement additional gestures like pointing, thumbs down, etc.
2. **Gesture history**: Show a timeline of recognized gestures
3. **Custom gesture training**: Allow users to train custom gestures
4. **Multi-hand support**: Detect and track multiple hands
5. **Gesture actions**: Trigger actions based on gestures (e.g., control media player)
6. **Mobile optimization**: Add touch controls and mobile-specific UI
7. **Recording feature**: Save gesture sessions for analysis
8. **Confidence threshold**: Add UI slider to adjust detection sensitivity
9. **TensorFlow model**: Train a custom CNN for more accurate gesture classification
10. **Docker deployment**: Add Dockerfile for easy deployment

## 📄 License

MIT License - Feel free to use and modify for your projects!

## 🙏 Acknowledgments

- [MediaPipe](https://mediapipe.dev/) - Hand landmark detection
- [FastAPI](https://fastapi.tiangolo.com/) - Modern Python web framework
- [OpenCV](https://opencv.org/) - Computer vision library
