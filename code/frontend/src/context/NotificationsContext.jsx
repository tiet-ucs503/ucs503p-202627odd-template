import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import { getUnreadCount } from '../api/notifications';
import { useAuth } from './AuthContext';

const NotificationsContext = createContext(null);
const POLL_INTERVAL_MS = 45_000;

export function NotificationsProvider({ children }) {
  const { user } = useAuth();
  const [unreadCount, setUnreadCount] = useState(0);
  const userIdRef = useRef(user?.id ?? null);
  userIdRef.current = user?.id ?? null;

  const refresh = useCallback(async () => {
    const requestedByUserId = userIdRef.current;
    if (!requestedByUserId) {
      setUnreadCount(0);
      return 0;
    }
    try {
      const response = await getUnreadCount();
      const count = Math.max(0, Number(response.data?.unread_count) || 0);
      if (userIdRef.current === requestedByUserId) setUnreadCount(count);
      return count;
    } catch {
      return null;
    }
  }, []);

  const syncCount = useCallback((count) => {
    if (userIdRef.current) setUnreadCount(Math.max(0, Number(count) || 0));
  }, []);

  const decrementUnread = useCallback(() => {
    setUnreadCount((count) => Math.max(0, count - 1));
  }, []);

  const clearUnread = useCallback(() => setUnreadCount(0), []);

  useEffect(() => {
    const userId = user?.id;
    setUnreadCount(0);
    if (!userId) return undefined;

    let active = true;
    const sync = async () => {
      try {
        const response = await getUnreadCount();
        if (!active || userIdRef.current !== userId) return;
        setUnreadCount(Math.max(0, Number(response.data?.unread_count) || 0));
      } catch {
        // Keep the last known count and retry at the next poll or visibility change.
      }
    };
    const onVisibilityChange = () => {
      if (document.visibilityState === 'visible') sync();
    };

    if (document.visibilityState === 'visible') sync();
    const intervalId = window.setInterval(() => {
      if (document.visibilityState === 'visible') sync();
    }, POLL_INTERVAL_MS);
    document.addEventListener('visibilitychange', onVisibilityChange);

    return () => {
      active = false;
      window.clearInterval(intervalId);
      document.removeEventListener('visibilitychange', onVisibilityChange);
    };
  }, [user?.id]);

  const value = useMemo(() => ({ unreadCount, refresh, syncCount, decrementUnread, clearUnread }), [
    unreadCount,
    refresh,
    syncCount,
    decrementUnread,
    clearUnread,
  ]);

  return <NotificationsContext.Provider value={value}>{children}</NotificationsContext.Provider>;
}

export function useNotifications() {
  const context = useContext(NotificationsContext);
  if (!context) throw new Error('useNotifications must be used within a <NotificationsProvider>');
  return context;
}
