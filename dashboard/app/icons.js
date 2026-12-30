const PATHS = {
  menu: "M4 7h16M4 12h16M4 17h16",
  close: "M6 6l12 12M18 6L6 18",
  grid: "M4 4h7v9H4zM13 4h7v5h-7zM13 11h7v9h-7zM4 15h7v5H4z",
  bell: "M6 16V11a6 6 0 0 1 12 0v5l2 2H4zM10 21h4",
  pulse: "M3 12h4l3-7 4 14 3-7h4",
  shield: "M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6zM9 12l2 2 4-4",
  search: "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM16 16l5 5",
  alert: "M12 4l9 16H3zM12 10v4M12 17v.5",
  gauge: "M4 18a9 9 0 1 1 16 0M12 14l4-5",
  valve: "M3 8l9 5-9 5zM21 8l-9 5 9 5zM12 13V5M8 5h8",
  pipe: "M3 9h18v6H3zM8 7v10M16 7v10",
  check: "M4 12l5 5L20 6",
  drop: "M12 3s7 7.5 7 12a7 7 0 0 1-14 0c0-4.500 7-12 7-12z",
  down: "M3 6l6 6 4-4 8 9M21 11v6h-6",
};

export default function Icon({ name, size = 18 }) {
  return (
    <svg className="icon" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={PATHS[name]} />
    </svg>
  );
}

export function Platform() {
  return (
    <svg className="art" viewBox="0 0 120 70" aria-hidden="true">
      <circle cx="60" cy="34" r="30" fill="#dbe7ff" />
      <path d="M48 46L58 8h4l10 38M51 34h18M54 22h12" stroke="#121317" strokeWidth="2" fill="none" />
      <rect x="34" y="44" width="52" height="8" rx="3" fill="#8b5cf6" />
      <path d="M42 52v10M78 52v10" stroke="#121317" strokeWidth="3" />
      <path d="M14 62q8-6 16 0t16 0 16 0 16 0 16 0 16 0" stroke="#0ea5e9" strokeWidth="3" fill="none" />
    </svg>
  );
}
