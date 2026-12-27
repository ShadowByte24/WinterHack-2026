// The frozen window behind the page. Moving the mouse or a finger melts the frost, then it slowly freezes back.
// It only draws while something is melting or freezing, so a still page costs nothing.
(() => {
  const canvas = document.getElementById("frost");
  const ctx = canvas.getContext("2d");
  const images = { wide: new Image(), tall: new Image() };
  const MELT = 300, STAY = 1400, FREEZE = 5200, LIFE = MELT + STAY + FREEZE, MAX_SPOTS = 120;
  const spots = [];
  let frost, size, scale = 1, growFrom = 0, running = false;

  // A soft round patch used to rub the frost away
  const patch = document.createElement("canvas");
  patch.width = patch.height = 128;
  const p = patch.getContext("2d");
  const soft = p.createRadialGradient(64, 64, 8, 64, 64, 64);
  soft.addColorStop(0, "#000");
  soft.addColorStop(0.55, "rgba(0,0,0,.85)");
  soft.addColorStop(1, "rgba(0,0,0,0)");
  p.fillStyle = soft;
  p.fillRect(0, 0, 128, 128);

  const rub = (x, y, rx, ry, strength) => {
    ctx.globalAlpha = strength;
    ctx.drawImage(patch, x - rx, y - ry, rx * 2, ry * 2);
  };

  function draw(now) {
    const { width: w, height: h } = canvas;
    ctx.globalCompositeOperation = "source-over";
    ctx.globalAlpha = 1;
    ctx.clearRect(0, 0, w, h);
    const cover = Math.max(w / frost.width, h / frost.height);
    const fw = frost.width * cover, fh = frost.height * cover;
    ctx.drawImage(frost, (w - fw) / 2, (h - fh) / 2, fw, fh);
    ctx.globalCompositeOperation = "destination-out";

    // First visit: the frost grows in from the edges
    const grown = growFrom ? Math.max(0, now - growFrom) / 3200 : 1;
    if (grown < 1) {
      const open = 2.4 * (1 - grown) ** 1.6;
      rub(w / 2, h / 2, w * open, h * open, Math.min(1, (1 - grown) * 3));
    }

    while (spots.length && now - spots[0].time > LIFE) spots.shift();
    for (const spot of spots) {
      const age = Math.max(0, now - spot.time);
      const melted = age < MELT ? age / MELT : Math.min(1, (LIFE - age) / FREEZE);
      const r = spot.size * (0.55 + 0.45 * melted);
      rub(spot.x, spot.y, r, r, melted);
    }

    running = spots.length > 0 || grown < 1;
    if (running) requestAnimationFrame(draw);
  }

  function wake() {
    if (running || !frost.width) return;
    running = true;
    requestAnimationFrame(draw);
  }

  function fit() {
    const box = canvas.getBoundingClientRect();
    if (size === `${box.width}x${box.height}`) return;
    size = `${box.width}x${box.height}`;
    scale = Math.min(1.5, devicePixelRatio, 1600 / Math.max(box.width, box.height));
    canvas.width = box.width * scale;
    canvas.height = box.height * scale;
    const shape = box.width > box.height ? "wide" : "tall";
    frost = images[shape];
    if (!frost.src) frost.src = canvas.dataset[shape];
    wake();
  }

  let lastX = -999, lastY = -999;
  function melt(x, y) {
    if (Math.hypot(x - lastX, y - lastY) < 26) return;
    lastX = x;
    lastY = y;
    if (spots.length >= MAX_SPOTS) spots.shift();
    spots.push({ x: x * scale, y: y * scale, size: (62 + Math.random() * 34) * scale, time: performance.now() });
    wake();
  }

  images.wide.onload = images.tall.onload = () => {
    if (!sessionStorage.getItem("frosted")) {
      sessionStorage.setItem("frosted", "1");
      growFrom = performance.now();
    }
    wake();
  };
  addEventListener("pointermove", e => e.pointerType === "mouse" && melt(e.clientX, e.clientY), { passive: true });
  for (const type of ["touchstart", "touchmove"]) {
    addEventListener(type, e => melt(e.touches[0].clientX, e.touches[0].clientY), { passive: true });
  }
  addEventListener("resize", fit);
  fit();
})();
