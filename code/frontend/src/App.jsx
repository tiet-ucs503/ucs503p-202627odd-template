import React, { useEffect } from 'react';
import { Routes, Route, Navigate, useLocation, useNavigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import ProtectedRoute       from './components/ProtectedRoute';
import LoginPage            from './pages/LoginPage';
import RegisterPage         from './pages/RegisterPage';
import FeedPage             from './pages/FeedPage';
import ExplorePage          from './pages/ExplorePage';
import CreatePostPage       from './pages/CreatePostPage';
import PostDetailPage       from './pages/PostDetailPage';
import ProfilePage          from './pages/ProfilePage';
import DestinationDetailPage from './pages/DestinationDetailPage';
import SavedPage from './pages/SavedPage';
import NotificationsPage from './pages/NotificationsPage';
import { NotificationsProvider } from './context/NotificationsContext';
import IntroCanvas from './components/intro/IntroCanvas';

function IntroHome() {
  const navigate = useNavigate();

  return (
    <IntroCanvas
      onExplore={() => navigate('/explore')}
      onLogin={() => navigate('/login')}
      onCreateAccount={() => navigate('/register')}
    />
  );
}

function RouteFocusManager() {
  const { pathname } = useLocation();
  const { loading } = useAuth();

  useEffect(() => {
    if (loading) return undefined;

    let target = null;
    let previousTabIndex = null;
    const frame = window.requestAnimationFrame(() => {
      target = document.querySelector('main') || document.querySelector('h1');
      if (!target) return;
      previousTabIndex = target.getAttribute('tabindex');
      if (previousTabIndex === null) target.setAttribute('tabindex', '-1');
      target.focus();
    });

    return () => {
      window.cancelAnimationFrame(frame);
      if (target && previousTabIndex === null) target.removeAttribute('tabindex');
    };
  }, [pathname, loading]);

  return null;
}
/**
 * App.jsx - Root component with full MVP routing.
 *
 * Public routes (no auth required by API):
 *   /               → IntroCanvas   (intro and landing screen)
 *   /login           → LoginPage
 *   /register        → RegisterPage
 *   /explore         → ExplorePage
 *   /post/:postId    → PostDetailPage
 *   /profile/:userId → ProfilePage
 *   /destination/:destinationId → DestinationDetailPage
 *
 * Protected routes (Bearer token required):
 *   /feed           → FeedPage      (GET /feed requires auth)
 *   /create-post    → CreatePostPage
 *
 * AuthProvider wraps the entire tree — every component can call useAuth().
 * BrowserRouter is provided by main.jsx.
 */
export default function App() {
  return (
    <AuthProvider>
      <NotificationsProvider>
      <RouteFocusManager />
      <Routes>
        {/* ── Public ── */}
        <Route path="/"         element={<IntroHome />} />
        <Route path="/login"    element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />

        {/* Public discovery — no token needed to view */}
        <Route path="/explore"                      element={<ExplorePage />} />
        <Route path="/post/:postId"                 element={<PostDetailPage />} />
        <Route path="/profile/:userId"              element={<ProfilePage />} />
        <Route path="/destination/:destinationId"   element={<DestinationDetailPage />} />

        {/* ── Protected ── */}
        <Route element={<ProtectedRoute />}>
          <Route path="/feed"        element={<FeedPage />} />
          <Route path="/create-post" element={<CreatePostPage />} />
          <Route path="/saved"       element={<SavedPage />} />
          <Route path="/notifications" element={<NotificationsPage />} />
        </Route>

        {/* Catch-all */}
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
      </NotificationsProvider>
    </AuthProvider>
  );
}
