/**
 * Fruit Ninja CV - Cyber Neon Web Edition
 * Full Canvas 2D game loop, dual-hand slicing mechanics, blade skins,
 * screen splatter decals, frenzy bonus fruit, and live analytics heatmap.
 */

const FRUIT_TYPES = {
  watermelon: { name: 'Watermelon', radius: 46, points: 10, body: '#1fb854', flesh: '#e62447', seed: '#111', juice: '#ff3366' },
  apple:      { name: 'Apple',      radius: 40, points: 10, body: '#e02838', flesh: '#fff6e5', seed: '#4a2511', juice: '#ff4d5a' },
  orange:     { name: 'Orange',     radius: 42, points: 10, body: '#ff8800', flesh: '#ffa633', seed: '#ffffff', juice: '#ff9900' },
  lemon:      { name: 'Lemon',      radius: 38, points: 10, body: '#ffe600', flesh: '#fff266', seed: '#ffffff', juice: '#ffea33' },
  kiwi:       { name: 'Kiwi',       radius: 36, points: 10, body: '#739926', flesh: '#a6d940', seed: '#222', juice: '#99e633' },
  strawberry: { name: 'Strawberry', radius: 34, points: 10, body: '#f01e44', flesh: '#ff6680', seed: '#ffe680', juice: '#ff2650' },
  golden:     { name: 'Golden',     radius: 44, points: 40, body: '#ffcc00', flesh: '#fff080', seed: '#ffffff', juice: '#ffe633', isBonus: true },
  frozen:     { name: 'Frozen',     radius: 42, points: 15, body: '#00f3ff', flesh: '#b3f8ff', seed: '#ffffff', juice: '#00f3ff', isBonus: true },
  rainbow:    { name: 'Rainbow',    radius: 44, points: 50, body: '#ff00cc', flesh: '#00f3ff', seed: '#ffffff', juice: '#ff00ff', isBonus: true }
};

const BLADE_SKINS = {
  CYAN: {
    name: 'Cyber Cyan',
    glow: '#00f3ff',
    layers: [
      { width: 22, color: 'rgba(0, 243, 255, 0.15)' },
      { width: 14, color: 'rgba(157, 0, 255, 0.35)' },
      { width: 7,  color: 'rgba(0, 243, 255, 0.75)' },
      { width: 3,  color: '#ffffff' }
    ]
  },
  PINK: {
    name: 'Plasma Pink',
    glow: '#ff007f',
    layers: [
      { width: 22, color: 'rgba(255, 0, 127, 0.15)' },
      { width: 14, color: 'rgba(255, 0, 220, 0.35)' },
      { width: 7,  color: 'rgba(255, 0, 127, 0.75)' },
      { width: 3,  color: '#ffffff' }
    ]
  },
  GOLD: {
    name: 'Solar Gold',
    glow: '#ffcc00',
    layers: [
      { width: 22, color: 'rgba(255, 204, 0, 0.15)' },
      { width: 14, color: 'rgba(255, 128, 0, 0.35)' },
      { width: 7,  color: 'rgba(255, 204, 0, 0.75)' },
      { width: 3,  color: '#ffffff' }
    ]
  },
  GREEN: {
    name: 'Matrix Emerald',
    glow: '#00ff66',
    layers: [
      { width: 22, color: 'rgba(0, 255, 102, 0.15)' },
      { width: 14, color: 'rgba(0, 200, 80, 0.35)' },
      { width: 7,  color: 'rgba(0, 255, 102, 0.75)' },
      { width: 3,  color: '#ffffff' }
    ]
  },
  RAINBOW: {
    name: 'Rainbow Prism',
    glow: '#ff00ff',
    layers: [
      { width: 22, color: 'rgba(255, 0, 255, 0.18)' },
      { width: 14, color: 'rgba(0, 243, 255, 0.38)' },
      { width: 7,  color: 'rgba(255, 255, 0, 0.75)' },
      { width: 3,  color: '#ffffff' }
    ]
  }
};

class Particle {
  constructor(x, y, color, vx, vy, size = 6, life = 0.6) {
    this.x = x;
    this.y = y;
    this.color = color;
    this.vx = vx;
    this.vy = vy;
    this.size = size;
    this.life = life;
    this.age = 0;
  }

  update(dt) {
    this.age += dt;
    this.vy += 900 * dt;
    this.vx *= 0.98;
    this.x += this.vx * dt;
    this.y += this.vy * dt;
  }

  draw(ctx) {
    const alpha = Math.max(0, 1 - this.age / this.life);
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.fillStyle = this.color;
    ctx.beginPath();
    ctx.arc(this.x, this.y, Math.max(1, this.size * alpha), 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }
}

class ScreenSplat {
  constructor(x, y, color) {
    this.x = x;
    this.y = y;
    this.color = color;
    this.radius = 18 + Math.random() * 22;
    this.dripY = 0;
    this.dripSpeed = 15 + Math.random() * 30;
    this.age = 0;
    this.maxAge = 3.2 + Math.random() * 1.0;
    this.droplets = [];
    for (let i = 0; i < 4; i++) {
      this.droplets.push({
        ox: (Math.random() - 0.5) * this.radius * 1.5,
        oy: (Math.random() - 0.5) * this.radius * 1.5,
        r: 3 + Math.random() * 5
      });
    }
  }

  update(dt) {
    this.age += dt;
    if (this.dripY < 45) {
      this.dripY += this.dripSpeed * dt;
    }
  }

  draw(ctx) {
    const alpha = Math.max(0, 1 - (this.age / this.maxAge) ** 1.5) * 0.45;
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.fillStyle = this.color;

    // Main splatter pool
    ctx.beginPath();
    ctx.arc(this.x, this.y, this.radius, 0, Math.PI * 2);
    ctx.fill();

    // Drip trickle running down glass
    ctx.beginPath();
    ctx.ellipse(this.x, this.y + this.dripY, this.radius * 0.35, this.radius * 0.8 + this.dripY * 0.5, 0, 0, Math.PI * 2);
    ctx.fill();

    // Droplets around splatter
    for (const d of this.droplets) {
      ctx.beginPath();
      ctx.arc(this.x + d.ox, this.y + d.oy + this.dripY * 0.5, d.r, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }
}

class FruitHalf {
  constructor(x, y, vx, vy, fruitType, angle, splitAngle, side) {
    this.x = x;
    this.y = y;
    this.fruit = fruitType;
    this.angle = angle;
    this.splitAngle = splitAngle;
    this.side = side; // -1 or 1

    const perpAngle = splitAngle + (side * Math.PI / 2);
    const pushSpeed = 160 + Math.random() * 80;
    this.vx = vx + Math.cos(perpAngle) * pushSpeed;
    this.vy = vy + Math.sin(perpAngle) * pushSpeed;
    this.spin = (side * 6 + (Math.random() - 0.5) * 4);
    this.alive = true;
    this.age = 0;
  }

  update(dt) {
    this.age += dt;
    this.vy += 1100 * dt;
    this.x += this.vx * dt;
    this.y += this.vy * dt;
    this.angle += this.spin * dt;
    if (this.y > window.innerHeight + 100) {
      this.alive = false;
    }
  }

  draw(ctx) {
    ctx.save();
    ctx.translate(this.x, this.y);
    ctx.rotate(this.angle);

    ctx.beginPath();
    ctx.arc(0, 0, this.fruit.radius, -Math.PI / 2, Math.PI / 2);
    ctx.closePath();
    ctx.fillStyle = this.fruit.body;
    ctx.fill();

    ctx.beginPath();
    ctx.arc(0, 0, this.fruit.radius * 0.75, -Math.PI / 2, Math.PI / 2);
    ctx.closePath();
    ctx.fillStyle = this.fruit.flesh;
    ctx.fill();

    ctx.restore();
  }
}

class FruitObject {
  constructor(canvasW, canvasH) {
    const types = Object.keys(FRUIT_TYPES);
    const rand = Math.random();
    let selectedType = 'watermelon';

    if (rand < 0.05) selectedType = 'rainbow';
    else if (rand < 0.12) selectedType = 'golden';
    else if (rand < 0.20) selectedType = 'frozen';
    else selectedType = types[Math.floor(Math.random() * (types.length - 3))];

    this.fruit = FRUIT_TYPES[selectedType];
    this.x = canvasW * 0.15 + Math.random() * (canvasW * 0.7);
    this.y = canvasH + 60;

    const targetX = canvasW * 0.3 + Math.random() * (canvasW * 0.4);
    const flightTime = 1.6 + Math.random() * 0.4;
    this.vx = (targetX - this.x) / flightTime;
    this.vy = -(880 + Math.random() * 320);

    this.angle = Math.random() * Math.PI * 2;
    this.spin = (Math.random() - 0.5) * 4;
    this.alive = true;
    this.sliced = false;
    this.missed = false;
  }

  update(dt, canvasH) {
    this.vy += 980 * dt;
    this.x += this.vx * dt;
    this.y += this.vy * dt;
    this.angle += this.spin * dt;

    if (this.y > canvasH + 80 && this.vy > 0) {
      this.alive = false;
      this.missed = true;
    }
  }

  draw(ctx) {
    ctx.save();
    ctx.translate(this.x, this.y);
    ctx.rotate(this.angle);

    if (this.fruit.isBonus) {
      ctx.shadowColor = this.fruit.juice;
      ctx.shadowBlur = 18;
    }

    ctx.fillStyle = this.fruit.body;
    ctx.beginPath();
    ctx.arc(0, 0, this.fruit.radius, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = this.fruit.flesh;
    ctx.beginPath();
    ctx.arc(0, 0, this.fruit.radius * 0.75, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = 'rgba(255, 255, 255, 0.45)';
    ctx.beginPath();
    ctx.arc(-this.fruit.radius * 0.32, -this.fruit.radius * 0.32, this.fruit.radius * 0.22, 0, Math.PI * 2);
    ctx.fill();

    ctx.restore();
  }

  intersects(p1, p2) {
    const r = this.fruit.radius + 15;
    const dx = p2.x - p1.x;
    const dy = p2.y - p1.y;
    const lenSq = dx * dx + dy * dy;

    if (lenSq === 0) {
      const distSq = (this.x - p1.x) ** 2 + (this.y - p1.y) ** 2;
      return distSq <= r * r;
    }

    const t = Math.max(0, Math.min(1, ((this.x - p1.x) * dx + (this.y - p1.y) * dy) / lenSq));
    const nearestX = p1.x + t * dx;
    const nearestY = p1.y + t * dy;
    return ((this.x - nearestX) ** 2 + (this.y - nearestY) ** 2) <= r * r;
  }
}

class GiantFrenzyFruit {
  constructor(canvasW, canvasH) {
    this.x = canvasW * 0.5;
    this.y = canvasH + 90;
    this.targetY = canvasH * 0.38;
    this.radius = 82;
    this.hp = 18;
    this.maxHp = 18;
    this.alive = true;
    this.sliced = false;
    this.angle = 0;
    this.scale = 1.0;
    this.shake = 0;
    this.lifespan = 4.2;
    this.age = 0;
  }

  update(dt) {
    this.age += dt;
    this.angle += 1.2 * dt;
    this.shake = Math.max(0, this.shake - dt * 25);

    // Float into center
    if (this.y > this.targetY) {
      this.y += (this.targetY - this.y) * 4.0 * dt;
    } else {
      this.y += Math.sin(this.age * 4) * 0.8;
    }

    if (this.age > this.lifespan) {
      this.alive = false;
    }
  }

  draw(ctx) {
    ctx.save();
    const ox = (Math.random() - 0.5) * this.shake;
    const oy = (Math.random() - 0.5) * this.shake;
    ctx.translate(this.x + ox, this.y + oy);
    ctx.rotate(this.angle);

    // Giant Golden Aura
    ctx.shadowColor = '#ffcc00';
    ctx.shadowBlur = 28;

    ctx.fillStyle = '#ffcc00';
    ctx.beginPath();
    ctx.arc(0, 0, this.radius, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = '#fff4a3';
    ctx.beginPath();
    ctx.arc(0, 0, this.radius * 0.78, 0, Math.PI * 2);
    ctx.fill();

    // Health ring
    ctx.restore();
    ctx.save();
    ctx.translate(this.x, this.y);
    ctx.lineWidth = 6;
    ctx.strokeStyle = 'rgba(255, 204, 0, 0.3)';
    ctx.beginPath();
    ctx.arc(0, 0, this.radius + 14, 0, Math.PI * 2);
    ctx.stroke();

    ctx.strokeStyle = '#00f3ff';
    ctx.beginPath();
    ctx.arc(0, 0, this.radius + 14, -Math.PI / 2, -Math.PI / 2 + (Math.PI * 2 * (this.hp / this.maxHp)));
    ctx.stroke();

    // Hit count label
    ctx.font = 'bold 20px "Segoe UI", sans-serif';
    ctx.fillStyle = '#ffffff';
    ctx.textAlign = 'center';
    ctx.shadowColor = '#000';
    ctx.shadowBlur = 8;
    ctx.fillText(`SLASH! (${this.hp})`, 0, 8);
    ctx.restore();
  }

  intersects(p1, p2) {
    const r = this.radius + 15;
    const dx = p2.x - p1.x;
    const dy = p2.y - p1.y;
    const lenSq = dx * dx + dy * dy;
    if (lenSq === 0) return false;

    const t = Math.max(0, Math.min(1, ((this.x - p1.x) * dx + (this.y - p1.y) * dy) / lenSq));
    const nearestX = p1.x + t * dx;
    const nearestY = p1.y + t * dy;
    return ((this.x - nearestX) ** 2 + (this.y - nearestY) ** 2) <= r * r;
  }
}

class BombObject {
  constructor(canvasW, canvasH) {
    this.x = canvasW * 0.2 + Math.random() * (canvasW * 0.6);
    this.y = canvasH + 60;
    const targetX = canvasW * 0.3 + Math.random() * (canvasW * 0.4);
    this.vx = (targetX - this.x) / 1.8;
    this.vy = -(850 + Math.random() * 260);

    this.radius = 38;
    this.angle = 0;
    this.spin = (Math.random() - 0.5) * 3;
    this.alive = true;
    this.sliced = false;
  }

  update(dt, canvasH) {
    this.vy += 980 * dt;
    this.x += this.vx * dt;
    this.y += this.vy * dt;
    this.angle += this.spin * dt;

    if (this.y > canvasH + 80 && this.vy > 0) {
      this.alive = false;
    }
  }

  draw(ctx) {
    ctx.save();
    ctx.translate(this.x, this.y);
    ctx.rotate(this.angle);

    ctx.fillStyle = '#1a1d2e';
    ctx.strokeStyle = '#ff0055';
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.arc(0, 0, this.radius, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    ctx.strokeStyle = '#ff0055';
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(-12, -12);
    ctx.lineTo(12, 12);
    ctx.moveTo(12, -12);
    ctx.lineTo(-12, 12);
    ctx.stroke();

    ctx.fillStyle = Math.random() > 0.5 ? '#ffcc00' : '#ff3300';
    ctx.beginPath();
    ctx.arc(0, -this.radius - 8, 5 + Math.random() * 4, 0, Math.PI * 2);
    ctx.fill();

    ctx.restore();
  }

  intersects(p1, p2) {
    const r = this.radius + 10;
    const dx = p2.x - p1.x;
    const dy = p2.y - p1.y;
    const lenSq = dx * dx + dy * dy;
    if (lenSq === 0) return false;

    const t = Math.max(0, Math.min(1, ((this.x - p1.x) * dx + (this.y - p1.y) * dy) / lenSq));
    const nearestX = p1.x + t * dx;
    const nearestY = p1.y + t * dy;
    return ((this.x - nearestX) ** 2 + (this.y - nearestY) ** 2) <= r * r;
  }
}

class FruitNinjaGame {
  constructor() {
    this.canvas = document.getElementById('gameCanvas');
    this.ctx = this.canvas.getContext('2d');

    this.state = 'MENU';
    this.mode = 'CLASSIC';
    this.currentSkin = 'CYAN';

    this.score = 0;
    this.highScore = parseInt(localStorage.getItem('fn_cv_highscore') || '0', 10);
    this.lives = 3;
    this.combo = 0;
    this.bestCombo = 0;
    this.comboTimer = 0;
    this.comboWindow = 0.55;

    // Entities
    this.fruits = [];
    this.fruitHalves = [];
    this.bombs = [];
    this.particles = [];
    this.screenSplats = [];
    this.scorePopups = [];
    this.giantFrenzy = null;

    // Telemetry & Analytics
    this.totalFruitsSpawned = 0;
    this.totalFruitsSliced = 0;
    this.sliceHistory = []; // {x, y}
    this.speedSamples = [];

    this.spawnTimer = 0;
    this.spawnInterval = 1.35;
    this.slowMoTimer = 0;
    this.screenShake = 0;

    this.initCanvasSize();
    window.addEventListener('resize', () => this.initCanvasSize());

    this.setupUIListeners();
    this.lastTime = performance.now();
    requestAnimationFrame((t) => this.gameLoop(t));
  }

  initCanvasSize() {
    this.width = window.innerWidth;
    this.height = window.innerHeight;
    this.canvas.width = this.width;
    this.canvas.height = this.height;
    if (window.handTracker) {
      window.handTracker.resize(this.width, this.height);
    }
  }

  setupUIListeners() {
    // Mode selector
    document.querySelectorAll('.mode-btn').forEach((btn) => {
      btn.addEventListener('click', (e) => {
        document.querySelectorAll('.mode-btn').forEach((b) => b.classList.remove('active'));
        e.target.classList.add('active');
        this.mode = e.target.dataset.mode;
        window.soundEngine.playClick();
      });
    });

    // Blade Skin selector
    document.querySelectorAll('.skin-btn').forEach((btn) => {
      btn.addEventListener('click', (e) => {
        document.querySelectorAll('.skin-btn').forEach((b) => b.classList.remove('active'));
        e.target.classList.add('active');
        this.currentSkin = e.target.dataset.skin;
        window.soundEngine.playSkinSwap();
      });
    });

    // Start / Retry buttons
    document.getElementById('startBtn').addEventListener('click', () => {
      window.soundEngine.ensureContext();
      window.soundEngine.playClick();
      this.startGame();
    });

    document.getElementById('retryBtn').addEventListener('click', () => {
      window.soundEngine.ensureContext();
      window.soundEngine.playClick();
      this.startGame();
    });

    // Analytics toggle button / key
    const analyticsBtn = document.getElementById('analyticsBtn');
    if (analyticsBtn) {
      analyticsBtn.addEventListener('click', () => this.toggleAnalyticsModal());
    }
    const closeAnalyticsBtn = document.getElementById('closeAnalyticsBtn');
    if (closeAnalyticsBtn) {
      closeAnalyticsBtn.addEventListener('click', () => this.toggleAnalyticsModal());
    }

    window.addEventListener('keydown', (e) => {
      if (e.key === 'h' || e.key === 'H') {
        this.toggleAnalyticsModal();
      }
    });

    // Mute button
    const muteBtn = document.getElementById('muteBtn');
    if (muteBtn) {
      muteBtn.addEventListener('click', () => {
        const isMuted = window.soundEngine.toggleMute();
        muteBtn.textContent = isMuted ? '🔇' : '🔊';
      });
    }

    // Side Camera Dock toggle
    const camToggleBtn = document.getElementById('camToggleBtn');
    const sideDock = document.getElementById('sideCamDock');
    if (camToggleBtn && sideDock) {
      camToggleBtn.addEventListener('click', () => {
        sideDock.classList.toggle('hidden');
        camToggleBtn.textContent = sideDock.classList.contains('hidden') ? '📷 SHOW CAM' : '📷 HIDE CAM';
      });
    }
  }

  toggleAnalyticsModal() {
    const modal = document.getElementById('analyticsModal');
    if (!modal) return;
    const isHidden = modal.classList.toggle('hidden');
    if (!isHidden) {
      this.renderAnalyticsData();
    }
  }

  renderAnalyticsData() {
    const accuracy = this.totalFruitsSpawned > 0
      ? Math.round((this.totalFruitsSliced / this.totalFruitsSpawned) * 100)
      : 100;
    const avgSpeed = this.speedSamples.length > 0
      ? Math.round(this.speedSamples.reduce((a, b) => a + b, 0) / this.speedSamples.length)
      : 0;

    document.getElementById('statAccuracy').textContent = `${accuracy}%`;
    document.getElementById('statAvgSpeed').textContent = `${avgSpeed} px/s`;
    document.getElementById('statTotalSliced').textContent = this.totalFruitsSliced;
    document.getElementById('statTotalSpawned').textContent = this.totalFruitsSpawned;

    // Render Heatmap on modal canvas
    const heatCanvas = document.getElementById('heatmapCanvas');
    if (heatCanvas) {
      const hCtx = heatCanvas.getContext('2d');
      hCtx.fillStyle = '#060a16';
      hCtx.fillRect(0, 0, heatCanvas.width, heatCanvas.height);

      const scaleX = heatCanvas.width / this.width;
      const scaleY = heatCanvas.height / this.height;

      // Draw trajectory points as glowing heatmap spots
      this.sliceHistory.slice(-180).forEach((pt) => {
        const radGrad = hCtx.createRadialGradient(
          pt.x * scaleX, pt.y * scaleY, 0,
          pt.x * scaleX, pt.y * scaleY, 18
        );
        radGrad.addColorStop(0, 'rgba(0, 243, 255, 0.45)');
        radGrad.addColorStop(0.5, 'rgba(255, 0, 127, 0.25)');
        radGrad.addColorStop(1, 'rgba(0, 0, 0, 0)');
        hCtx.fillStyle = radGrad;
        hCtx.beginPath();
        hCtx.arc(pt.x * scaleX, pt.y * scaleY, 18, 0, Math.PI * 2);
        hCtx.fill();
      });
    }
  }

  startGame() {
    this.score = 0;
    this.combo = 0;
    this.bestCombo = 0;
    this.fruits = [];
    this.fruitHalves = [];
    this.bombs = [];
    this.particles = [];
    this.screenSplats = [];
    this.scorePopups = [];
    this.giantFrenzy = null;

    this.totalFruitsSpawned = 0;
    this.totalFruitsSliced = 0;
    this.sliceHistory = [];
    this.speedSamples = [];

    this.lives = this.mode === 'SURVIVAL' ? 1 : (this.mode === 'ZEN' ? 999 : 3);
    this.spawnTimer = 0;
    this.spawnInterval = 1.35;
    this.state = 'PLAYING';

    document.getElementById('startModal').classList.add('hidden');
    document.getElementById('gameOverModal').classList.add('hidden');
    const analytics = document.getElementById('analyticsModal');
    if (analytics) analytics.classList.add('hidden');

    this.updateHUD();
  }

  gameOver() {
    this.state = 'GAMEOVER';
    window.soundEngine.playBomb();

    if (this.score > this.highScore) {
      this.highScore = this.score;
      localStorage.setItem('fn_cv_highscore', this.highScore);
    }

    document.getElementById('finalScore').textContent = this.score.toLocaleString();
    document.getElementById('finalBestCombo').textContent = `x${this.bestCombo}`;
    document.getElementById('finalHighScore').textContent = this.highScore.toLocaleString();
    document.getElementById('gameOverModal').classList.remove('hidden');
  }

  spawnWave() {
    // Chance to spawn Giant Frenzy Fruit on combo milestones
    if (!this.giantFrenzy && (this.combo >= 6 || (this.score > 200 && Math.random() < 0.12))) {
      this.giantFrenzy = new GiantFrenzyFruit(this.width, this.height);
      window.soundEngine.playFrenzyStart();
      this.scorePopups.push({ text: 'FRENZY EVENT!', x: this.width / 2, y: this.height * 0.22, color: '#ffcc00', age: 0 });
      return;
    }

    const waveCount = 1 + Math.floor(Math.random() * 3);
    this.totalFruitsSpawned += waveCount;

    for (let i = 0; i < waveCount; i++) {
      setTimeout(() => {
        if (this.state === 'PLAYING') {
          this.fruits.push(new FruitObject(this.width, this.height));
        }
      }, i * 160);
    }

    if ((this.mode === 'CLASSIC' || this.mode === 'SURVIVAL') && Math.random() < 0.28) {
      setTimeout(() => {
        if (this.state === 'PLAYING') {
          this.bombs.push(new BombObject(this.width, this.height));
        }
      }, waveCount * 120);
    }
  }

  sliceFruit(fruit, cutAngle) {
    fruit.sliced = true;
    fruit.alive = false;
    this.score += fruit.fruit.points;
    this.totalFruitsSliced++;

    window.soundEngine.playSlice();
    window.soundEngine.playSplat();

    // Spawn screen glass splatter decal
    if (Math.random() < 0.6) {
      this.screenSplats.push(new ScreenSplat(fruit.x, fruit.y, fruit.fruit.juice));
      if (this.screenSplats.length > 8) this.screenSplats.shift();
    }

    // Split fruit into halves
    this.fruitHalves.push(new FruitHalf(fruit.x, fruit.y, fruit.vx, fruit.vy, fruit.fruit, fruit.angle, cutAngle, -1));
    this.fruitHalves.push(new FruitHalf(fruit.x, fruit.y, fruit.vx, fruit.vy, fruit.fruit, fruit.angle, cutAngle, 1));

    // Juice splash particles
    for (let i = 0; i < 28; i++) {
      const speed = 120 + Math.random() * 380;
      const angle = Math.random() * Math.PI * 2;
      this.particles.push(new Particle(
        fruit.x, fruit.y, fruit.fruit.juice,
        Math.cos(angle) * speed, Math.sin(angle) * speed,
        4 + Math.random() * 8, 0.4 + Math.random() * 0.4
      ));
    }

    // Special bonus items
    if (fruit.fruit.name === 'Frozen') {
      this.slowMoTimer = 3.5;
      this.scorePopups.push({ text: 'FREEZE!', x: fruit.x, y: fruit.y, color: '#00f3ff', age: 0 });
    } else if (fruit.fruit.name === 'Golden') {
      this.scorePopups.push({ text: '+40 GOLD', x: fruit.x, y: fruit.y, color: '#ffcc00', age: 0 });
    } else if (fruit.fruit.name === 'Rainbow') {
      this.scorePopups.push({ text: '+50 RAINBOW', x: fruit.x, y: fruit.y, color: '#ff00ff', age: 0 });
    }
  }

  hitBomb(bomb) {
    bomb.sliced = true;
    bomb.alive = false;
    this.screenShake = 22;

    for (let i = 0; i < 60; i++) {
      const angle = Math.random() * Math.PI * 2;
      const speed = 150 + Math.random() * 600;
      this.particles.push(new Particle(
        bomb.x, bomb.y, Math.random() > 0.5 ? '#ff0055' : '#ffcc00',
        Math.cos(angle) * speed, Math.sin(angle) * speed,
        6 + Math.random() * 10, 0.6 + Math.random() * 0.4
      ));
    }

    this.gameOver();
  }

  checkSlices(segments) {
    if (!segments || segments.length === 0) return;

    let slicedThisFrame = 0;

    for (const seg of segments) {
      const p1 = seg.p1;
      const p2 = seg.p2;
      const cutAngle = Math.atan2(p2.y - p1.y, p2.x - p1.x);

      // Record telemetry
      this.sliceHistory.push({ x: p2.x, y: p2.y });
      const speed = Math.hypot(p2.x - p1.x, p2.y - p1.y) * 60;
      this.speedSamples.push(speed);
      if (this.speedSamples.length > 100) this.speedSamples.shift();

      // Check Giant Frenzy Fruit
      if (this.giantFrenzy && this.giantFrenzy.alive && this.giantFrenzy.intersects(p1, p2)) {
        this.giantFrenzy.hp--;
        this.giantFrenzy.shake = 16;
        this.score += 5;
        window.soundEngine.playFrenzyHit();

        for (let i = 0; i < 8; i++) {
          this.particles.push(new Particle(
            p2.x, p2.y, '#ffcc00',
            (Math.random() - 0.5) * 400, (Math.random() - 0.5) * 400, 6, 0.3
          ));
        }

        if (this.giantFrenzy.hp <= 0) {
          this.giantFrenzy.alive = false;
          this.score += 100;
          this.scorePopups.push({ text: '+100 FRENZY CLEAR!', x: this.giantFrenzy.x, y: this.giantFrenzy.y, color: '#ffcc00', age: 0 });
          window.soundEngine.playCombo(6);
          this.giantFrenzy = null;
        }
      }

      // Check fruits
      for (const fruit of this.fruits) {
        if (fruit.alive && !fruit.sliced && fruit.intersects(p1, p2)) {
          this.sliceFruit(fruit, cutAngle);
          slicedThisFrame++;
        }
      }

      // Check bombs
      for (const bomb of this.bombs) {
        if (bomb.alive && !bomb.sliced && bomb.intersects(p1, p2)) {
          this.hitBomb(bomb);
          return;
        }
      }
    }

    if (slicedThisFrame > 0) {
      this.combo += slicedThisFrame;
      this.comboTimer = this.comboWindow;
      this.bestCombo = Math.max(this.bestCombo, this.combo);

      if (this.combo >= 2) {
        window.soundEngine.playCombo(this.combo);
        const comboBonus = this.combo * 5;
        this.score += comboBonus;
        this.scorePopups.push({
          text: `COMBO x${this.combo} (+${comboBonus})`,
          x: this.width / 2,
          y: this.height * 0.35,
          color: '#ffcc00',
          age: 0
        });
      }
    }
  }

  update(dt) {
    const simDt = dt * (this.slowMoTimer > 0 ? 0.38 : 1.0);
    this.slowMoTimer = Math.max(0, this.slowMoTimer - dt);
    this.screenShake = Math.max(0, this.screenShake - dt * 40);

    if (this.comboTimer > 0) {
      this.comboTimer -= dt;
      if (this.comboTimer <= 0) {
        this.combo = 0;
      }
    }

    if (this.state === 'PLAYING') {
      this.spawnTimer += dt;
      if (this.spawnTimer >= this.spawnInterval) {
        this.spawnTimer = 0;
        this.spawnWave();
        this.spawnInterval = Math.max(0.65, this.spawnInterval * 0.992);
      }

      // Dual-hand slice collisions
      if (window.handTracker) {
        const segments = window.handTracker.getAllBladeSegments();
        this.checkSlices(segments);
      }
    }

    // Update Giant Frenzy Fruit
    if (this.giantFrenzy) {
      this.giantFrenzy.update(simDt);
      if (!this.giantFrenzy.alive) this.giantFrenzy = null;
    }

    // Update fruits
    for (const f of this.fruits) {
      f.update(simDt, this.height);
      if (f.missed && this.state === 'PLAYING' && this.mode !== 'ZEN') {
        window.soundEngine.playMiss();
        this.lives--;
        this.updateHUD();
        if (this.lives <= 0) {
          this.gameOver();
        }
      }
    }
    this.fruits = this.fruits.filter((f) => f.alive);

    // Update fruit halves
    for (const h of this.fruitHalves) {
      h.update(simDt);
    }
    this.fruitHalves = this.fruitHalves.filter((h) => h.alive);

    // Update bombs
    for (const b of this.bombs) {
      b.update(simDt, this.height);
    }
    this.bombs = this.bombs.filter((b) => b.alive);

    // Update screen decals
    for (const s of this.screenSplats) {
      s.update(dt);
    }
    this.screenSplats = this.screenSplats.filter((s) => s.age < s.maxAge);

    // Update particles
    for (const p of this.particles) {
      p.update(simDt);
    }
    this.particles = this.particles.filter((p) => p.age < p.life);

    // Update score popups
    for (const pop of this.scorePopups) {
      pop.age += dt;
      pop.y -= 35 * dt;
    }
    this.scorePopups = this.scorePopups.filter((p) => p.age < 0.9);

    this.updateHUD();
  }

  updateHUD() {
    const scoreVal = document.getElementById('scoreVal');
    if (scoreVal) scoreVal.textContent = this.score.toLocaleString();

    const comboBadge = document.getElementById('comboBadge');
    if (comboBadge) {
      if (this.combo >= 2) {
        comboBadge.textContent = `COMBO x${this.combo}`;
        comboBadge.classList.remove('hidden');
      } else {
        comboBadge.classList.add('hidden');
      }
    }

    for (let i = 1; i <= 3; i++) {
      const heart = document.getElementById(`heart${i}`);
      if (heart) {
        if (i <= this.lives) {
          heart.classList.remove('lost');
        } else {
          heart.classList.add('lost');
        }
      }
    }

    if (window.handTracker) {
      const statusDot = document.getElementById('trackerStatusDot');
      const statusText = document.getElementById('trackerStatusText');
      const trackerFps = document.getElementById('trackerFps');

      const handsCount = window.handTracker.blades.filter((b) => b.active).length;
      if (handsCount > 1) {
        if (statusDot) statusDot.classList.remove('inactive');
        if (statusText) statusText.textContent = 'DUAL BLADES ONLINE (2 HANDS)';
      } else if (handsCount === 1) {
        if (statusDot) statusDot.classList.remove('inactive');
        if (statusText) statusText.textContent = '1 HAND DETECTED';
      } else if (window.handTracker.isCameraActive) {
        if (statusDot) statusDot.classList.remove('inactive');
        if (statusText) statusText.textContent = 'CAMERA READY (OR MOUSE)';
      } else {
        if (statusDot) statusDot.classList.add('inactive');
        if (statusText) statusText.textContent = 'MOUSE MODE';
      }

      if (trackerFps) {
        trackerFps.textContent = `${window.handTracker.fps} FPS`;
      }
    }
  }

  drawBladeTrail(ctx) {
    if (!window.handTracker) return;

    const skin = BLADE_SKINS[this.currentSkin] || BLADE_SKINS.CYAN;
    const dualSkin = BLADE_SKINS.PINK; // Distinct color for hand 2

    for (let b = 0; b < window.handTracker.blades.length; b++) {
      const blade = window.handTracker.blades[b];
      const trail = blade.trail;
      const count = trail.length;
      if (count < 2) continue;

      ctx.save();
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';

      const activeSkin = b === 0 ? skin : dualSkin;

      for (const layer of activeSkin.layers) {
        ctx.lineWidth = layer.width;
        ctx.strokeStyle = layer.color;
        ctx.beginPath();
        ctx.moveTo(trail[0].x, trail[0].y);
        for (let i = 1; i < count; i++) {
          ctx.lineTo(trail[i].x, trail[i].y);
        }
        ctx.stroke();
      }

      // Tip glow
      const tip = trail[count - 1];
      ctx.fillStyle = '#ffffff';
      ctx.shadowColor = activeSkin.glow;
      ctx.shadowBlur = 18;
      ctx.beginPath();
      ctx.arc(tip.x, tip.y, 6, 0, Math.PI * 2);
      ctx.fill();

      ctx.restore();
    }
  }

  drawCyberGrid(ctx) {
    ctx.save();
    ctx.fillStyle = '#070913';
    ctx.fillRect(0, 0, this.width, this.height);

    ctx.strokeStyle = 'rgba(0, 243, 255, 0.05)';
    ctx.lineWidth = 1;

    const gridSize = 60;
    const offset = (performance.now() * 0.015) % gridSize;

    for (let x = offset; x < this.width; x += gridSize) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, this.height);
      ctx.stroke();
    }

    for (let y = offset; y < this.height; y += gridSize) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(this.width, y);
      ctx.stroke();
    }
    ctx.restore();
  }

  drawScorePopups(ctx) {
    ctx.save();
    ctx.font = 'bold 24px "Segoe UI", sans-serif';
    ctx.textAlign = 'center';
    for (const pop of this.scorePopups) {
      const alpha = Math.max(0, 1 - pop.age / 0.9);
      ctx.globalAlpha = alpha;
      ctx.fillStyle = pop.color;
      ctx.shadowColor = pop.color;
      ctx.shadowBlur = 12;
      ctx.fillText(pop.text, pop.x, pop.y);
    }
    ctx.restore();
  }

  render() {
    this.ctx.save();

    if (this.screenShake > 0) {
      const ox = (Math.random() - 0.5) * this.screenShake;
      const oy = (Math.random() - 0.5) * this.screenShake;
      this.ctx.translate(ox, oy);
    }

    this.drawCyberGrid(this.ctx);

    // Fruit halves
    for (const h of this.fruitHalves) {
      h.draw(this.ctx);
    }

    // Active fruits
    for (const f of this.fruits) {
      f.draw(this.ctx);
    }

    // Giant Frenzy fruit
    if (this.giantFrenzy) {
      this.giantFrenzy.draw(this.ctx);
    }

    // Active bombs
    for (const b of this.bombs) {
      b.draw(this.ctx);
    }

    // Particles
    for (const p of this.particles) {
      p.draw(this.ctx);
    }

    // Screen Splatter Decals on Glass
    for (const s of this.screenSplats) {
      s.draw(this.ctx);
    }

    // Blade trails (both hands)
    this.drawBladeTrail(this.ctx);

    // Popups
    this.drawScorePopups(this.ctx);

    this.ctx.restore();
  }

  gameLoop(timestamp) {
    const dt = Math.min((timestamp - this.lastTime) / 1000, 0.033); // Clamped at 30+ fps
    this.lastTime = timestamp;

    this.update(dt);
    this.render();

    requestAnimationFrame((t) => this.gameLoop(t));
  }
}

window.addEventListener('load', () => {
  const video = document.getElementById('webcamVideo');
  const camCanvas = document.getElementById('cameraCanvas');
  if (window.handTracker) {
    window.handTracker.init(video, camCanvas, window.innerWidth, window.innerHeight);
  }
  window.game = new FruitNinjaGame();
});
