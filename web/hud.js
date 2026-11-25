/* Volledig scherm voor het terreinbeeld, met de belangrijkste missiegegevens rechtsonder. */
const format = new Intl.NumberFormat('nl-NL', {maximumFractionDigits: 1});
const n = value => Number.isFinite(value) ? format.format(value) : '–';
const clock = seconds => {
  const s = Math.max(0, Math.floor(seconds || 0));
  return String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0');
};
// Veldzicht rekent met de richting waar de wind naartoe waait (0° = noord).
const compass = deg => ['N', 'NO', 'O', 'ZO', 'Z', 'ZW', 'W', 'NW'][Math.round((((deg % 360) + 360) % 360) / 45) % 8];
const STATUS = {ready: 'Gereed', running: 'Missie actief', paused: 'Gepauzeerd', finished: 'Afgerond'};

const TEMPLATE = `
  <div class="hud-head"><span data-hud="status"></span><b data-hud="time"></b></div>
  <dl class="hud-grid">
    <div><dt>Gevonden</dt><dd><b data-hud="found"></b><span data-hud="victims"></span></dd></div>
    <div><dt>Dekking</dt><dd><b data-hud="coverage"></b>%</dd></div>
    <div><dt>Inzetbaar</dt><dd><b data-hud="available"></b><span data-hud="fleet"></span></dd></div>
  </dl>
  <div class="hud-section">
    <div class="hud-title"><span data-hud="drone"></span><span class="hud-link" data-hud="link"></span></div>
    <p class="hud-task" data-hud="task"></p>
    <dl class="hud-grid">
      <div><dt>Hoogte</dt><dd><b data-hud="height"></b> m</dd></div>
      <div><dt>Snelheid</dt><dd><b data-hud="speed"></b> m/s</dd></div>
      <div><dt>Accu</dt><dd><b data-hud="battery"></b>%</dd></div>
    </dl>
    <div class="hud-bar"><b data-hud="battery-bar"></b></div>
  </div>
  <div class="hud-section hud-weather" data-hud="weather"></div>
  <div class="hud-actions"><button type="button" data-act="play"></button><span>F of Esc: venster</span></div>`;

/**
 * @param {{panel: HTMLElement, viewport: HTMLElement, button: HTMLButtonElement,
 *          onPlay: () => void, onError: (err: Error) => void}} options
 */
export function installFullscreen({panel, viewport, button, onPlay, onError}) {
  const hud = document.createElement('aside');
  hud.className = 'hud';
  hud.hidden = true;
  hud.setAttribute('aria-label', 'Missiegegevens');
  hud.innerHTML = TEMPLATE;
  viewport.append(hud);
  const field = key => hud.querySelector(`[data-hud="${key}"]`);
  const play = hud.querySelector('[data-act="play"]');
  const label = button.querySelector('span');

  if (!panel.requestFullscreen) {
    button.hidden = true;  // browser zonder Fullscreen API
    return {render() {}};
  }
  const active = () => document.fullscreenElement === panel;
  const toggle = () => {
    const request = active() ? document.exitFullscreen() : panel.requestFullscreen();
    request.catch(err => onError(new Error('Volledig scherm is niet beschikbaar: ' + err.message)));
  };
  button.addEventListener('click', toggle);
  play.addEventListener('click', onPlay);
  document.addEventListener('keydown', e => {
    const typing = /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName) || e.target.isContentEditable;
    // In volledig scherm is het paneel position:fixed en is offsetParent null; dan telt het als zichtbaar.
    const visible = active() || panel.offsetParent !== null;
    if ((e.key === 'f' || e.key === 'F') && !typing && !e.ctrlKey && !e.metaKey && !e.altKey && visible) {
      e.preventDefault();
      toggle();
    }
  });
  document.addEventListener('fullscreenchange', () => {
    const on = active();
    hud.hidden = !on;
    button.setAttribute('aria-pressed', String(on));
    label.textContent = on ? 'Venster' : 'Volledig scherm';
  });

  return {
    render(state, selected) {
      if (hud.hidden || !state) return;
      const {config, metrics: m} = state;
      field('status').textContent = STATUS[state.status] || state.status;
      field('time').textContent = clock(state.time);
      field('found').textContent = n(m.found);
      field('victims').textContent = ' / ' + n(config.victims);
      field('coverage').textContent = n(m.coverage);
      field('available').textContent = n(m.available);
      field('fleet').textContent = ' / ' + n(config.drones);
      const d = state.drones.find(drone => drone.id === selected);
      if (d) {
        field('drone').textContent = 'Drone ' + String(d.id).padStart(2, '0');
        field('link').textContent = d.connected ? 'Verbonden' : 'Geen verbinding';
        field('link').classList.toggle('offline', !d.connected);
        field('task').textContent = d.task;
        field('height').textContent = n(d.y);
        field('speed').textContent = n(d.speed);
        field('battery').textContent = n(d.battery);
        const bar = field('battery-bar');
        bar.style.width = Math.max(0, Math.min(100, d.battery)) + '%';
        bar.classList.toggle('low', d.battery < 22);
      }
      const gusts = Math.max(config.gusts ?? config.wind, config.wind);
      field('weather').textContent =
        `Wind ${n(config.wind)} m/s naar ${compass(config.wind_dir)} · stoten ${n(gusts)} m/s · ` +
        `${n(config.temperature ?? 20)} °C · neerslag ${n(config.rain ?? 0)} mm/u · zicht ${n(config.visibility)} m`;
      play.textContent = state.status === 'running' ? 'Pauzeren' : state.status === 'finished' ? 'Afgerond' : 'Starten';
      play.disabled = state.status === 'finished';
    },
  };
}
