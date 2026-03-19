type CardIconProps = {
  icon: string;
  size?: number;
  className?: string;
};

const ICON_MAP: Record<string, string> = {
  clipboard: "\u{1F4CB}",
  bug: "\u{1F41B}",
  star: "\u{2B50}",
  bolt: "\u{26A1}",
  flag: "\u{1F6A9}",
  rocket: "\u{1F680}",
  target: "\u{1F3AF}",
  gear: "\u{2699}\uFE0F",
  chat: "\u{1F4AC}",
  doc: "\u{1F4C4}",
  chart: "\u{1F4CA}",
  lock: "\u{1F512}",
  globe: "\u{1F310}",
  user: "\u{1F464}",
  calendar: "\u{1F4C5}",
  check: "\u{2705}",
  warning: "\u{26A0}\uFE0F",
  info: "\u{2139}\uFE0F",
  heart: "\u{2764}\uFE0F",
  fire: "\u{1F525}",
};

export const CardIcon = ({ icon, size = 16, className = "" }: CardIconProps) => {
  const emoji = ICON_MAP[icon];
  if (!emoji) return null;

  return (
    <span
      className={className}
      style={{ fontSize: size, lineHeight: 1 }}
      role="img"
      aria-label={icon}
    >
      {emoji}
    </span>
  );
};

export const ICON_NAMES = Object.keys(ICON_MAP);
