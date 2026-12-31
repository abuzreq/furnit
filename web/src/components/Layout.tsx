import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Link, NavLink, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { useStore } from '../state/store';
import { photoProblem, useMedia } from '../util';
import { Camera, SearchIcon } from './Icons';

/** Start a search with a photo, from the button, a drop or a paste. */
export function usePhotoSearch() {
  const navigate = useNavigate();
  const location = useLocation();
  const [params] = useSearchParams();
  const { notify } = useStore();
  return (file: File | undefined | null) => {
    if (!file) return;
    const problem = photoProblem(file);
    if (problem) return notify(problem);
    const onSearch = location.pathname === '/search';
    const q = onSearch ? params.get('q') : null;
    navigate(q ? `/search?q=${encodeURIComponent(q)}` : '/search', { state: { photo: file } });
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

  useEffect(() => setText(''), [location.pathname]);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (text.trim()) navigate(`/search?q=${encodeURIComponent(text.trim())}`);
  };

  // On a piece page the piece sets the active category through history state.
  const active =
    location.pathname === '/' ? params.get('type') ?? '' : location.pathname.startsWith('/piece/') ? location.state?.type : null;

  return (
    <header className="header">
      <div className="header-row">
        <Link to="/" className="logo">Furnit</Link>
        <form className="searchbar" role="search" onSubmit={submit}>
          <SearchIcon />
          <input
            type="search"
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder={narrow ? 'Describe a piece' : 'Describe what you’re looking for'}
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
          <Link key={t.id} to={t.id ? `/?type=${t.id}` : '/'} className={active === t.id ? 'active' : ''} aria-current={active === t.id ? 'page' : undefined}>
            {t.label}
          </Link>
        ))}
      </nav>
    </header>
  );
}

export const Footer = () => <footer className="footer">Furniture data and photos: Amazon Berkeley Objects, CC BY 4.0</footer>;

export { PhotoDrop };
