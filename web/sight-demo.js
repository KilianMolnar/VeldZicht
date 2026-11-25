// Standalone camera illustration. Its clock and drawing never read mission state.
const DURATION = 12;
const WALL_LEFT = 342;
const WALL_RIGHT = 558;

function drawFrame(ctx, time) {
  const rect = (x, y, w, h, color) => {
    ctx.fillStyle = color;
    ctx.fillRect(x, y, w, h);
  };
  const ellipse = (x, y, w, h, color) => {
    ctx.beginPath();
    ctx.ellipse(x, y, w, h, 0, 0, Math.PI * 2);
    ctx.fillStyle = color;
    ctx.fill();
  };
  const sky = ctx.createLinearGradient(0, 0, 0, 166);
  sky.addColorStop(0, '#b9d3de');
  sky.addColorStop(1, '#eef3ec');
  rect(0, 0, 900, 166, sky);

  // Distant housing and the tree belt behind the walking path.
  for (let i = 0; i < 13; i++) {
    const x = i * 76 - 8;
    const top = 92 - (i % 4) * 9;
    rect(x, top, 63, 165 - top, ['#bdc7c2', '#b5c4c3', '#cdd1c6'][i % 3]);
    rect(x - 1, top - 2, 65, 3, '#96a9aa');
    for (let y = top + 10; y < 143; y += 15) {
      for (let w = 0; w < 4; w++) rect(x + 9 + w * 13, y, 7, 7, '#8ba3a6');
    }
  }
  rect(0, 160, 900, 128, '#b8c4a7');
  for (const x of [34, 148, 291, 631, 738, 860]) {
    rect(x - 2, 117, 5, 45, '#756c5d');
    ellipse(x - 9, 111, 17, 21, '#829986');
    ellipse(x + 7, 106, 19, 26, '#739080');
    ellipse(x + 15, 116, 14, 17, '#687f70');
  }
  rect(0, 177, 900, 46, '#d6d1c3');
  rect(0, 223, 900, 5, '#a9a99d');
  rect(0, 228, 900, 60, '#80898b');
  for (let x = 15; x < 900; x += 90) rect(x, 260, 40, 3, '#e2dfce');

  // Screen-space occlusion follows the painter's order of path, walker and wall.
  const x = 94 + 712 * time / DURATION;
  const stride = Math.sin(time * Math.PI * 2) * 5;
  const bob = Math.abs(stride) * .25;
  ellipse(x, 207, 9, 2, '#a6a69a');
  ctx.strokeStyle = '#293e4b';
  ctx.lineWidth = 4;
  ctx.lineCap = 'round';
  for (const offset of [-1, 1]) {
    ctx.beginPath();
    ctx.moveTo(x + offset * 2, 189 - bob);
    ctx.lineTo(x + offset * stride, 205);
    ctx.stroke();
  }
  rect(x - 6, 170 - bob, 12, 22, '#c55b30');
  rect(x - 6, 177 - bob, 12, 3, '#f7cc8f');
  ellipse(x, 164 - bob, 5, 6, '#ad795b');
  ellipse(x, 161 - bob, 5.5, 3.5, '#39444a');

  rect(WALL_LEFT, 93, WALL_RIGHT - WALL_LEFT, 139, '#a67560');
  for (let row = 0; row < 17; row++) {
    const y = 96 + 8 * row;
    rect(WALL_LEFT, y, WALL_RIGHT - WALL_LEFT, 1, '#bc8d76');
    for (let joint = WALL_LEFT + 7 + (row % 2) * 11; joint < WALL_RIGHT; joint += 22) {
      rect(joint, y, 1, 8, '#bc8d76');
    }
  }
  rect(WALL_LEFT - 5, 86, WALL_RIGHT - WALL_LEFT + 10, 8, '#526064');
  rect(WALL_LEFT, 94, WALL_RIGHT - WALL_LEFT, 5, '#855f52');
  rect(WALL_LEFT, 221, WALL_RIGHT - WALL_LEFT, 11, '#797c78');
  for (const windowX of [361, 413, 465]) {
    rect(windowX, 123, 38, 46, '#e1d8c7');
    rect(windowX + 3, 126, 32, 40, '#637f88');
    rect(windowX + 3, 126, 32, 14, '#88a0a4');
    rect(windowX + 17, 126, 3, 40, '#c4c0af');
    rect(windowX - 2, 169, 42, 3, '#71695d');
  }
  rect(513, 132, 30, 90, '#536263');
  rect(518, 139, 20, 37, '#82989b');
  rect(534, 184, 5, 2, '#e8d5ad');
  const halfWidth = Math.max(6, Math.abs(stride) + ctx.lineWidth / 2);
  const hidden = x - halfWidth >= WALL_LEFT && x + halfWidth <= WALL_RIGHT;
  return hidden ? 'Uit beeld · het gebouw blokkeert het zicht.' : 'In beeld · de voetganger is zichtbaar.';
}

export function installSightDemo(closeLayers) {
  const dialog = document.getElementById('sight-demo');
  const canvas = document.getElementById('sight-frame');
  const ctx = canvas.getContext('2d');
  const play = document.getElementById('sight-play');
  const slider = document.getElementById('sight-time');
  const seconds = document.getElementById('sight-seconds');
  const status = document.getElementById('sight-status');
  let time = 0;
  let frame = null;
  let origin = 0;

  function render() {
    const message = drawFrame(ctx, time);
    if (message !== status.textContent) status.textContent = message;
    slider.value = time.toFixed(1);
    seconds.textContent = Number(slider.value).toFixed(1).replace('.', ',') + ' s';
    slider.setAttribute('aria-valuetext', seconds.textContent);
    play.textContent = frame !== null ? 'Pauzeren' : time >= DURATION ? 'Opnieuw afspelen' : 'Afspelen';
  }

  function pause() {
    if (frame !== null) cancelAnimationFrame(frame);
    frame = null;
  }

  function tick(now) {
    time = Math.min(DURATION, Math.max(0, (now - origin) / 1000));
    frame = time < DURATION ? requestAnimationFrame(tick) : null;
    render();
  }

  function start() {
    if (time >= DURATION) time = 0;
    origin = performance.now() - time * 1000;
    frame = requestAnimationFrame(tick);
  }

  document.getElementById('sight-open').addEventListener('click', () => {
    closeLayers();
    time = 0;
    dialog.showModal();
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches) start();
    render();
  });
  play.addEventListener('click', () => {
    if (frame === null) start();
    else pause();
    render();
  });
  slider.addEventListener('input', () => {
    pause();
    time = Number(slider.value);
    render();
  });
  dialog.addEventListener('close', pause);
  window.addEventListener('hashchange', () => { if (dialog.open) dialog.close(); });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && dialog.open) { pause(); render(); }
  });
}
