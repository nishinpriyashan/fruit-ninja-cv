/**
 * Web Hand Tracker for Fruit Ninja CV - Cyber Neon Edition
 * Features:
 * - Dual-Wield Hand Tracking (Tracks both hands simultaneously!)
 * - Live Cyber Skeleton Renderer on the side Camera Canvas
 * - Dual 1€ Filters (One Euro Filter) for zero-jitter, lag-free slicing
 * - Soft edge mapping so moving left/right never gets stuck
 * - Seamless mouse / touch fallback
 */

class OneEuroFilter {
  constructor(t0, x0, dx0 = 0, minCutoff = 1.1, beta = 0.02, dCutoff = 1.0) {
    this.minCutoff = minCutoff;
    this.beta = beta;
    this.dCutoff = dCutoff;
    this.xPrev = x0;
    this.dxPrev = dx0;
    this.tPrev = t0;
  }

  alpha(rate, cutoff) {
    const tau = 1.0 / (2.0 * Math.PI * cutoff);
    const te = rate > 0 ? 1.0 / rate : 0.016;
    return 1.0 / (1.0 + tau / te);
  }

  filter(t, x) {
    const dt = Math.max(t - this.tPrev, 0.001);
    const rate = 1.0 / dt;

    const dx = (x - this.xPrev) / dt;
    const edx = this.dxPrev + this.alpha(rate, this.dCutoff) * (dx - this.dxPrev);

    const cutoff = this.minCutoff + this.beta * Math.abs(edx);
    const a = this.alpha(rate, cutoff);
    const xFiltered = this.xPrev + a * (x - this.xPrev);

    this.xPrev = xFiltered;
    this.dxPrev = edx;
    this.tPrev = t;
    return [xFiltered, edx];
  }

  reset(t0, x0) {
    this.xPrev = x0;
    this.dxPrev = 0;
    this.tPrev = t0;
  }
}

class PointFilter2D {
  constructor(minCutoff = 1.1, beta = 0.02) {
    this.fx = null;
    this.fy = null;
    this.minCutoff = minCutoff;
    this.beta = beta;
  }

  filter(t, x, y) {
    if (!this.fx || !this.fy) {
      this.fx = new OneEuroFilter(t, x, 0, this.minCutoff, this.beta);
      this.fy = new OneEuroFilter(t, y, 0, this.minCutoff, this.beta);
      return [x, y, 0, 0];
    }
    const [fx, vx] = this.fx.filter(t, x);
    const [fy, vy] = this.fy.filter(t, y);
    return [fx, fy, vx, vy];
  }

  reset() {
    this.fx = null;
    this.fy = null;
  }
}

// MediaPipe hand skeleton bone connections
const HAND_CONNECTIONS = [
  [0, 1], [1, 2], [2, 3], [3, 4],       // Thumb
  [0, 5], [5, 6], [6, 7], [7, 8],       // Index
  [5, 9], [9, 10], [10, 11], [11, 12],  // Middle
  [9, 13], [13, 14], [14, 15], [15, 16],// Ring
  [13, 17], [17, 18], [18, 19], [19, 20],// Pinky
  [0, 17]                               // Palm base
];

class WebHandTracker {
  constructor() {
    this.videoElement = null;
    this.cameraCanvas = null;
    this.camCtx = null;
    this.camera = null;
    this.hands = null;

    // Dual-hand state
    this.blades = [
      {
        id: 0,
        active: false,
        pos: null,
        velocity: [0, 0],
        confidence: 0,
        trail: [],
        filter: new PointFilter2D(1.1, 0.022),
        lastDetectionTime: 0,
        defaultColor: '#00f3ff', // Cyan (Right/Main hand)
        name: 'Hand 1'
      },
      {
        id: 1,
        active: false,
        pos: null,
        velocity: [0, 0],
        confidence: 0,
        trail: [],
        filter: new PointFilter2D(1.1, 0.022),
        lastDetectionTime: 0,
        defaultColor: '#ff007f', // Pink (Left/Second hand)
        name: 'Hand 2'
      }
    ];

    this.maxTrail = 20;
    this.fps = 0;
    this.lastFrameTime = performance.now();

    // Screen dimensions
    this.width = window.innerWidth;
    this.height = window.innerHeight;

    // Ergonomic active zone with generous margins so right edge never clamps/sticks
    this.ZONE_LEFT = 0.06;
    this.ZONE_RIGHT = 0.94;
    this.ZONE_TOP = 0.08;
    this.ZONE_BOTTOM = 0.90;

    // Mouse / Touch fallback state
    this.isMouseDown = false;
    this.mousePos = null;
    this.lastMousePos = null;
    this.lastMouseTime = 0;

    this.isCameraActive = false;
    this.cameraErrorMessage = null;
  }

  init(videoElement, cameraCanvas, canvasWidth, canvasHeight) {
    this.videoElement = videoElement;
    this.cameraCanvas = cameraCanvas;
    if (this.cameraCanvas) {
      this.camCtx = this.cameraCanvas.getContext('2d');
    }
    this.width = canvasWidth;
    this.height = canvasHeight;

    this.setupMouseTouchListeners();
    this.setupMediaPipe();
  }

  resize(w, h) {
    this.width = w;
    this.height = h;
  }

  setupMouseTouchListeners() {
    window.addEventListener('pointerdown', (e) => {
      this.isMouseDown = true;
      this.handlePointer(e);
    });

    window.addEventListener('pointermove', (e) => {
      if (this.isMouseDown) {
        this.handlePointer(e);
      }
    });

    window.addEventListener('pointerup', () => {
      this.isMouseDown = false;
      this.lastMousePos = null;
    });

    window.addEventListener('pointercancel', () => {
      this.isMouseDown = false;
      this.lastMousePos = null;
    });
  }

  handlePointer(e) {
    const now = performance.now();
    const x = e.clientX;
    const y = e.clientY;

    const blade0 = this.blades[0];
    if (this.lastMousePos) {
      const dt = Math.max((now - this.lastMouseTime) / 1000, 0.001);
      blade0.velocity = [(x - this.lastMousePos[0]) / dt, (y - this.lastMousePos[1]) / dt];
    } else {
      blade0.velocity = [0, 0];
    }

    this.lastMousePos = [x, y];
    this.lastMouseTime = now;

    // If no camera hands currently detected, use mouse for Blade 0
    if (!this.blades[0].active && !this.blades[1].active) {
      blade0.pos = [x, y];
      this.addTrailPoint(0, x, y, now);
    }
  }

  setupMediaPipe() {
    if (typeof Hands === 'undefined') {
      setTimeout(() => this.setupMediaPipe(), 800);
      return;
    }

    try {
      this.hands = new Hands({
        locateFile: (file) => `https://cdn.jsdelivr.net/npm/@mediapipe/hands/${file}`
      });

      // Track up to 2 hands for Dual-Wield Slicing
      this.hands.setOptions({
        maxNumHands: 2,
        modelComplexity: 1,
        minDetectionConfidence: 0.38,
        minTrackingConfidence: 0.38
      });

      this.hands.onResults((results) => this.onResults(results));
      this.startCamera();
    } catch (err) {
      console.error('[HandTracker] Failed to init MediaPipe:', err);
      this.cameraErrorMessage = err.message;
    }
  }

  startCamera() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      this.cameraErrorMessage = 'Webcam not supported. Mouse slicing is ready!';
      return;
    }

    if (typeof Camera !== 'undefined') {
      this.camera = new Camera(this.videoElement, {
        onFrame: async () => {
          if (this.hands) {
            await this.hands.send({ image: this.videoElement });
          }
        },
        width: 640,
        height: 480
      });

      this.camera.start().then(() => {
        this.isCameraActive = true;
        this.cameraErrorMessage = null;
        console.log('[HandTracker] Camera online (Dual-Hand Ready)');
      }).catch((err) => {
        console.warn('[HandTracker] Camera start warning:', err);
        this.cameraErrorMessage = 'Camera blocked/busy. Mouse mode ready!';
      });
    } else {
      navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 } })
        .then((stream) => {
          this.videoElement.srcObject = stream;
          this.videoElement.play();
          this.isCameraActive = true;
          const processFrame = async () => {
            if (this.videoElement.readyState >= 2 && this.hands) {
              await this.hands.send({ image: this.videoElement });
            }
            requestAnimationFrame(processFrame);
          };
          requestAnimationFrame(processFrame);
        })
        .catch((err) => {
          console.warn('[HandTracker] getUserMedia failed:', err);
          this.cameraErrorMessage = 'Camera unavailable. Mouse slice active!';
        });
    }
  }

  onResults(results) {
    const now = performance.now();
    const dt = Math.max((now - this.lastFrameTime) / 1000, 0.001);
    this.lastFrameTime = now;
    this.fps = Math.round(1 / dt);

    // Draw camera preview with glowing cyber skeleton
    this.drawSkeletonPreview(results);

    const handsList = results.multiHandLandmarks || [];
    const detectedCount = handsList.length;

    for (let i = 0; i < 2; i++) {
      const blade = this.blades[i];
      if (i < detectedCount) {
        blade.active = true;
        blade.lastDetectionTime = now;

        const landmarks = handsList[i];
        const tip = landmarks[8];   // Index tip
        const wrist = landmarks[0]; // Wrist

        // Mirror x
        const mirroredX = 1.0 - tip.x;
        const rawY = tip.y;

        // Soft non-linear mapping so moving to the right edge smoothly expands without sticking
        const spanX = this.ZONE_RIGHT - this.ZONE_LEFT;
        const spanY = this.ZONE_BOTTOM - this.ZONE_TOP;
        let normX = (mirroredX - this.ZONE_LEFT) / spanX;
        let normY = (rawY - this.ZONE_TOP) / spanY;

        normX = Math.max(0, Math.min(1, normX));
        normY = Math.max(0, Math.min(1, normY));

        const targetX = normX * this.width;
        const targetY = normY * this.height;

        // Apply 1€ Filter
        const [fx, fy, vx, vy] = blade.filter.filter(now / 1000, targetX, targetY);

        blade.pos = [fx, fy];
        blade.velocity = [vx, vy];
        blade.confidence = Math.max(0, Math.min(1, 1 - Math.abs(tip.z - wrist.z) * 2));
        this.addTrailPoint(i, fx, fy, now);
      } else {
        // Coasting grace period for fast motion blur
        const elapsed = now - blade.lastDetectionTime;
        if (elapsed <= 240 && blade.pos && (Math.abs(blade.velocity[0]) > 20 || Math.abs(blade.velocity[1]) > 20)) {
          const decay = 0.88;
          blade.velocity[0] *= decay;
          blade.velocity[1] *= decay;
          blade.pos[0] = Math.max(0, Math.min(this.width, blade.pos[0] + blade.velocity[0] * dt));
          blade.pos[1] = Math.max(0, Math.min(this.height, blade.pos[1] + blade.velocity[1] * dt));
          this.addTrailPoint(i, blade.pos[0], blade.pos[1], now);
        } else if (elapsed > 280) {
          blade.active = false;
          if (!this.isMouseDown || i > 0) {
            blade.pos = null;
            blade.velocity = [0, 0];
            blade.filter.reset();
            blade.trail = [];
          }
        }
      }
    }
  }

  drawSkeletonPreview(results) {
    if (!this.cameraCanvas || !this.camCtx) return;
    const ctx = this.camCtx;
    const w = this.cameraCanvas.width;
    const h = this.cameraCanvas.height;

    ctx.save();
    // Mirror video draw
    ctx.translate(w, 0);
    ctx.scale(-1, 1);
    if (this.videoElement && this.videoElement.readyState >= 2) {
      ctx.drawImage(this.videoElement, 0, 0, w, h);
    } else {
      ctx.fillStyle = '#0a1020';
      ctx.fillRect(0, 0, w, h);
    }

    // High-tech dark transparent cyber tint
    ctx.fillStyle = 'rgba(7, 12, 26, 0.45)';
    ctx.fillRect(0, 0, w, h);

    // Draw hand skeletons
    if (results.multiHandLandmarks) {
      const colors = ['#00f3ff', '#ff007f'];
      results.multiHandLandmarks.forEach((landmarks, handIdx) => {
        const color = colors[handIdx % colors.length];

        // Draw bone connections
        ctx.strokeStyle = color;
        ctx.lineWidth = 2.5;
        ctx.shadowColor = color;
        ctx.shadowBlur = 8;

        for (const [startIdx, endIdx] of HAND_CONNECTIONS) {
          const p1 = landmarks[startIdx];
          const p2 = landmarks[endIdx];
          ctx.beginPath();
          ctx.moveTo(p1.x * w, p1.y * h);
          ctx.lineTo(p2.x * w, p2.y * h);
          ctx.stroke();
        }

        // Draw joint points
        for (let j = 0; j < landmarks.length; j++) {
          const p = landmarks[j];
          ctx.fillStyle = j === 8 ? '#ffffff' : color; // Fingertip highlighted
          ctx.beginPath();
          ctx.arc(p.x * w, p.y * h, j === 8 ? 5 : 3, 0, Math.PI * 2);
          ctx.fill();
        }
      });
    }

    ctx.restore();
  }

  addTrailPoint(bladeIdx, x, y, t) {
    const blade = this.blades[bladeIdx];
    blade.trail.push({ x, y, t });
    if (blade.trail.length > this.maxTrail) {
      blade.trail.shift();
    }
  }

  getAllBladeSegments() {
    const allSegments = [];
    for (let b = 0; b < this.blades.length; b++) {
      const blade = this.blades[b];
      if (blade.trail.length >= 2) {
        const recent = blade.trail.slice(-Math.min(6, blade.trail.length));
        for (let i = 0; i < recent.length - 1; i++) {
          allSegments.push({
            bladeId: b,
            p1: { x: recent[i].x, y: recent[i].y },
            p2: { x: recent[i + 1].x, y: recent[i + 1].y }
          });
        }
      }
    }
    return allSegments;
  }
}

window.handTracker = new WebHandTracker();
