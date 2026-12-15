/**
 * Hand Gesture Recognition - Frontend Application
 * =================================================
 * Handles webcam capture, WebSocket communication, and UI updates.
 */

class GestureRecognitionApp {
    constructor() {
        // DOM Elements
        this.video = document.getElementById('webcam');
        this.canvas = document.getElementById('canvas');
        this.ctx = this.canvas.getContext('2d');
        
        // Overlays
        this.gestureOverlay = document.getElementById('gestureOverlay');
        this.gestureText = document.getElementById('gestureText');
        this.fpsValue = document.getElementById('fpsValue');
        this.cameraStatus = document.getElementById('cameraStatus');
        this.loadingOverlay = document.getElementById('loadingOverlay');
        this.errorOverlay = document.getElementById('errorOverlay');
        this.errorMessage = document.getElementById('errorMessage');
        this.connectionStatus = document.getElementById('connectionStatus');
        
        // Buttons
        this.startBtn = document.getElementById('startBtn');
        this.stopBtn = document.getElementById('stopBtn');
        this.retryBtn = document.getElementById('retryBtn');
        this.cameraSelect = document.getElementById('cameraSelect');
        
        // Finger indicators
        this.fingerIndicators = {
            thumb: document.getElementById('thumbIndicator'),
            index: document.getElementById('indexIndicator'),
            middle: document.getElementById('middleIndicator'),
            ring: document.getElementById('ringIndicator'),
            pinky: document.getElementById('pinkyIndicator')
        };
        
        // State
        this.stream = null;
        this.websocket = null;
        this.isRunning = false;
        this.frameInterval = null;
        
        // Performance tracking
        this.lastFrameTime = 0;
        this.frameCount = 0;
        this.fps = 0;
        this.fpsUpdateInterval = null;
        
        // Configuration
        this.config = {
            wsUrl: `ws://${window.location.host}/ws`,
            frameRate: 15,  // Target frames per second to send
            imageQuality: 0.7,  // JPEG quality (0-1)
            maxWidth: 640,
            maxHeight: 480
        };
        
        // Bind methods
        this.start = this.start.bind(this);
        this.stop = this.stop.bind(this);
        this.retry = this.retry.bind(this);
        
        // Initialize event listeners
        this.initEventListeners();
        
        // Load available cameras on page load
        this.loadCameras();
    }
    
    /**
     * Load available cameras and populate dropdown
     */
    async loadCameras() {
        try {
            // Request permission first to get camera labels
            const tempStream = await navigator.mediaDevices.getUserMedia({ video: true });
            tempStream.getTracks().forEach(track => track.stop());
            
            // Now enumerate devices with labels
            const devices = await navigator.mediaDevices.enumerateDevices();
            const videoDevices = devices.filter(device => device.kind === 'videoinput');
            
            console.log('Available cameras for selection:', videoDevices);
            
            // Clear and populate dropdown
            this.cameraSelect.innerHTML = '';
            
            if (videoDevices.length === 0) {
                this.cameraSelect.innerHTML = '<option value="">No cameras found</option>';
                return;
            }
            
            videoDevices.forEach((device, index) => {
                const option = document.createElement('option');
                option.value = device.deviceId;
                option.text = device.label || `Camera ${index + 1}`;
                this.cameraSelect.appendChild(option);
            });
            
            console.log('Camera dropdown populated with', videoDevices.length, 'cameras');
        } catch (error) {
            console.error('Failed to load cameras:', error);
            this.cameraSelect.innerHTML = '<option value="">Failed to load cameras</option>';
        }
    }
    
    /**
     * Initialize event listeners for buttons
     */
    initEventListeners() {
        this.startBtn.addEventListener('click', this.start);
        this.stopBtn.addEventListener('click', this.stop);
        this.retryBtn.addEventListener('click', this.retry);
    }
    
    /**
     * Start the gesture recognition
     */
    async start() {
        try {
            console.log('Starting camera...');
            this.showLoading(true);
            this.hideError();
            
            // Request camera access
            console.log('Requesting camera access...');
            await this.initCamera();
            console.log('Camera initialized successfully');
            
            // Connect to WebSocket
            console.log('Connecting to WebSocket...');
            await this.connectWebSocket();
            console.log('WebSocket connected successfully');
            
            // Start sending frames
            this.startFrameCapture();
            console.log('Frame capture started');
            
            // Update UI
            this.isRunning = true;
            this.updateUI();
            this.showLoading(false);
            
        } catch (error) {
            console.error('Failed to start:', error);
            this.showError(error.message);
            this.showLoading(false);
            
            // Cleanup on error
            this.stop();
        }
    }
    
    /**
     * Stop the gesture recognition
     */
    stop() {
        // Stop frame capture
        this.stopFrameCapture();
        
        // Close WebSocket
        this.disconnectWebSocket();
        
        // Stop camera
        this.stopCamera();
        
        // Update UI
        this.isRunning = false;
        this.updateUI();
        this.resetFingerIndicators();
        this.gestureText.textContent = 'No Hand Detected';
        this.fpsValue.textContent = '0';
    }
    
    /**
     * Retry after error
     */
    retry() {
        this.hideError();
        this.start();
    }
    
    /**
     * Initialize webcam
     */
    async initCamera() {
        try {
            // Check if getUserMedia is supported
            if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
                throw new Error('Your browser does not support camera access. Please use Chrome, Firefox, or Edge.');
            }
            
            // Build constraints using selected camera from dropdown
            const selectedDeviceId = this.cameraSelect.value;
            
            const constraints = {
                video: {
                    width: { ideal: this.config.maxWidth },
                    height: { ideal: this.config.maxHeight }
                },
                audio: false
            };
            
            // Use the camera selected in the dropdown
            if (selectedDeviceId) {
                constraints.video.deviceId = { exact: selectedDeviceId };
                console.log('Using selected camera from dropdown:', selectedDeviceId);
            } else {
                console.log('No camera selected, using default');
            }
            
            console.log('Final constraints:', constraints);
            this.stream = await navigator.mediaDevices.getUserMedia(constraints);
            
            console.log('Camera stream obtained:', this.stream);
            
            // Set video source
            this.video.srcObject = this.stream;
            
            // Wait for video to be ready
            await new Promise((resolve, reject) => {
                const timeout = setTimeout(() => {
                    reject(new Error('Video loading timeout'));
                }, 10000);
                
                this.video.onloadedmetadata = () => {
                    clearTimeout(timeout);
                    console.log('Video metadata loaded, dimensions:', this.video.videoWidth, 'x', this.video.videoHeight);
                    
                    this.video.play().then(() => {
                        console.log('Video playing');
                        
                        // Set canvas size to match video
                        this.canvas.width = this.video.videoWidth;
                        this.canvas.height = this.video.videoHeight;
                        
                        resolve();
                    }).catch(reject);
                };
                
                this.video.onerror = (e) => {
                    clearTimeout(timeout);
                    console.error('Video error:', e);
                    reject(e);
                };
            });
            
        } catch (error) {
            console.error('Camera initialization error:', error);
            
            if (error.name === 'NotAllowedError') {
                throw new Error('Camera permission denied. Please allow camera access and try again.');
            } else if (error.name === 'NotFoundError') {
                throw new Error('No camera found. Please connect a webcam and try again.');
            } else if (error.name === 'NotReadableError') {
                throw new Error('Camera is already in use by another application. Please close other apps using the camera.');
            } else if (error.name === 'OverconstrainedError') {
                throw new Error('Camera does not meet the required constraints. Try a different camera.');
            } else {
                throw new Error(`Camera error: ${error.message || 'Unknown error'}`);
            }
        }
    }
    
    /**
     * Stop webcam
     */
    stopCamera() {
        if (this.stream) {
            this.stream.getTracks().forEach(track => track.stop());
            this.stream = null;
        }
        this.video.srcObject = null;
    }
    
    /**
     * Connect to WebSocket server
     */
    connectWebSocket() {
        return new Promise((resolve, reject) => {
            this.updateConnectionStatus('connecting');
            
            this.websocket = new WebSocket(this.config.wsUrl);
            
            this.websocket.onopen = () => {
                console.log('WebSocket connected');
                this.updateConnectionStatus('connected');
                resolve();
            };
            
            this.websocket.onclose = () => {
                console.log('WebSocket disconnected');
                this.updateConnectionStatus('disconnected');
            };
            
            this.websocket.onerror = (error) => {
                console.error('WebSocket error:', error);
                this.updateConnectionStatus('disconnected');
                reject(new Error('Failed to connect to server. Is the backend running?'));
            };
            
            this.websocket.onmessage = (event) => {
                this.handleServerResponse(JSON.parse(event.data));
            };
            
            // Timeout after 5 seconds
            setTimeout(() => {
                if (this.websocket.readyState !== WebSocket.OPEN) {
                    reject(new Error('Connection timeout. Is the backend running?'));
                }
            }, 5000);
        });
    }
    
    /**
     * Disconnect WebSocket
     */
    disconnectWebSocket() {
        if (this.websocket) {
            this.websocket.close();
            this.websocket = null;
        }
        this.updateConnectionStatus('disconnected');
    }
    
    /**
     * Start capturing and sending frames
     */
    startFrameCapture() {
        const interval = 1000 / this.config.frameRate;
        
        this.frameInterval = setInterval(() => {
            this.captureAndSendFrame();
        }, interval);
        
        // Start FPS counter
        this.fpsUpdateInterval = setInterval(() => {
            this.fpsValue.textContent = this.fps.toFixed(1);
        }, 500);
    }
    
    /**
     * Stop frame capture
     */
    stopFrameCapture() {
        if (this.frameInterval) {
            clearInterval(this.frameInterval);
            this.frameInterval = null;
        }
        if (this.fpsUpdateInterval) {
            clearInterval(this.fpsUpdateInterval);
            this.fpsUpdateInterval = null;
        }
    }
    
    /**
     * Capture current frame and send to server
     */
    captureAndSendFrame() {
        if (!this.websocket || this.websocket.readyState !== WebSocket.OPEN) {
            return;
        }
        
        // Draw video frame to canvas
        this.ctx.drawImage(this.video, 0, 0);
        
        // Convert to base64 JPEG
        const frameData = this.canvas.toDataURL('image/jpeg', this.config.imageQuality);
        
        // Send to server
        this.websocket.send(JSON.stringify({
            frame: frameData,
            include_processed: false
        }));
        
        // Update FPS
        const now = performance.now();
        if (this.lastFrameTime > 0) {
            const delta = now - this.lastFrameTime;
            this.fps = 1000 / delta;
        }
        this.lastFrameTime = now;
    }
    
    /**
     * Handle response from server
     */
    handleServerResponse(data) {
        if (data.error) {
            console.error('Server error:', data.error);
            return;
        }
        
        // Update gesture display
        this.gestureText.textContent = data.gesture || 'No Hand Detected';
        
        // Update finger indicators
        if (data.finger_states) {
            this.updateFingerIndicators(data.finger_states);
        }
        
        // Draw landmarks on canvas
        if (data.hand_detected && data.landmarks) {
            this.drawLandmarks(data.landmarks);
        } else {
            // Clear canvas if no hand detected
            this.ctx.drawImage(this.video, 0, 0);
        }
    }
    
    /**
     * Draw hand landmarks on canvas
     */
    drawLandmarks(landmarks) {
        // First draw the video frame
        this.ctx.drawImage(this.video, 0, 0);
        
        if (!landmarks || landmarks.length === 0) return;
        
        // Define connections between landmarks
        const connections = [
            // Thumb
            [0, 1], [1, 2], [2, 3], [3, 4],
            // Index finger
            [0, 5], [5, 6], [6, 7], [7, 8],
            // Middle finger
            [0, 9], [9, 10], [10, 11], [11, 12],
            // Ring finger
            [0, 13], [13, 14], [14, 15], [15, 16],
            // Pinky
            [0, 17], [17, 18], [18, 19], [19, 20],
            // Palm
            [5, 9], [9, 13], [13, 17]
        ];
        
        // Draw connections
        this.ctx.strokeStyle = '#00ff00';
        this.ctx.lineWidth = 2;
        
        connections.forEach(([start, end]) => {
            const startPoint = landmarks[start];
            const endPoint = landmarks[end];
            
            if (startPoint && endPoint) {
                this.ctx.beginPath();
                this.ctx.moveTo(startPoint.px, startPoint.py);
                this.ctx.lineTo(endPoint.px, endPoint.py);
                this.ctx.stroke();
            }
        });
        
        // Draw landmark points
        landmarks.forEach((landmark, index) => {
            this.ctx.beginPath();
            this.ctx.arc(landmark.px, landmark.py, 5, 0, 2 * Math.PI);
            
            // Different colors for fingertips
            if ([4, 8, 12, 16, 20].includes(index)) {
                this.ctx.fillStyle = '#ff0000';
            } else {
                this.ctx.fillStyle = '#00ff00';
            }
            
            this.ctx.fill();
        });
    }
    
    /**
     * Update finger state indicators
     */
    updateFingerIndicators(states) {
        Object.keys(this.fingerIndicators).forEach(finger => {
            const indicator = this.fingerIndicators[finger];
            const isUp = states[finger];
            
            indicator.classList.remove('up', 'down');
            indicator.classList.add(isUp ? 'up' : 'down');
            
            const statusEl = indicator.querySelector('.finger-status');
            statusEl.textContent = isUp ? '↑ Up' : '↓ Down';
        });
    }
    
    /**
     * Reset finger indicators to default state
     */
    resetFingerIndicators() {
        Object.values(this.fingerIndicators).forEach(indicator => {
            indicator.classList.remove('up', 'down');
            indicator.querySelector('.finger-status').textContent = '-';
        });
    }
    
    /**
     * Update UI based on running state
     */
    updateUI() {
        this.startBtn.disabled = this.isRunning;
        this.stopBtn.disabled = !this.isRunning;
        
        if (this.isRunning) {
            this.cameraStatus.classList.add('active');
            this.cameraStatus.querySelector('.status-text').textContent = 'Camera ON';
        } else {
            this.cameraStatus.classList.remove('active');
            this.cameraStatus.querySelector('.status-text').textContent = 'Camera OFF';
        }
    }
    
    /**
     * Update connection status indicator
     */
    updateConnectionStatus(status) {
        const dot = this.connectionStatus.querySelector('.connection-dot');
        const text = this.connectionStatus.querySelector('span:last-child') || 
                     this.connectionStatus.childNodes[1];
        
        dot.classList.remove('connected', 'disconnected', 'connecting');
        dot.classList.add(status);
        
        const statusText = {
            connected: 'WebSocket: Connected',
            disconnected: 'WebSocket: Disconnected',
            connecting: 'WebSocket: Connecting...'
        };
        
        // Update text content
        if (this.connectionStatus.childNodes[1]) {
            this.connectionStatus.childNodes[1].textContent = statusText[status];
        }
    }
    
    /**
     * Show/hide loading overlay
     */
    showLoading(show) {
        this.loadingOverlay.classList.toggle('visible', show);
    }
    
    /**
     * Show error overlay with message
     */
    showError(message) {
        this.errorMessage.textContent = message;
        this.errorOverlay.classList.add('visible');
    }
    
    /**
     * Hide error overlay
     */
    hideError() {
        this.errorOverlay.classList.remove('visible');
    }
}

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.app = new GestureRecognitionApp();
});
