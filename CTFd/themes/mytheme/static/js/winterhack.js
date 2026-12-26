// WinterHack Theme — Snowfall Animation
(function () {
  "use strict";

  // Respect reduced-motion preference
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

  const canvas = document.getElementById("snow-canvas");
  if (!canvas) return;

  const ctx = canvas.getContext("2d");
  let width = 0, height = 0;
  let flakes = [];
  let running = true;

  const COUNT = 100;

  function resize() {
    width = window.innerWidth;
    height = window.innerHeight;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = width * dpr;
    canvas.height = height * dpr;
    canvas.style.width = width + "px";
    canvas.style.height = height + "px";
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function rand(min, max) {
    return Math.random() * (max - min) + min;
  }

  function makeFlake() {
    const layer = Math.floor(rand(0, 3)); // 0=far, 1=mid, 2=near
    const depth = layer / 2;
    return {
      x: rand(0, width),
      y: rand(-20, height),
      r: rand(1, 3.5) * (0.5 + depth * 0.7),
      speed: rand(0.4, 1.2) * (0.4 + depth * 0.8),
      sway: rand(0.3, 1.0) * (0.5 + depth),
      swayFreq: rand(0.001, 0.003),
      swayPhase: rand(0, Math.PI * 2),
      opacity: rand(0.4, 0.85) * (0.4 + depth * 0.6),
      blur: (1 - depth) * 1.2,
      layer: layer,
    };
  }

  function init() {
    resize();
    flakes = [];
    for (let i = 0; i < COUNT; i++) flakes.push(makeFlake());
  }

  function drawFlake(f) {
    ctx.save();
    ctx.globalAlpha = f.opacity;
    if (f.blur > 0.3) ctx.filter = "blur(" + f.blur.toFixed(1) + "px)";

    if (f.layer === 2) {
      // Near = detailed 6-point flake
      ctx.strokeStyle = "rgba(255,255,255,0.9)";
      ctx.lineWidth = f.r * 0.3;
      ctx.lineCap = "round";
      const r = f.r * 1.3;
      for (let i = 0; i < 6; i++) {
        const a = (i * Math.PI) / 3;
        ctx.beginPath();
        ctx.moveTo(0, 0);
        ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r);
        ctx.stroke();
      }
    } else if (f.layer === 1) {
      // Mid = soft glow circle
      const g = ctx.createRadialGradient(f.x, f.y, 0, f.x, f.y, f.r * 2);
      g.addColorStop(0, "rgba(255,255,255,0.9)");
      g.addColorStop(0.5, "rgba(255,255,255,0.3)");
      g.addColorStop(1, "rgba(255,255,255,0)");
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(f.x, f.y, f.r * 2, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
      return;
    } else {
      // Far = simple dot
      ctx.fillStyle = "#ffffff";
      ctx.beginPath();
      ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
      return;
    }
    ctx.restore();
  }

  function updateFlake(f) {
    f.y += f.speed;
    f.swayPhase += f.swayFreq;
    f.x += Math.sin(f.swayPhase) * f.sway * 0.4;
    if (f.x < -10) f.x = width + 10;
    if (f.x > width + 10) f.x = -10;
    if (f.y > height + 10) {
      f.y = -10;
      f.x = rand(0, width);
    }
  }

  function frame() {
    if (!running) return;
    ctx.clearRect(0, 0, width, height);
    flakes.sort((a, b) => a.layer - b.layer);
    for (const f of flakes) {
      updateFlake(f);
      drawFlake(f);
    }
    requestAnimationFrame(frame);
  }

  init();
  frame();

  let t;
  window.addEventListener("resize", function () {
    clearTimeout(t);
    t = setTimeout(resize, 150);
  });

  document.addEventListener("visibilitychange", function () {
    running = !document.hidden;
    if (running) frame();
  });
})();
