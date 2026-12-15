"""
FastAPI Backend for Hand Gesture Recognition
=============================================
This module provides WebSocket endpoint for real-time hand gesture recognition
using MediaPipe for hand landmark detection.
"""

import asyncio
import base64
import cv2
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from gesture import GestureRecognizer
from utils import decode_base64_image, encode_image_to_base64

# Initialize FastAPI app
app = FastAPI(
    title="Hand Gesture Recognition API",
    description="Real-time hand gesture recognition using MediaPipe",
    version="1.0.0"
)

# Add CORS middleware for cross-origin requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files directory
app.mount("/static", StaticFiles(directory="../frontend/static"), name="static")

# Initialize gesture recognizer (singleton for efficiency)
gesture_recognizer = GestureRecognizer()


@app.get("/")
async def root():
    """Serve the main HTML page"""
    return FileResponse("../frontend/templates/index.html")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "message": "Hand Gesture Recognition API is running"}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time gesture recognition.
    
    Protocol:
    - Client sends base64-encoded image frames
    - Server processes frames and returns:
        - gesture: recognized gesture name
        - confidence: confidence score (0-1)
        - landmarks: hand landmark coordinates for overlay
        - processed_image: base64 image with landmarks drawn (optional)
    """
    await websocket.accept()
    print("Client connected to WebSocket")
    
    try:
        while True:
            # Receive frame data from client
            data = await websocket.receive_json()
            
            if "frame" not in data:
                await websocket.send_json({"error": "No frame data received"})
                continue
            
            # Decode the base64 image
            frame = decode_base64_image(data["frame"])
            
            if frame is None:
                await websocket.send_json({"error": "Failed to decode image"})
                continue
            
            # Process the frame and recognize gesture
            result = gesture_recognizer.process_frame(frame)
            
            # Prepare response
            response = {
                "gesture": result["gesture"],
                "confidence": result["confidence"],
                "landmarks": result["landmarks"],
                "hand_detected": result["hand_detected"],
                "finger_states": result["finger_states"]
            }
            
            # Optionally include processed image with landmarks
            if result["processed_frame"] is not None and data.get("include_processed", False):
                response["processed_image"] = encode_image_to_base64(result["processed_frame"])
            
            # Send response back to client
            await websocket.send_json(response)
            
    except WebSocketDisconnect:
        print("Client disconnected from WebSocket")
    except Exception as e:
        print(f"WebSocket error: {e}")
        try:
            await websocket.send_json({"error": str(e)})
        except:
            pass


if __name__ == "__main__":
    # Run the server
    # Use 127.0.0.1 to restrict to localhost only (prevents network access)
    # Use 0.0.0.0 to allow access from other devices on your network
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info"
    )
