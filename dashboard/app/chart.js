const W = 800, H = 130;

// One rectangle per unbroken stretch, so long replays stay fast.
function spans(truth, event) {
  const out = [];
  truth.forEach((c, i) => {
    if (!event || (c !== event && c !== event + 100)) return;
    const last = out[out.length - 1];
    const fault = c === event;
    if (last && last.to === i - 1 && last.fault === fault) last.to = i;
    else out.push({ from: i, to: i, fault });
  });
  return out;
}

// Draws only up to `upto`, so the replay never shows the future.
export default function Chart({ title, values, upto, truth, event, threshold, marks = [], unit = "", scale = 1, big }) {
  const seen = values.slice(0, upto + 1);
  const known = seen.filter((v) => v !== null);
  if (threshold !== undefined) known.push(threshold);
  const low = known.reduce((a, b) => Math.min(a, b), Infinity);
  const high = known.reduce((a, b) => Math.max(a, b), -Infinity);
  const x = (i) => (i / Math.max(values.length - 1, 1)) * W;
  const y = (v) => H - 5 - ((v - low) / (high - low || 1)) * (H - 10);
  let path = "", pen = "M";
  seen.forEach((v, i) => {
    if (v === null) { pen = "M"; return; }
    path += `${pen}${x(i).toFixed(1)},${y(v).toFixed(1)}`;
    pen = "L";
  });
  const show = (v) => `${(v / scale).toFixed(1)}${unit}`;
  return (
    <section className={big ? "panel big" : "panel"}>
      <h2>{title}</h2>
      {known.length === 0 ? <p className="muted">No readings from this sensor.</p> : (
        <>
        <p className="range">high {show(high)}, low {show(low)}</p>
        <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" role="img" aria-label={title}>
          {[0.1, 0.3, 0.5, 0.7, 0.9].map((g) => (
            <line key={g} x1="0" x2={W} y1={g * H} y2={g * H} stroke="var(--edge)"
              vectorEffect="non-scaling-stroke" />
          ))}
          {spans(truth.slice(0, upto + 1), event).map((s) => (
            <rect key={s.from} x={x(s.from)} width={x(s.to) - x(s.from) + W / values.length}
              height={H} fill={s.fault ? "var(--fault)" : "var(--dev)"} />
          ))}
          {threshold !== undefined && (
            <line x1="0" x2={W} y1={y(threshold)} y2={y(threshold)}
              stroke="var(--alarm)" strokeDasharray="6 4" />
          )}
          <path d={path} fill="none" stroke="var(--line)" vectorEffect="non-scaling-stroke" />
          {marks.filter((i) => i <= upto).map((i) => (
            <line key={i} x1={x(i)} x2={x(i)} y1="0" y2={H} stroke="var(--alarm)"
              vectorEffect="non-scaling-stroke" />
          ))}
        </svg>
        </>
      )}
    </section>
  );
}
