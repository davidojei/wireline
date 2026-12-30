// Everyday wording for the screen. Technical codes stay in the API and the docs.
export const PROBLEMS = {
  1: "Sudden rise in water and sediment",
  2: "Underground safety valve shut by itself",
  4: "Unsteady flow",
  5: "Rapid drop in output",
  7: "Mineral build-up in the flow control valve",
  8: "Ice-like blockage in the main pipe",
  9: "Ice-like blockage in the service pipe",
};

export const REPLAYS = {
  dhsv: ["Safety valve shuts", "Warned early"],
  hydrate: ["Pipe blockage", "Warned, but maybe by luck"],
  "false-alarms": ["Healthy well", "Many false warnings"],
  "missed-productivity": ["Output drops", "Warned too soon, not counted"],
  "missed-hydrate": ["Service pipe blockage", "Missed completely"],
};

const SENSORS = {
  "P-TPT": "Wellhead pressure", "T-TPT": "Wellhead temperature",
  "P-PDG": "Pressure deep in the well", QGL: "Injected gas flow",
  "ABER-CKP": "Main control valve opening", "T-MON-CKP": "Temperature before the control valve",
  "P-MON-CKP": "Pressure before the control valve",
};

const PATTERNS = {
  "last 5 min vs last hour": "changed compared with the past hour",
  "how much it varied, last 5 min": "was unsteady in the last 5 minutes",
  "how much it varied, last hour": "was unsteady over the last hour",
  "trend, last 15 min": "has been rising or falling",
  "share of last 15 min frozen": "stopped changing (possible sensor fault)",
  "valve change, last 15 min": "moved recently",
};

export function plain(reason) {
  const [code, pattern] = reason.split(": ");
  const name = SENSORS[code] ?? (code.startsWith("ESTADO-") ? `Valve ${code.slice(7)}` : `Sensor ${code}`);
  return `${name} ${PATTERNS[pattern] ?? pattern}`;
}
