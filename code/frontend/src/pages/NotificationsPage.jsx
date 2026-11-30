import React, { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { getNotifications, markAllRead, markRead } from '../api/notifications';
import { useNotifications } from '../context/NotificationsContext';
import { formatError } from '../utils/formatError';
import { mediaUrl } from '../utils/mediaUrl';
import { timeAgo } from '../utils/timeAgo';
import Avatar from '../components/Avatar';
import Navbar from '../components/Navbar';

const PAGE_SIZE = 20;

function getTarget(notification) {
  if (notification.type === 'follow') {
    return notification.actor?.id ? `/profile/${notification.actor.id}` : null;
  }
  if ((notification.type === 'like' || notification.type === 'comment') && notification.post?.id) {
    return `/post/${notification.post.id}`;
  }
  return null;
}

function getMessage(notification) {
  const actorName = notification.actor?.full_name || notification.actor?.username || 'A traveler';
  if (notification.type === 'follow') return `${actorName} started following you`;
  if (notification.type === 'like') return `${actorName} liked your post`;
  if (notification.type === 'comment') return `${actorName} commented on your post`;
  return `${actorName} interacted with you`;
}

export default function NotificationsPage() {
  const navigate = useNavigate();
  const { unreadCount, refresh, syncCount, decrementUnread, clearUnread } = useNotifications();
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [moreLoading, setMoreLoading] = useState(false);
  const [markingAll, setMarkingAll] = useState(false);
  const [error, setError] = useState('');
  const [moreError, setMoreError] = useState('');
  const [actionError, setActionError] = useState('');
  const [openingId, setOpeningId] = useState(null);

  const loadNotifications = useCallback(async () => {
    setLoading(true);
    setError('');
    setMoreError('');
    setActionError('');
    try {
      const response = await getNotifications({ skip: 0, limit: PAGE_SIZE, unreadOnly });
      setItems(response.data.items ?? []);
      setTotal(response.data.total ?? 0);
      if (typeof response.data.unread_count === 'number') syncCount(response.data.unread_count);
      else refresh();
    } catch (err) {
      setError(formatError(err, 'Could not load notifications.'));
    } finally {
      setLoading(false);
    }
  }, [unreadOnly, syncCount, refresh]);

  useEffect(() => {
    loadNotifications();
  }, [loadNotifications]);

  const loadMore = async () => {
    if (moreLoading || items.length >= total) return;
    setMoreLoading(true);
    setMoreError('');
    try {
      const response = await getNotifications({ skip: items.length, limit: PAGE_SIZE, unreadOnly });
      const nextItems = response.data.items ?? [];
      setItems((current) => {
        const existingIds = new Set(current.map((notification) => notification.id));
        return [...current, ...nextItems.filter((notification) => !existingIds.has(notification.id))];
      });
      setTotal(response.data.total ?? total);
      if (typeof response.data.unread_count === 'number') syncCount(response.data.unread_count);
    } catch (err) {
      setMoreError(formatError(err, 'Could not load more notifications.'));
    } finally {
      setMoreLoading(false);
    }
  };

  const handleOpen = async (event, notification, target) => {
    event.preventDefault();
    if (openingId === notification.id) return;
    setActionError('');
    if (notification.is_read) {
      if (target) navigate(target);
      return;
    }

    setOpeningId(notification.id);
    try {
      await markRead(notification.id);
      if (unreadOnly) {
        setItems((current) => current.filter((item) => item.id !== notification.id));
        setTotal((count) => Math.max(0, count - 1));
      } else {
        setItems((current) => current.map((item) => item.id === notification.id ? { ...item, is_read: true } : item));
      }
      decrementUnread();
      refresh();
      if (target) navigate(target);
    } catch (err) {
      if (err?.response?.status === 404) {
        setItems((current) => current.filter((item) => item.id !== notification.id));
        setTotal((count) => Math.max(0, count - 1));
        decrementUnread();
        refresh();
        if (target) navigate(target);
      } else {
        setActionError(formatError(err, 'Could not mark this notification as read.'));
      }
    } finally {
      setOpeningId(null);
    }
  };

  const handleMarkAll = async () => {
    if (markingAll || unreadCount === 0) return;
    setMarkingAll(true);
    setActionError('');
    try {
      await markAllRead();
      clearUnread();
      refresh();
      if (unreadOnly) {
        setItems([]);
        setTotal(0);
      } else {
        setItems((current) => current.map((item) => ({ ...item, is_read: true })));
      }
    } catch (err) {
      setActionError(formatError(err, 'Could not mark all notifications as read.'));
    } finally {
      setMarkingAll(false);
    }
  };

  return (
    <div className="app-shell">
      <Navbar />
      <main className="page-container notifications-page">
        <header className="page-header notifications-page-header">
          <div>
            <span className="notifications-kicker">YOUR TRAVEL CIRCLE</span>
            <h1 className="section-title">Notifications</h1>
            <p className="page-subtitle">Stay close to the people and stories moving your journey.</p>
          </div>
          <button type="button" className="btn-secondary-sm" onClick={handleMarkAll} disabled={markingAll || unreadCount === 0}>
            {markingAll ? 'Updating…' : 'Mark all as read'}
          </button>
        </header>

        <div className="notifications-toolbar">
          <div className="notification-filter" role="group" aria-label="Filter notifications">
            <button type="button" onClick={() => setUnreadOnly(false)} aria-pressed={!unreadOnly}>
              All
            </button>
            <button type="button" onClick={() => setUnreadOnly(true)} aria-pressed={unreadOnly}>
              Unread {unreadCount > 0 && <span>{unreadCount}</span>}
            </button>
          </div>
          <span className="notifications-total">{total} {total === 1 ? 'notification' : 'notifications'}</span>
        </div>

        {actionError && <div className="notification-error" role="alert">{actionError}</div>}

        {loading && (
          <div className="notifications-loading" aria-label="Loading notifications">
            {[1, 2, 3].map((item) => <div key={item} className="notification-skeleton" />)}
          </div>
        )}

        {!loading && error && (
          <div className="state-card error-card" role="alert">
            <h2>Could not load notifications</h2>
            <p>{error}</p>
            <button type="button" className="btn-secondary-sm" onClick={loadNotifications}>Retry</button>
          </div>
        )}

        {!loading && !error && items.length === 0 && (
          <div className="state-card empty-card">
            <div className="state-icon" aria-hidden="true">◌</div>
            <h2>{unreadOnly ? 'You’re all caught up' : 'No notifications yet'}</h2>
            <p>{unreadOnly ? 'New activity will appear here when it arrives.' : 'Follow travelers and share stories to start conversations.'}</p>
            {!unreadOnly && <Link to="/explore" className="btn-primary-sm">Explore travelers</Link>}
          </div>
        )}

        {!loading && !error && items.length > 0 && (
          <div className="notifications-list">
            {items.map((notification) => {
              const actor = notification.actor;
              const actorName = actor?.full_name || actor?.username || 'Traveler';
              const initial = actorName[0]?.toUpperCase() || '?';
              const target = getTarget(notification);
              const preview = notification.post?.content_preview;
              const unavailablePost = (notification.type === 'like' || notification.type === 'comment') && !notification.post;
              const content = (
                <>
                  <span className="notification-avatar">
                    <Avatar src={actor?.profile_picture_url} alt={actor?.username || 'Traveler'} initials={initial} />
                  </span>
                  <span className="notification-copy">
                    <span className="notification-message">{getMessage(notification)}</span>
                    {preview && <span className="notification-preview">“{preview}”</span>}
                    {unavailablePost && <span className="notification-preview">This post is no longer available.</span>}
                    <time className="notification-time" dateTime={notification.created_at}>{timeAgo(notification.created_at)}</time>
                  </span>
                  {notification.post?.image_url && (
                    <span className="notification-thumbnail-wrap">
                      <img
                        src={mediaUrl(notification.post.image_url)}
                        alt={`${actorName}’s travel story`}
                        className="notification-thumbnail"
                        onError={(event) => { event.currentTarget.style.display = 'none'; }}
                      />
                    </span>
                  )}
                  {!notification.is_read && <span className="notification-unread-dot" aria-label="Unread" />}
                </>
              );
              const className = `notification-row${notification.is_read ? '' : ' is-unread'}${openingId === notification.id ? ' is-opening' : ''}`;

              return target ? (
                <Link
                  key={notification.id}
                  to={target}
                  className={className}
                  onClick={(event) => handleOpen(event, notification, target)}
                >
                  {content}
                </Link>
              ) : (
                <button
                  key={notification.id}
                  type="button"
                  className={className}
                  onClick={(event) => handleOpen(event, notification, null)}
                  disabled={openingId === notification.id}
                >
                  {content}
                </button>
              );
            })}
          </div>
        )}

        {moreError && (
          <div className="notification-error" role="alert">
            <p>{moreError}</p>
            <button type="button" className="btn-secondary-sm" onClick={loadMore} disabled={moreLoading}>Retry</button>
          </div>
        )}

        {!loading && !error && items.length < total && (
          <div className="load-more-row">
            <button type="button" className="btn-secondary-sm" onClick={loadMore} disabled={moreLoading}>
              {moreLoading ? 'Loading…' : 'Load more notifications'}
            </button>
          </div>
        )}
      </main>
    </div>
  );
}
