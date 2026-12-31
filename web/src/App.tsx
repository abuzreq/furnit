import { lazy, Suspense, useEffect, useLayoutEffect, useRef } from 'react';
import { Link, Outlet, Route, Routes, useLocation, useNavigationType } from 'react-router-dom';
import { Empty, Failed } from './components/Empty';
import { Footer, Header, PhotoDrop } from './components/Layout';
import Explore from './pages/Explore';
import Liked from './pages/Liked';
import Piece from './pages/Piece';
import Present from './pages/Present';
import Saved from './pages/Saved';
import Search from './pages/Search';
import Shop from './pages/Shop';
import Start from './pages/Start';
import { useStore } from './state/store';
import { useMedia } from './util';

const Lab = lazy(() => import('./pages/Lab'));

/** New pages start at the top; Back returns to where you were. */
function useScrollMemory() {
  const location = useLocation();
  const action = useNavigationType();
  const places = useRef(new Map<string, number>());
  const key = useRef(location.key);

  useEffect(() => {
    history.scrollRestoration = 'manual';
    const note = () => places.current.set(key.current, window.scrollY);
    window.addEventListener('scroll', note, { passive: true });
    return () => window.removeEventListener('scroll', note);
  }, []);

  useLayoutEffect(() => {
    key.current = location.key;
    if (action === 'POP') window.scrollTo(0, places.current.get(location.key) ?? 0);
    else if (!location.state?.keepScroll) window.scrollTo(0, 0);
  }, [location.key]);
}

function Shell() {
  const { pathname } = useLocation();
  const { metaError, loadMeta } = useStore();
  const narrow = useMedia('(max-width: 759px)');
  // The phone version of Explore has no header, as designed.
  const bare = narrow && pathname.startsWith('/explore');
  return (
    <div className="app">
      {!bare && <Header />}
      {metaError ? (
        <main className="page">
          <Failed message="We could not reach the shop." retry={loadMeta} />
        </main>
      ) : (
        <Outlet />
      )}
      <Footer />
      <PhotoDrop />
    </div>
  );
}

export default function App() {
  useScrollMemory();
  const { toast } = useStore();
  return (
    <>
      <Routes>
        <Route element={<Shell />}>
          <Route path="/" element={<Shop />} />
          <Route path="/search" element={<Search />} />
          <Route path="/piece/:id" element={<Piece />} />
          <Route path="/explore/:id?" element={<Explore />} />
          <Route path="/liked" element={<Liked />} />
          <Route path="/saved" element={<Saved />} />
          <Route
            path="*"
            element={
              <main className="page">
                <Empty title="There is nothing at this address" actions={<Link to="/" className="btn dark">Back to the shop</Link>} />
              </main>
            }
          />
        </Route>
        <Route path="/start" element={<div className="app"><Start /><Footer /></div>} />
        <Route path="/present" element={<Present />} />
        <Route path="/lab" element={<Suspense fallback={null}><Lab /></Suspense>} />
      </Routes>
      <div className="toast-area" role="status" aria-live="polite">
        {toast && <div className="toast">{toast}</div>}
      </div>
    </>
  );
}
