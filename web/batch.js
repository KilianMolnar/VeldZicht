import {drawBatchLines} from './batch-lines.js';

const el = id => document.getElementById('batch-' + id);
const make = (tag, text) => Object.assign(document.createElement(tag), {textContent:text});
const number = new Intl.NumberFormat('nl-NL', {maximumFractionDigits:1});
const states = {idle:'Klaar voor een nieuwe reeks.', running:'Reeks wordt uitgevoerd', stopping:'Reeks wordt gestopt', stopped:'Reeks gestopt', done:'Reeks afgerond', error:'Reeks onderbroken'};
let job = null, rows = [], labels = {}, pending = Promise.resolve();
const selected = () => [...el('methods').querySelectorAll('input:checked')].map(box => box.value);
let missionDuration;
export function syncBatchDuration(seconds) {
  if (seconds !== missionDuration) {
    missionDuration = seconds;
    el('duration').value = seconds;
  }
}

function estimate() {
  const combinations = Number(el('worlds').value) * Number(el('iterations').value);
  const count = selected().length * combinations;
  el('estimate').textContent = combinations > 1000 ? 'Maximaal 1000 combinaties per methode.' :
    selected().length + ' methoden · ' + number.format(count) + ' simulaties';
  el('start').disabled = count <= 0 || combinations > 1000;
}

export function configureBatchMethods(catalog) {
  labels = catalog || {};
  let saved;
  try { saved = JSON.parse(localStorage.getItem('veldzicht.batch.methods')); } catch {}
  for (const [id, label] of Object.entries(labels)) {
    const box = document.createElement('input');
    Object.assign(box, {type:'checkbox', name:'method', value:id, checked:!Array.isArray(saved) || saved.includes(id)});
    const line = document.createElement('label');
    line.append(box, ' ' + label);
    el(['linear','mlp'].includes(id) ? 'models' : 'algorithms').append(line);
  }
  el('methods').onchange = () => {
    try { localStorage.setItem('veldzicht.batch.methods', JSON.stringify(selected())); } catch {}
    estimate();
  };
  estimate();
}

function draw() {
  drawLines();
  const metric = el('metric').value, groups = new Map();
  for (const row of rows) {
    if (!groups.has(row.method)) groups.set(row.method, {n:0, sum:0, min:Infinity, max:-Infinity, values:[]});
    const g = groups.get(row.method), v = row[metric];
    g.n++; g.sum += v; g.min = Math.min(g.min,v); g.max = Math.max(g.max,v); g.values.push(v);
  }
  const scale = Math.max(1,...[...groups.values()].map(g=>g.sum/g.n));
  const maximum = Math.max(1,...[...groups.values()].map(g=>g.max));
  el('chart').replaceChildren(); el('stats').replaceChildren(); el('spread').replaceChildren();
  for (const key of job?.settings?.methods ?? []) {
    const g = groups.get(key);
    if (!g) continue;
    const avg = g.sum/g.n, line = document.createElement('div');
    line.className = 'bar-row';
    const track = document.createElement('div'), bar = document.createElement('div');
    track.className = 'track'; bar.className = 'bar'; bar.style.width = (avg/scale*100)+'%';
    track.append(bar); line.append(make('span',labels[key]), track, make('strong',number.format(avg)));
    el('chart').append(line);
    g.values.sort((a,b)=>a-b);
    const quantile = fraction => {
      const position = fraction*(g.n-1), lower = Math.floor(position);
      return g.values[lower] + (g.values[Math.ceil(position)]-g.values[lower])*(position-lower);
    };
    const median = quantile(.5);
    const distribution = make('div',''), plot = make('div','');
    distribution.className = 'bar-row';
    plot.className = 'batch-boxplot';
    for (const [style, low, high] of [
      ['whisker',g.min,g.max], ['quartiles',quantile(.25),quantile(.75)], ['median',median,median]
    ]) {
      const mark = make('span','');
      mark.className = style;
      mark.style.left = (100*low/maximum)+'%';
      mark.style.width = (100*(high-low)/maximum)+'%';
      plot.append(mark);
    }
    distribution.append(make('span',labels[key]), plot, make('strong',number.format(median)));
    el('spread').append(distribution);
    const tr = document.createElement('tr');
    tr.append(make('th', labels[key]), ...[g.n,g.min,avg,g.max].map(v=>make('td',number.format(v))));
    el('stats').append(tr);
  }
  if (groups.size) {
    for (const [id,max] of [['chart',scale],['spread',maximum]]) {
      const axis = make('div',''), ticks = make('span','');
      axis.className = 'bar-row batch-axis'; ticks.append(make('span','0'),make('span',number.format(max)));
      axis.append(make('span',''),ticks); el(id).append(axis);
    }
  }
}

function drawLines() {
  if (!rows.length) return;
  drawBatchLines(el('lines'), el('line-legend'), rows, job.settings, el('metric').selectedOptions[0], labels);
}

new ResizeObserver(drawLines).observe(el('lines'));

function formatRemaining(seconds) {
  if (seconds === 0) return '0 s';
  if (seconds < 1) return 'Minder dan 1 s';
  const total = Math.ceil(seconds);
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor(total / 60) % 60;
  return hours ? hours + ' u ' + minutes + ' min' :
    minutes ? minutes + ' min ' + total % 60 + ' s' : total + ' s';
}

function update(data) {
  const changed = !job || data.id !== job.id || rows.length !== data.offset || data.rows.length > 0;
  labels = data.methods;
  if (data.offset === 0) rows = [];
  rows.push(...data.rows);
  job = data;
  const active = ['running','stopping'].includes(job.status);
  el('setup').disabled = active; el('stop').hidden = !active;
  el('stop').disabled = job.status === 'stopping';
  el('progress').max = job.total || 1; el('progress').value = job.completed;
  el('progress-panel').hidden = !job.total;
  el('percent').textContent = (job.total ? Math.floor(100 * job.completed / job.total) : 0) + '%';
  const rate = job.iterations_per_second;
  el('rate').textContent = rate == null ? '—' :
    (rate < 0.1 ? '< 0,1' : number.format(rate)) + ' iteraties/s';
  el('eta').textContent = job.remaining_seconds != null ? formatRemaining(job.remaining_seconds) :
    job.status === 'running' ? 'Wacht op de eerste run' : '—';
  el('status').textContent = states[job.status] + (job.total ? ' · '+job.completed+' / '+job.total+' simulaties' : '');
  const s = job.settings;
  el('context').textContent = s ? [s.scenario, s.duration+' s per missie', 'Seeds '+s.seed+'–'+(s.seed+(s.worlds ?? s.iterations)-1), (s.worlds ? s.iterations : 1)+' iteratie(s) per seed'].join(' · ') : '';
  if (job.error) el('error').textContent = job.error;
  el('results').hidden = !rows.length; el('export').disabled = !rows.length;
  if (changed) draw();
}

function request(path, data) {
  pending = pending.then(() => send(path, data));
  return pending;
}

async function send(path, data) {
  if (data) el('error').textContent = '';
  try {
    const res = await fetch('/api/batch'+path, data ? {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)} : {});
    const body = await res.json();
    if (!res.ok) throw new Error(body.error);
    update(body);
  } catch (e) { el('error').textContent = e.message; }
}

el('form').oninput = estimate;
el('form').onsubmit = async e => {
  e.preventDefault();
  await request('',{methods:selected(), iterations:+el('iterations').value, worlds:+el('worlds').value,
    duration:+el('duration').value});
};
el('stop').onclick = () => request('/stop',{});
el('metric').onchange = draw;
el('export').onclick = () => {
  const s = job.settings;
  const table = [['scenario','limiet_s','wereldseed','iteratie','sensorseed','methode','gevonden','dekking_pct','energie_Wh','missietijd_s','stopreden']];
  for (const r of [...rows].sort((a,b)=>a.seed-b.seed || a.iteration-b.iteration || a.method.localeCompare(b.method)))
    table.push([s.scenario,s.duration,r.seed,r.iteration ?? 1,r.observation_seed ?? r.seed,labels[r.method],r.found,r.coverage,r.energy,r.time,r.reason]);
  const csv = table.map(row=>row.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(',')).join('\r\n');
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob(['\uFEFF',csv],{type:'text/csv;charset=utf-8'}));
  link.download = 'veldzicht-'+job.id+'.csv'; link.click(); setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
let pollGeneration = 0;
let timer;

async function poll(generation) {
  await request('?id='+(job?.id ?? '')+'&offset='+rows.length);
  if (generation === pollGeneration) timer = setTimeout(() => poll(generation), 1800);
}

export function showBatch(visible) {
  clearTimeout(timer);
  pollGeneration++;
  if (visible) poll(pollGeneration);
}
