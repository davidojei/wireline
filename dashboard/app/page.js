"use client";

import { useEffect, useState } from "react";
import Chart from "./chart";
import Icon, { Platform } from "./icons";
import { PROBLEMS, REPLAYS, plain } from "./words";

async function get(path) {
  const response = await fetch(`/replay-data/${path}.json`);
  if (!response.ok) throw new Error("Could not load this recording.");
  return response.json();
}

export default function Page() {
  const [list, setList] = useState([]);
  const [key, setKey] = useState("dhsv");
  const [data, setData] = useState(null);
  const [now, setNow] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [speed, setSpeed] = useState(1);
  const [menu, setMenu] = useState(false);

  useEffect(() => { get("index").then(setList).catch((e) => setError(e.message)); }, []);

  useEffect(() => {
    let current = true;
    setData(null); setNow(0); setPlaying(false); setError("");
    get(key)
      .then((d) => current && setData(d))
      .catch((e) => current && setError(e.message));
    return () => { current = false; };
  }, [key]);

  const last = data ? data.times.length - 1 : 0;

  useEffect(() => {
    if (!playing) return;
    const step = Math.max(1, Math.round(last / 300)); // about 30 seconds per replay
    const timer = setInterval(() => setNow((n) => Math.min(n + step * speed, last)), 100);
    return () => clearInterval(timer);
  }, [playing, last, speed]);

  const marks = data ? data.alarms.map((a) => data.times.indexOf(a.time)) : [];
  const raised = data ? data.alarms.filter((_, i) => marks[i] <= now) : [];

  // Same rule as the Python alerts: the last 3 minutes are all above the threshold
  const alerting = data && now >= 2 && data.scores.slice(now - 2, now + 1).every((v) => v >= data.threshold);
  const toggle = () => { if (now === last) setNow(0); setPlaying(!playing || now === last); };

  const shared = data && { upto: now, truth: data.truth, event: data.event, marks };
  const dots = ["#12a56b", "#8b5cf6", "#e0147a", "#f59e0b", "#0ea5e9"];
  const shown = list
    .map((r, i) => ({ id: r.id, name: REPLAYS[r.id]?.[0] ?? r.title, result: REPLAYS[r.id]?.[1], color: dots[i % 5] }))
    .filter((r) => `${r.name} ${r.result}`.toLowerCase().includes(search.toLowerCase()));
  const icons = { dhsv: "valve", hydrate: "pipe", "false-alarms": "check", "missed-productivity": "down", "missed-hydrate": "drop" };
  const tile = (color, icon, label, value, on) => (
    <div className="tile">
      <i style={{ background: color }}><Icon name={icon} size={22} /></i>
      <div>{label}<strong className={on ? "on" : ""}>{value}</strong></div>
    </div>
  );

  return (
    <div className="shell">
      <div className="topbar">
        <p className="brand"><Icon name="drop" size={24} />Wireline</p>
        <button className="burger" aria-label="Menu" aria-expanded={menu} aria-controls="menu"
          onClick={() => setMenu(!menu)}>
          <Icon name={menu ? "close" : "menu"} size={24} />
        </button>
      </div>
      <aside id="menu" className={menu ? "open" : ""} onClick={(e) => e.target.closest("a") && setMenu(false)}>
        <p className="brand"><Icon name="drop" size={26} />Wireline</p>
        <a className="here" href="#top"><Icon name="grid" />Dashboard</a>
        <a href="#warnings"><Icon name="bell" />Warnings</a>
        <a href="#sensors"><Icon name="pulse" />Sensors</a>
        <a href="#limits"><Icon name="shield" />Limits</a>
        <div className="note">
          <Platform />
          Research demo, not for running real wells. Does not process wireline logs.
          <a className="wide" href="#limits">See the limits</a>
        </div>
      </aside>

      <main id="top">
        <header>
          <h1>{data ? `Replaying ${data.well}` : "Oil well early warning"}</h1>
          <label className="search">
            <Icon name="search" />
            <input type="search" placeholder="Search recordings" value={search}
              aria-label="Search recordings" onChange={(e) => setSearch(e.target.value)} />
          </label>
          <div className="who">
            <a className="bell" href="#warnings" aria-label={`${raised.length} warnings`}>
              <Icon name="bell" size={22} />{raised.length > 0 && <b>{raised.length}</b>}
            </a>
            {data?.well}
            <span className="badge"><Icon name="valve" /></span>
          </div>
        </header>

        <nav className="quick" aria-label="Choose a recording">
          {shown.map((r) => (
            <button key={r.id} aria-pressed={r.id === key} onClick={() => setKey(r.id)}>
              <i style={{ background: r.color }}><Icon name={icons[r.id]} size={16} /></i>
              <span>{r.name}<small>{r.result}</small></span>
            </button>
          ))}
          {!shown.length && <p className="muted">No recording matches.</p>}
        </nav>

        <div className="grid">
          <div className="col">
            {error && <p className="panel">{error}</p>}
            {!data && !error && <p className="panel">Loading…</p>}
            {data && (
              <>
                <section className="panel">
                  <div className="tiles">
                    {tile("#e6e9fb", "pulse", "Right now", alerting ? "Warning" : "No warning", alerting)}
                    {tile("#fde8ec", "bell", "Warnings so far", raised.length)}
                    {tile("#fdf7d8", "gauge", "Concern / warning line",
                      `${data.scores[now].toFixed(1)} / ${data.threshold.toFixed(1)}`)}
                  </div>
                  <div className="controls">
                    <button className="dark" onClick={toggle}>{playing && now < last ? "Pause" : "Play"}</button>
                    <input type="range" min="0" max={last} value={now} aria-label="Move through time"
                      onChange={(e) => { setPlaying(false); setNow(Number(e.target.value)); }} />
                    <span className="muted">{data.times[now].replace("T", " ").slice(0, 16)}</span>
                  </div>
                  <div className="pills" aria-label="Playback speed">
                    {[1, 2, 4].map((v) => (
                      <button key={v} aria-pressed={speed === v} onClick={() => setSpeed(v)}>{v}×</button>
                    ))}
                  </div>
                  <div className="chart">
                    <Chart big title="Concern level over time" values={data.scores}
                      threshold={data.threshold} {...shared} />
                  </div>
                </section>

                <section className="panel scroll" id="warnings">
                  <h2>Warnings</h2>
                  <table>
                    <thead><tr><th>Time</th><th>Possible problem</th><th>Why</th></tr></thead>
                    <tbody>
                      {raised.slice().reverse().map((a) => (
                        <tr key={a.time}>
                          <td className="when">{a.time.slice(11, 16)}</td>
                          <td><div className="what"><i><Icon name="alert" size={16} /></i>{PROBLEMS[a.event] ?? "Unknown"}</div></td>
                          <td>{a.reasons.map((r) => <div key={r}>{plain(r)}</div>)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {!raised.length && <p className="muted">None yet. This does not prove the well is healthy.</p>}
                </section>

                <div className="pair" id="sensors">
                  <div className="chart panel">
                    <Chart title="Pressure at the top of the well" values={data.pressure} {...shared}
                      unit=" MPa" scale={1e6} />
                  </div>
                  <div className="chart panel">
                    <Chart title="Temperature at the top of the well" values={data.temperature}
                      {...shared} unit=" °C" />
                  </div>
                </div>
              </>
            )}
          </div>

          <div className="col">
            <section className="panel recordings">
              <h2>Recordings</h2>
              {shown.map((r) => (
                <button className="rec" key={r.id} aria-pressed={r.id === key} onClick={() => setKey(r.id)}>
                  <i style={{ background: r.color }}><Icon name={icons[r.id]} /></i>
                  <div>
                    {r.name}<span>{r.result}</span>
                    <div className="bar" title="How much has played">
                      <em style={{ background: r.color, width: `${r.id === key && last ? (100 * now) / last : 0}%` }} />
                    </div>
                  </div>
                </button>
              ))}
              {!shown.length && <p className="muted">No recording matches.</p>}
              {data && <button className="wide" onClick={toggle}>{playing && now < last ? "Pause" : "Play recording"}</button>}
            </section>
            <section className="panel centre" id="limits">
              <Platform />
              <h2>How far to trust this</h2>
              <p className="muted">
                In testing: about 2.8 false warnings per day of healthy running (target 1), and it
                often names the wrong problem. Amber shading: problem building up. Pink: set in.
                The system cannot see the shading. Recordings were chosen to show successes and
                failures. Data: Petrobras 3W, CC BY 4.0.
              </p>
            </section>
          </div>
        </div>
      </main>
    </div>
  );
}
