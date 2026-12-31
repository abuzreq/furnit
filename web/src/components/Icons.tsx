type Props = { size?: number; fill?: string };

const Icon = ({ d, size = 20, fill = 'none', children }: Props & { d?: string; children?: React.ReactNode }) => (
  <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill={fill} stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
    {d && <path d={d} />}
    {children}
  </svg>
);

export const ThumbUp = (p: Props) => (
  <Icon {...p} d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.700l1.38-9a2 2 0 0 0-2-2.300zM7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3" />
);
export const ThumbDown = (p: Props) => (
  <Icon {...p} d="M10 15v4a3 3 0 0 0 3 3l4-9V2H5.720a2 2 0 0 0-2 1.700l-1.38 9a2 2 0 0 0 2 2.300zM17 2h2.670A2.310 2.310 0 0 1 22 4v7a2.310 2.310 0 0 1-2.33 2H17" />
);
export const Bookmark = (p: Props) => <Icon {...p} d="M7 4h10v16l-5-4-5 4z" />;
export const SearchIcon = () => <Icon d="M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM16 16l4 4" />;
export const Camera = () => (
  <Icon size={22} d="M4 8h4l1.500-2.500h5L16 8h4v11H4z">
    <circle cx="12" cy="13" r="3.400" />
  </Icon>
);
export const Close = (p: Props) => <Icon {...p} d="M6 6l12 12M18 6L6 18" />;
export const Chevron = () => (
  <svg aria-hidden="true" width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth="1.8">
    <path d="M2 4l4 4 4-4" />
  </svg>
);
export const Tick = () => (
  <svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#fff" strokeWidth="2.400" strokeLinecap="round" strokeLinejoin="round">
    <path d="M3 8.500l3.200 3L13 4.500" />
  </svg>
);
