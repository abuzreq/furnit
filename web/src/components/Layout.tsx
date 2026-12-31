import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Link, NavLink, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { useStore } from '../state/store';
import { photoProblem, useMedia } from '../util';
import { useChosen } from '../state/useChosen';
import { Camera, Close, SearchIcon } from './Icons';

/** Start a search with a photo, from the button, a drop or a paste. */
export function usePhotoSearch() {
  const navigate = useNavigate();
  const location = useLocation();
  const { notify } = useStore();
  return (file: File | undefined | null) => {
    if (!file) return;
    const problem = photoProblem(file);
    if (problem) return notify(problem);
    const params = new URLSearchParams(location.pathname === '/search' ? location.search : '');
    params.delete('piece'); // a photo takes the place of a chosen piece
    navigate(`/search?${params}`, { state: { photo: file } });
  };
}

export function PhotoButton({ className, label = 'Use a photo' }: { className: string; label?: string }) {
  const input = useRef<HTMLInputElement>(null);
  const search = usePhotoSearch();
  return (
    <>
      <button type="button" className={className} onClick={() => input.current?.click()}>
        <Camera />
        <span className="photo-label">{label}</span>
      </button>
      <input
        ref={input}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        hidden
        onChange={(e) => {
          search(e.target.files?.[0]);
          e.target.value = '';
        }}
      />
    </>
  );
}

function PhotoDrop() {
  const search = usePhotoSearch();
  const latest = useRef(search);
  latest.current = search;
  const [over, setOver] = useState(false);

  useEffect(() => {
    let depth = 0;
    const hasFiles = (e: DragEvent) => e.dataTransfer?.types.includes('Files');
    const enter = (e: DragEvent) => {
      if (!hasFiles(e)) return;
      depth += 1;
      setOver(true);
    };
    const leave = (e: DragEvent) => {
      if (!hasFiles(e)) return;
      depth -= 1;
      if (depth <= 0) setOver(false);
    };
    const dragover = (e: DragEvent) => hasFiles(e) && e.preventDefault();
    const drop = (e: DragEvent) => {
      if (!hasFiles(e)) return;
      e.preventDefault();
      depth = 0;
      setOver(false);
      latest.current(e.dataTransfer?.files[0]);
    };
    const paste = (e: ClipboardEvent) => {
      const file = [...(e.clipboardData?.files ?? [])].find((f) => f.type.startsWith('image/'));
      if (!file) return;
      e.preventDefault();
      latest.current(file);
    };
    const events = { dragenter: enter, dragleave: leave, dragover, drop, paste } as Record<string, (e: never) => void>;
    for (const [name, fn] of Object.entries(events)) window.addEventListener(name, fn as EventListener);
    return () => {
      for (const [name, fn] of Object.entries(events)) window.removeEventListener(name, fn as EventListener);
    };
  }, []);

  return over ? <div className="drop-overlay">Drop the photo to search</div> : null;
}

export function Header() {
  const { counts, meta } = useStore();
  const [text, setText] = useState('');
  const navigate = useNavigate();
  const location = useLocation();
  const [params] = useSearchParams();
  const narrow = useMedia('(max-width: 759px)');
  // In the shop, a piece being matched sits in the search bar and stays while categories and filters change.
  const pieceId = location.pathname === '/' ? params.get('piece') ?? '' : '';
  const chosen = useChosen(pieceId);

  useEffect(() => setText(''), [location.pathname]);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!text.trim()) return;
    let q = text.trim();
    if (pieceId) {
      // Chosen filters join the words, where the search shows them as labels that can be removed.
      const type = meta?.types.find((t) => t.id === params.get('type'))?.label.replace(/ and .*/, '').replace('Storage', 'Storage furniture').toLowerCase();
      const width = params.get('width_max');
      const extra = [type, params.get('material'), params.get('colour'), params.get('brand') && `by ${params.get('brand')}`, width && `under ${width} cm wide`];
      q = [q, ...extra.filter((w) => w && !q.toLowerCase().includes(w.toLowerCase().replace(/s$/, '')))].join(', ');
    }
    const next = new URLSearchParams({ q });
    if (pieceId) next.set('piece', pieceId);
    navigate(`/search?${next}`);
  };

  // On a piece page the piece sets the active category through history state.
  const active =
    location.pathname === '/' ? params.get('type') ?? '' : location.pathname.startsWith('/piece/') ? location.state?.type : null;

  const letGo = () => {
    const next = new URLSearchParams(params);
    next.delete('piece');
    navigate(`/?${next}`);
  };
  const category = (type: string) => {
    const next = new URLSearchParams();
    if (type) next.set('type', type);
    if (pieceId) next.set('piece', pieceId);
    return `/${next.size ? `?${next}` : ''}`;
  };

  return (
    <header className="header">
      <div className="header-row">
        <Link to="/" className="logo">Furnit</Link>
        <form className="searchbar" role="search" onSubmit={submit}>
          <SearchIcon />
          {pieceId && (
            <span className="chosen">
              {chosen && (
                <Link to={`/piece/${encodeURIComponent(pieceId)}`} aria-label={`Matching ${chosen.name}`}>
                  <img src={chosen.img} alt="" />
                </Link>
              )}
              <button type="button" aria-label="Stop matching this piece" onClick={letGo}>
                <Close size={16} />
              </button>
            </span>
          )}
          <input
            type="search"
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder={pieceId ? (narrow ? 'Add words' : 'Add words, such as low walnut table') : narrow ? 'Describe a piece' : 'Describe what you’re looking for'}
            aria-label="Describe what you’re looking for"
          />
          <PhotoButton className="photo-btn" />
        </form>
        <nav className="main-nav" aria-label="Main">
          <NavLink to="/explore">Explore</NavLink>
          <NavLink to="/liked">Liked</NavLink>
          <NavLink to="/saved">Saved ({counts.saved})</NavLink>
        </nav>
      </div>
      <nav className="categories" aria-label="Categories">
        {[{ id: '', label: 'All' }, ...(meta?.types.filter((t) => t.count > 0) ?? [])].map((t) => (
          <Link key={t.id} to={category(t.id)} className={active === t.id ? 'active' : ''} aria-current={active === t.id ? 'page' : undefined}>
            {t.label}
          </Link>
        ))}
      </nav>
    </header>
  );
}

export const Footer = () => <footer className="footer">Furniture data and photos: Amazon Berkeley Objects, CC BY 4.0</footer>;

export { PhotoDrop };
