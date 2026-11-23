# Fruit Ninja CV - Cyber Neon Edition

A futuristic, touchless computer-vision arcade game controlled with your webcam hand gestures or mouse. Slice fruit with your index finger, avoid bombs, build combos, equip neon blade skins, and inspect real-time gesture telemetry!

Now available in **two editions**:
1. 🌐 **Cyber Web Edition (JavaScript + CSS3 + HTML5 Canvas)** — Runs directly in your browser with hardware-accelerated 60 FPS rendering, dual-hand tracking, a side spectator vision dock, screen splatter decals, and a procedural Web Audio API synthesizer.
2. 🐍 **Desktop Python Edition (Pygame + OpenCV + MediaPipe Tasks)** — Native desktop application with 1€ adaptive filtering and low-latency slicing.

📄 **Full Project Documentation PDF**: [Fruit_Ninja_CV_Documentation.pdf](Fruit_Ninja_CV_Documentation.pdf) (7-page comprehensive architecture, mathematical signal processing, feature breakdown, and 6-member group presentation guide).

---

## 🌟 Key Features

- **Zero-Latency Hand Tracking**: Powered by the **One Euro Filter (1€ Filter)**, eliminating hand jitter while preserving instantaneous response during aggressive slices.
- **Ergonomic Soft-Edge Mapping**: Custom non-linear boundary translation (`[0.06, 0.94]`) eliminates edge-clamping bugs so your hand never gets stuck on the right/left boundaries.
- **Dedicated Side Vision Dock**: Mirrored front camera preview with a live 21-node neon cybernetic 3D skeletal overlay visible on the side for evaluators and presentation audiences.
- **Dual-Wielding 2-Hand Tracking**: Slice concurrently with both hands (Dominant Hand = Cyan/Custom, Off-Hand = Plasma Pink).
- **Blade Customization System**: 5 selectable blade skins (Cyber Cyan, Plasma Pink, Solar Gold, Matrix Emerald, Prism Rainbow).
- **Screen Glass Splatter Decals**: Realistic organic juice splatters that drip down the screen glass and evaporate.
- **Giant Frenzy Boss Watermelon**: 18-HP multi-hit bonus boss event with a glowing radial health gauge and spark burst finale.
- **Spatial Slicing Heatmap & Telemetry**: Click `📊 ANALYTICS` or press <kbd>H</kbd> to inspect swipe velocity, accuracy %, and a 2D spatial interaction heatmap.
- **Procedural Web Audio Engine**: 100% code-synthesized swooshes, splats, combo chimes, and explosions using the Web Audio API with zero external media files.

---

## 🌐 1. Cyber Web Edition (JavaScript + CSS + Canvas)

### How to Run:
- **Option A (One-Click)**: Double-click **`start_web.bat`** to start the local web server and open your default browser automatically.
- **Option B (Terminal)**:
  ```bash
  python web/server.py
  ```
  Then open `http://localhost:8080/index.html` in Chrome, Edge, or Brave.

---

## 🐍 2. Desktop Python Edition (Pygame + OpenCV)

### How to Run:
- Double-click **`run_game.bat`**, or run:
  ```bash
  python game_engine.py
  ```

---

## 🎮 Controls & Hotkeys

- **Webcam Hand Gestures**: Raise your hand(s) to the webcam; slice by swiping your index fingertip across the targets.
- **Mouse / Touch Fallback**: Click and drag across the screen to slice anytime.
- **Telemetry Modal**: Press <kbd>H</kbd> or click `📊 ANALYTICS` to toggle the performance metrics & slice density heatmap.
- **Camera Dock**: Click `📷 HIDE/SHOW CAM` on the HUD to minimize/restore the side vision sensor.
- **Modes**:
  - **Classic**: 3 Lives, bombs active, endless scaling waves.
  - **Arcade**: 60-second high score frenzy with timed combos and bonus fruits.
  - **Zen**: Pure fruit-slicing relaxation with no bombs or lives lost.
  - **Survival**: 1 Life, hyper-speed fruit launches.

---

## 👥 6-Member Group Project Presentation Guide

Detailed slide topics and technical ownership for team presentations:
1. **Member 1 (Project Lead & CV Pipeline)**: MediaPipe 3D Hand Mesh & 21-Landmark Geometry.
2. **Member 2 (Signal Processing & Tracking)**: One Euro Filter formulation, tremor suppression & edge remapping.
3. **Member 3 (Physics & Collision Engine)**: Segment-circle intersection tests, trajectory gravity & Frenzy Boss state machine.
4. **Member 4 (UI/UX & Side Spectator Dock)**: Glassmorphism UI, side camera skeleton overlay & blade skin customization.
5. **Member 5 (Visual Decals & Audio Engine)**: Viscous glass splatters, particle shockwaves & procedural Web Audio API synthesis.
6. **Member 6 (Telemetry Analytics & Architecture)**: Spatial density heatmap, accuracy telemetry & dual-platform integration.
