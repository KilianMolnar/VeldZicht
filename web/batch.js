const el = id => document.getElementById('batch-' + id);
const make = (tag, text) => Object.assign(document.createElement(tag), {textContent:text});
const number = new Intl.NumberFormat('nl-NL', {maximumFractionDigits:1});
const states = {idle:'Klaar voor een nieuwe reeks.', running:'Reeks wordt uitgevoerd', stopping:'Reeks wordt gestopt', stopped:'Reeks gestopt', done:'Reeks afgerond', error:'Reeks onderbroken'};
let job = null, rows = [], labels = {}, pending = Promise.resolve();
const selected = () => [...el('form').querySelectorAll('input[name=method]:checked')].map(box => box.value);

function estimate() {
  const count = selected().length * Number(el('iterations').value);
  el('estimate').textContent = number.format(count) + ' simulaties in deze reeks';
  el('start').disabled = count <= 0;
}

function methods() {
  for (const [id, label] of Object.entries(labels)) {
    const box = document.createElement('input');
    Object.assign(box, {type:'checkbox', name:'method', value:id, checked:true});
    const line = document.createElement('label');
    line.append(box, ' ' + label);
    el(['linear','mlp'].includes(id) ? 'models' : 'algorithms').append(line);
  }
  estimate();
}

function draw() {
  const metric = el('metric').value, groups = new Map();
  for (const row of rows) {
    if (!groups.has(row.method)) groups.set(row.method, {n:0, sum:0, min:Infinity, max:-Infinity});
    const g = groups.get(row.method), v = row[metric];
    g.n++; g.sum += v; g.min = Math.min(g.min,v); g.max = Math.max(g.max,v);
  }
  const scale = Math.max(1,...[...groups.values()].map(g=>g.sum/g.n));
  el('chart').replaceChildren(); el('stats').replaceChildren();
  for (const key of job?.settings?.methods ?? []) {
    const g = groups.get(key);
    if (!g) continue;
    const avg = g.sum/g.n, line = document.createElement('div');
    line.className = 'bar-row';
    const track = document.createElement('div'), bar = document.createElement('div');
    track.className = 'track'; bar.className = 'bar'; bar.style.width = (avg/scale*100)+'%';
    track.append(bar); line.append(make('span',labels[key]), track, make('strong',number.format(avg)));
    el('chart').append(line);
    const tr = document.createElement('tr');
    tr.append(make('th', labels[key]), ...[g.n,g.min,avg,g.max].map(v=>make('td',number.format(v))));
    el('stats').append(tr);
  }
}

function update(data) {
  const changed = !job || data.id !== job.id || rows.length !== data.offset || data.rows.length > 0;
  if (!job) { labels = data.methods; methods(); }
  if (data.offset === 0) rows = [];
  rows.push(...data.rows);
  job = data;
  const active = ['running','stopping'].includes(job.status);
  el('setup').disabled = active; el('stop').hidden = !active;
  el('stop').disabled = job.status === 'stopping';
  el('progress').max = job.total || 1; el('progress').value = job.completed;
  el('status').textContent = states[job.status] + (job.total ? ' · '+job.completed+' / '+job.total+' simulaties' : '');
  const s = job.settings;
  el('context').textContent = s ? [s.scenario === 'veldmeer' ? 'Veldmeer' : 'Veldmeer bij rook', s.duration+' s per missie', 'Seeds '+s.seed+'–'+(s.seed+s.iterations-1)].join(' · ') : '';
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
  await request('',{methods:selected(), iterations:+el('iterations').value, seed:+el('seed').value,
    duration:+el('duration').value, scenario:el('scenario').value});
};
el('stop').onclick = () => request('/stop',{});
el('metric').onchange = draw;
el('export').onclick = () => {
  const s = job.settings;
  const table = [['scenario','limiet_s','seed','methode','gevonden','dekking_pct','energie_Wh','missietijd_s','stopreden']];
  for (const r of [...rows].sort((a,b)=>a.seed-b.seed || a.method.localeCompare(b.method)))
    table.push([s.scenario,s.duration,r.seed,labels[r.method],r.found,r.coverage,r.energy,r.time,r.reason]);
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
