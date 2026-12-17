// The page only talks to /api.
// Read it in this order: load the competition, pick a team,
// open a match, then read the shot that was clicked.

const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const SVG = "http://www.w3.org/2000/svg";

const teamsEl = document.querySelector("#teams");
const sheetEl = document.querySelector("#sheet");

function formatDate(iso) {
  const [, month, day] = iso.split("-");
  return `${Number(day)} ${months[Number(month) - 1]}`;
}

function formatXg(value) {
  return Number(value).toFixed(2);
}

function formatKickoff(iso) {
  const [date, time] = iso.split("T");
  return `${formatDate(date)} ${time.slice(0, 5)}`;
}

function renderFixtures(fixtures) {
  const el = document.querySelector("#fixtures");
  el.replaceChildren();
  if (fixtures.length === 0) {
    el.hidden = true;
    return;
  }
  el.hidden = false;
  const label = document.createElement("span");
  label.className = "label";
  label.textContent = "Fixtures";
  el.append(label);
  for (const fixture of fixtures.slice(0, 6)) {
    const row = document.createElement("span");
    row.textContent = `${formatKickoff(fixture.kickoff_at)}  ${fixture.home_team_name} – ${fixture.away_team_name}`;
    el.append(row);
  }
  document.querySelector("#fixture-credit").hidden = false;
}

async function init() {
  const [competitionResponse, teamsResponse, fixturesResponse] = await Promise.all([
    fetch("/api/competition"),
    fetch("/api/teams"),
    fetch("/api/fixtures"),
  ]);
  renderFixtures(fixturesResponse.ok ? await fixturesResponse.json() : []);
  if (!competitionResponse.ok || !teamsResponse.ok) {
    document.querySelector("#competition").textContent = "Mart unavailable";
    return;
  }
  const competition = await competitionResponse.json();
  const teams = await teamsResponse.json();
  document.querySelector("#competition").textContent = `${competition.competition_name} ${competition.season_name}`;
  document.title = `${competition.competition_name} ${competition.season_name}`;
  document.querySelector("#meta").textContent = `${competition.matches} matches · ${teams.length} teams`;
  for (const team of teams) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = team.team_name;
    button.addEventListener("click", () => selectTeam(team, button));
    teamsEl.append(button);
  }
}

async function selectTeam(team, button) {
  for (const item of teamsEl.querySelectorAll("button")) {
    item.classList.remove("is-selected");
  }
  button.classList.add("is-selected");
  const response = await fetch(`/api/teams/${team.team_id}/matches`);
  if (!response.ok) {
    sheetEl.innerHTML = `<p class="empty">Could not load matches.</p>`;
    return;
  }
  renderSheet(team, await response.json());
}

function renderSheet(team, matches) {
  sheetEl.replaceChildren();
  sheetEl.classList.remove("is-shown");
  void sheetEl.offsetWidth;
  sheetEl.classList.add("is-shown");
  const title = document.createElement("h2");
  title.className = "team-name";
  title.textContent = team.team_name;
  sheetEl.append(title);
  if (team.country_name && team.country_name !== team.team_name) {
    const country = document.createElement("p");
    country.className = "country";
    country.textContent = team.country_name;
    sheetEl.append(country);
  }
  const meta = document.createElement("p");
  meta.className = "sheet-meta";
  meta.textContent = matches.length === 1 ? "1 match" : `${matches.length} matches`;
  sheetEl.append(meta);
  const slot = document.createElement("div");
  slot.className = "pitch-slot";
  const list = document.createElement("div");
  if (matches.length === 0) {
    const empty = document.createElement("p");
    empty.className = "empty";
    empty.textContent = "No matches for this team.";
    list.append(empty);
  }
  for (const match of matches) {
    const button = matchRow(match);
    button.addEventListener("click", () => openMatch(team, match, button, slot));
    list.append(button);
  }
  sheetEl.append(slot, list);
}

function bar(match) {
  const open = Number(match.xg_open_play);
  const setPiece = Number(match.xg_set_piece);
  const total = open + setPiece;
  if (total === 0) return "";
  const openWidth = (open / total) * 100;
  const setWidth = (setPiece / total) * 100;
  return `<div class="bar" aria-hidden="true"><span class="open" style="width:${openWidth}%"></span><span class="set" style="width:${setWidth}%"></span></div>`;
}

function formMark(match) {
  const form = document.createElement("span");
  form.className = "form";
  const diff = match.xg_difference_previous_5;
  if (diff === null || diff === undefined) {
    form.textContent = "Prev 5 —";
    return form;
  }
  const value = Number(diff);
  form.textContent = `Prev 5 ${value > 0 ? "+" : ""}${value.toFixed(2)}`;
  form.classList.add(value > 0 ? "up" : value < 0 ? "down" : "flat");
  return form;
}

function matchRow(match) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "match";
  button.innerHTML = `
    <div class="when">${formatDate(match.match_date)}<strong>${match.stage_name}</strong></div>
    <div>
      <p class="opponent"></p>
      <p class="venue">${match.is_home ? "Home" : "Away"}</p>
      ${bar(match)}
    </div>
    <div class="score">${match.goals}–${match.goals_against}<span class="xg">${formatXg(match.xg)} xG</span></div>`;
  button.querySelector(".opponent").textContent = match.opponent;
  button.querySelector(".score").append(formMark(match));
  return button;
}

async function openMatch(team, match, button, slot) {
  for (const row of button.parentElement.querySelectorAll(".match")) {
    row.classList.remove("is-selected");
  }
  button.classList.add("is-selected");
  const response = await fetch(`/api/teams/${team.team_id}/matches/${match.match_id}/shots`);
  slot.replaceChildren();
  if (!response.ok) {
    const note = document.createElement("p");
    note.className = "pitch-note";
    note.textContent = "Could not load shots.";
    slot.append(note);
    return;
  }
  const shots = await response.json();
  const card = document.createElement("div");
  card.className = "player-card";
  let selectedPlayerId = null;
  let selectedShotId = null;
  let selectedState = null;
  const pitch = drawPitch(shots, (shot) => {
    if (selectedShotId === shot.shot_id) {
      selectedPlayerId = null;
      selectedShotId = null;
      card.classList.remove("is-in");
      card.replaceChildren();
    } else {
      selectedPlayerId = shot.player_id;
      selectedShotId = shot.shot_id;
      showShot(shot, card);
      drawDelivery(pitch, shot);
    }
    if (selectedShotId === null) pitch.querySelector(".delivery")?.remove();
    applyShotFilter(pitch, selectedPlayerId, selectedState);
  });
  const states = stateStrip(match, (state, button) => {
    selectedState = selectedState === state ? null : state;
    states.classList.toggle("is-filtered", selectedState !== null);
    for (const item of states.querySelectorAll(".state")) {
      item.classList.toggle("is-selected", item === button && selectedState !== null);
    }
    for (const segment of states.querySelectorAll(".state-track span")) {
      segment.classList.toggle("is-on", segment.dataset.state === selectedState);
    }
    applyShotFilter(pitch, selectedPlayerId, selectedState);
  });
  const figure = document.createElement("figure");
  figure.className = "pitch-frame";
  const caption = document.createElement("figcaption");
  caption.className = "pitch-note";
  caption.textContent = "Attacking left to right. Shootout excluded.";
  figure.append(pitch, caption);
  slot.append(states, figure, card);
  slot.scrollIntoView({ block: "nearest" });
}

function svgEl(name, attrs) {
  const node = document.createElementNS(SVG, name);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  return node;
}

function drawPitch(shots, onSelect) {
  const svg = svgEl("svg", { viewBox: "-2 -2 124 84", class: "pitch" });
  svg.setAttribute("aria-label", "Shot map");
  const defs = svgEl("defs", {});
  const marker = svgEl("marker", {
    id: "delivery-arrow",
    viewBox: "0 0 6 6",
    refX: "5",
    refY: "3",
    markerWidth: "4",
    markerHeight: "4",
    orient: "auto",
  });
  marker.append(svgEl("path", { d: "M0,0 L6,3 L0,6 Z", class: "delivery-head" }));
  defs.append(marker);
  svg.append(defs);
  const field = svgEl("g", { transform: "translate(0 80) scale(1 -1)" });
  const marks = [
    ["rect", { class: "mark", x: 0, y: 0, width: 120, height: 80 }],
    ["line", { class: "mark", x1: 60, y1: 0, x2: 60, y2: 80 }],
    ["circle", { class: "mark", cx: 60, cy: 40, r: 9.15 }],
    ["rect", { class: "mark", x: 0, y: 18, width: 18, height: 44 }],
    ["rect", { class: "mark", x: 102, y: 18, width: 18, height: 44 }],
    ["rect", { class: "mark", x: 0, y: 30, width: 6, height: 20 }],
    ["rect", { class: "mark", x: 114, y: 30, width: 6, height: 20 }],
  ];
  for (const [name, attrs] of marks) field.append(svgEl(name, attrs));

  shots.forEach((shot, index) => {
    const kind = shot.chance_origin === "open_play" ? "open" : "set";
    const dot = svgEl("circle", {
      class: `dot ${kind}${shot.is_goal ? " goal" : ""}`,
      cx: shot.location_x,
      cy: shot.location_y,
      r: (0.65 + Number(shot.xg) * 2.1).toFixed(2),
    });
    dot.dataset.playerId = String(shot.player_id);
    dot.dataset.gameState = shot.game_state;
    dot.style.animationDelay = `${Math.min(index, 28) * 18}ms`;
    dot.setAttribute("role", "button");
    dot.setAttribute("aria-label", shot.player_name);
    const title = svgEl("title", {});
    title.textContent = shotTitle(shot);
    dot.append(title);
    dot.addEventListener("click", () => onSelect(shot));
    field.append(dot);
  });
  svg.append(field);
  return svg;
}

function stateStrip(match, onSelect) {
  const parts = [
    ["leading", "Leading", match.xg_leading],
    ["drawing", "Drawing", match.xg_drawing],
    ["trailing", "Trailing", match.xg_trailing],
  ];
  const total = parts.reduce((sum, [, , value]) => sum + Number(value), 0);
  const wrap = document.createElement("div");
  wrap.className = "states";
  const track = document.createElement("div");
  track.className = "state-track";
  track.setAttribute("aria-hidden", "true");
  const row = document.createElement("div");
  row.className = "state-row";
  for (const [key, label, value] of parts) {
    if (total > 0) {
      const segment = document.createElement("span");
      segment.className = key;
      segment.dataset.state = key;
      segment.style.width = `${(Number(value) / total) * 100}%`;
      track.append(segment);
    }
    const button = document.createElement("button");
    button.type = "button";
    button.className = "state";
    const name = document.createElement("span");
    name.textContent = label;
    const amount = document.createElement("span");
    amount.textContent = formatXg(value);
    button.append(name, amount);
    button.addEventListener("click", () => onSelect(key, button));
    row.append(button);
  }
  wrap.append(track, row);
  return wrap;
}

function applyShotFilter(pitch, playerId, state) {
  const active = playerId !== null || state !== null;
  pitch.classList.toggle("is-filtered", active);
  for (const dot of pitch.querySelectorAll(".dot")) {
    const playerOk = playerId === null || dot.dataset.playerId === String(playerId);
    const stateOk = state === null || dot.dataset.gameState === state;
    dot.classList.toggle("is-picked", active && playerOk && stateOk);
  }
}

function zoneLabel(zone) {
  return {
    six_yard_box: "Six-yard box",
    penalty_area: "Penalty area",
    outside_box: "Outside the box",
  }[zone] || "";
}

function samePlayer(shot) {
  return Boolean(shot.setup_player_name) && shot.setup_player_name === shot.player_name;
}

function shotAction(shot) {
  if (!shot.setup_type) {
    if (shot.chance_origin === "penalty") return { kicker: "Penalty", person: "" };
    if (shot.chance_origin === "free_kick") return { kicker: "Free kick", person: "" };
    return null;
  }
  const height = shot.pass_height ? shot.pass_height.replace(" Pass", "") : "";
  if (shot.setup_type === "pass") {
    const kicker = height ? `${height} pass` : "Pass";
    if (!samePlayer(shot)) return { kicker, person: shot.setup_player_name || "" };
    return { kicker, person: "" };
  }
  if (shot.setup_type === "carry") return { kicker: "Carry", person: "" };
  if (shot.setup_type === "goalkeeper") return { kicker: "Goalkeeper", person: "" };
  if (shot.setup_type === "rebound") {
    return !samePlayer(shot) && shot.setup_player_name
      ? { kicker: "Rebound", person: shot.setup_player_name }
      : { kicker: "Rebound", person: "" };
  }
  return null;
}

function shotTitle(shot) {
  const action = shotAction(shot);
  const parts = [`${shot.minute}'`];
  if (action?.kicker) parts.push(action.kicker);
  if (action?.person) parts.push(action.person);
  const zone = zoneLabel(shot.shot_zone);
  if (zone) parts.push(zone);
  return parts.join(" · ");
}

function showShot(shot, card) {
  card.replaceChildren();
  card.classList.add("is-in");
  const minute = document.createElement("p");
  minute.className = "shot-minute";
  minute.textContent = `${shot.minute}'`;
  const name = document.createElement("p");
  name.className = "player-name";
  name.textContent = shot.player_name;
  const facts = document.createElement("p");
  facts.className = "shot-facts";
  const xg = document.createElement("span");
  xg.className = "shot-xg";
  xg.textContent = `${formatXg(shot.xg)} xG`;
  const outcome = document.createElement("span");
  outcome.className = shot.is_goal ? "shot-outcome is-goal" : "shot-outcome";
  outcome.textContent = shot.outcome;
  facts.append(xg, outcome);
  card.append(minute, name, facts);
  const action = shotAction(shot);
  if (action) {
    const kicker = document.createElement("p");
    kicker.className = action.person ? "shot-where" : "shot-setup";
    kicker.textContent = action.kicker;
    card.append(kicker);
    if (action.person) {
      const person = document.createElement("p");
      person.className = "shot-setup";
      person.textContent = action.person;
      card.append(person);
    }
  }
  const zone = zoneLabel(shot.shot_zone);
  if (zone) {
    const where = document.createElement("p");
    where.className = "shot-where";
    where.textContent = zone;
    card.append(where);
  }
}

function asNumber(value) {
  if (value === null || value === undefined || value === "") return null;
  const number = Number(value);
  return Number.isFinite(number) ? number : null;
}

function drawDelivery(pitch, shot) {
  pitch.querySelectorAll(".delivery").forEach((node) => node.remove());
  if (!shot?.setup_type || (samePlayer(shot) && shot.setup_type === "pass")) return;
  const x1 = asNumber(shot.setup_x);
  const y1 = asNumber(shot.setup_y);
  const x2 = asNumber(shot.setup_end_x) ?? asNumber(shot.location_x);
  const y2 = asNumber(shot.setup_end_y) ?? asNumber(shot.location_y);
  if (x1 === null || y1 === null || x2 === null || y2 === null) return;
  if (Math.hypot(x2 - x1, y2 - y1) < 0.8) return;
  const tone = shot.setup_type === "carry" || shot.setup_type === "rebound"
    ? "carry"
    : shot.pass_height === "High Pass"
      ? "high"
      : shot.pass_height === "Low Pass"
        ? "low"
        : "ground";
  const head = pitch.querySelector(".delivery-head");
  if (head) head.classList.toggle("carry", tone === "carry");
  const line = svgEl("line", {
    class: `delivery ${tone}`,
    x1, y1, x2, y2,
    "marker-end": "url(#delivery-arrow)",
  });
  const field = pitch.querySelector("g");
  field.insertBefore(line, field.querySelector(".dot"));
}

init();
