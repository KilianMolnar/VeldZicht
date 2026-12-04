const styles = [
  ['#154273', []], ['#08766f', [7, 3]], ['#9b4800', [2, 3]],
  ['#753c8a', [8, 3, 2, 3]], ['#a82c47', [4, 3]], ['#4c620f', [10, 4]],
];
const format = new Intl.NumberFormat('nl-NL', {maximumFractionDigits:2});

export function buildBatchLineFilter(legend, methods, labels) {
  legend.replaceChildren(...methods.map((method, index) => {
    const item = document.createElement('li');
    const label = document.createElement('label');
    const box = document.createElement('input');
    Object.assign(box, {type:'checkbox', value:method, checked:true});
    const swatch = document.createElement('span');
    swatch.className = 'batch-line-swatch';
    swatch.setAttribute('aria-hidden', 'true');
    const [color, dash] = styles[index % styles.length];
    swatch.style.borderColor = color;
    if (dash.length) swatch.style.borderTopStyle = dash[0] === 2 ? 'dotted' : 'dashed';
    label.append(box, swatch, labels[method]);
    item.append(label);
    return item;
  }));
}

export function drawBatchLines(canvas, rows, settings, metric, labels, visibleMethods) {
  const {iterations, worlds, seed, methods} = settings;
  const total = iterations * worlds;
  const series = new Map(visibleMethods.map(method => [method, []]));
  for (const row of rows) {
    const position = (row.seed - seed) * iterations + row.iteration;
    series.get(row.method)?.push([position, row[metric.value]]);
  }
  const width = canvas.clientWidth, height = canvas.clientHeight;
  if (!width || !height) return;
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.round(width * ratio);
  canvas.height = Math.round(height * ratio);
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  ctx.scale(ratio, ratio);
  canvas.setAttribute('aria-label', metric.label + ' per run voor ' + visibleMethods.map(method => labels[method]).join(', '));

  const left = 44, right = width - 18, top = 14, bottom = height - 46;
  const maximum = Math.max(1, ...rows.map(row => row[metric.value]));
  const x = position => total === 1 ? (left + right) / 2 : left + (position - 1) / (total - 1) * (right - left);
  const y = value => bottom - value / maximum * (bottom - top);
  ctx.font = '12px system-ui, sans-serif';
  ctx.fillStyle = '#425b6c';
  ctx.textAlign = 'right';
  ctx.textBaseline = 'middle';
  for (let i = 0; i <= 4; i++) {
    const value = maximum * i / 4, ordinate = y(value);
    ctx.strokeStyle = '#cbd8de';
    ctx.beginPath();
    ctx.moveTo(left, ordinate);
    ctx.lineTo(right, ordinate);
    ctx.stroke();
    ctx.fillText(format.format(value), left - 6, ordinate);
  }
  ctx.textAlign = 'center';
  const ticks = Math.min(total, width < 440 ? 3 : 6);
  for (let i = 0; i < ticks; i++) {
    const position = ticks === 1 ? 1 : 1 + Math.round(i * (total - 1) / (ticks - 1));
    ctx.fillText(position, x(position), bottom + 13);
  }
  ctx.fillText('Run (op volgorde van wereldseed en iteratie)', (left + right) / 2, height - 10, right - left);

  methods.forEach((method, index) => {
    const points = series.get(method);
    if (!points) return;
    points.sort((a,b) => a[0] - b[0]);
    const [color, dash] = styles[index % styles.length];
    ctx.strokeStyle = ctx.fillStyle = color;
    ctx.lineWidth = 2;
    ctx.setLineDash(dash);
    ctx.beginPath();
    points.forEach(([position, value], i) => {
      if (points[i-1]?.[0] === position - 1) ctx.lineTo(x(position), y(value));
      else ctx.moveTo(x(position), y(value));
    });
    ctx.stroke();
    points.forEach(([position, value], i) => {
      if (total > 30 && (points[i-1]?.[0] === position - 1 || points[i+1]?.[0] === position + 1)) return;
      ctx.beginPath();
      ctx.arc(x(position), y(value), 2.5, 0, 2 * Math.PI);
      ctx.fill();
    });
  });
}
