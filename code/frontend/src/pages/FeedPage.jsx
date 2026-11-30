import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { getFeed } from '../api/feed';
import { getSuggestedUsers } from '../api/users';
import { deletePost } from '../api/posts';
import { formatError } from '../utils/formatError';
import Navbar from '../components/Navbar';
import PostCard from '../components/PostCard';
import Avatar from '../components/Avatar';
import FollowButton from '../components/FollowButton';

/**
 * FeedPage - Main social feed on Travel Sphere.
 * Shows posts from followed users via GET /api/feed.
 */
export default function FeedPage() {
  const { user } = useAuth();
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [moreLoading, setMoreLoading] = useState(false);
  const [moreError, setMoreError] = useState('');
  const [suggestions, setSuggestions] = useState([]);
  const [suggestionsLoading, setSuggestionsLoading] = useState(false);
  const [suggestionsError, setSuggestionsError] = useState('');

  const loadFeed = async () => {
    setLoading(true);
    setError('');
    setMoreError('');
    setItems([]);
    setSuggestionsError('');
    try {
      const res = await getFeed(0, 20);
      setItems(res.data.items ?? []);
      setTotal(res.data.total ?? 0);
      if ((res.data.total ?? 0) === 0) await loadSuggestions();
    } catch (err) {
      setError(formatError(err, 'Unable to load your travel feed. Please verify the backend is running.'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadFeed();
  }, []);

  const loadSuggestions = async () => {
    setSuggestionsLoading(true);
    setSuggestionsError('');
    try {
      const res = await getSuggestedUsers(6);
      setSuggestions(res.data ?? []);
    } catch (err) {
      setSuggestionsError(formatError(err, 'Could not load suggested travelers.'));
    } finally {
      setSuggestionsLoading(false);
    }
  };

  const loadMore = async () => {
    if (moreLoading || items.length >= total) return;
    setMoreLoading(true);
    setMoreError('');
    try {
      const res = await getFeed(items.length, 20);
      const nextItems = res.data.items ?? [];
      setItems((current) => {
        const existingIds = new Set(current.map((post) => post.id));
        return [...current, ...nextItems.filter((post) => !existingIds.has(post.id))];
      });
      setTotal(res.data.total ?? total);
    } catch (err) {
      setMoreError(formatError(err, 'Could not load more feed stories.'));
    } finally {
      setMoreLoading(false);
    }
  };

  const handleDelete = async (postId) => {
    try {
      await deletePost(postId);
      setItems((prev) => prev.filter((p) => p.id !== postId));
      setTotal((count) => Math.max(0, count - 1));
    } catch (err) {
      alert(formatError(err, 'Failed to delete post.'));
    }
  };

  return (
    <div className="app-shell">
      <Navbar />

      <main className="page-container">
        {/* Welcome Context Banner */}
        <section className="feed-hero-banner">
          <div className="feed-hero-badge">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <circle cx="12" cy="12" r="10"></circle>
              <polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"></polygon>
            </svg>
            <span>Explorer Feed</span>
          </div>
          <h1 className="feed-hero-title">
            Welcome back, {user?.full_name ? user.full_name.split(' ')[0] : user?.username || 'Explorer'}
          </h1>
          <p className="feed-hero-subtitle">
            Catch up on the latest journeys, tips, and moments from travelers you follow.
          </p>
          <div className="feed-hero-actions">
            <Link to="/create-post" className="btn-primary-sm">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <line x1="12" y1="5" x2="12" y2="19"></line>
                <line x1="5" y1="12" x2="19" y2="12"></line>
              </svg>
              <span>Share a Story</span>
            </Link>
            <Link to="/explore" className="btn-secondary-sm">
              <span>Explore All</span>
            </Link>
          </div>
        </section>

        {/* Loading State: Skeletons */}
        {loading && (
          <div className="skeleton-feed">
            {[1, 2, 3].map((n) => (
              <div key={n} className="skeleton-card">
                <div className="skeleton-header">
                  <div className="skeleton-circle"></div>
                  <div className="skeleton-lines">
                    <div className="skeleton-line w-40"></div>
                    <div className="skeleton-line w-20"></div>
                  </div>
                </div>
                <div className="skeleton-image"></div>
                <div className="skeleton-body">
                  <div className="skeleton-line w-80"></div>
                  <div className="skeleton-line w-60"></div>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Error State */}
        {error && !loading && (
          <div className="state-card error-card">
            <div className="state-icon error-icon">
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <circle cx="12" cy="12" r="10"></circle>
                <line x1="12" y1="8" x2="12" y2="12"></line>
                <line x1="12" y1="16" x2="12.01" y2="16"></line>
              </svg>
            </div>
            <h3>Could not load feed</h3>
            <p>{error}</p>
            <button onClick={loadFeed} className="btn-secondary-sm">
              Try Again
            </button>
          </div>
        )}

        {/* Empty State */}
        {!loading && !error && items.length === 0 && (
          <div className="state-card empty-card">
            <div className="state-icon">
              <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                <circle cx="12" cy="12" r="10"></circle>
                <path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20"></path>
                <path d="M2 12h20"></path>
              </svg>
            </div>
            <h3>Your travel feed is empty</h3>
            <p>Follow travelers to see their posts here. Find someone whose journeys inspire you.</p>
            <div className="empty-actions">
              <Link to="/explore" className="btn-primary-sm">
                Discover Explorers & Posts
              </Link>
              <Link to="/create-post" className="btn-secondary-sm">
                Post Your Own Journey
              </Link>
            </div>
          </div>
        )}

        {!loading && !error && items.length === 0 && (
          <section className="suggested-travelers-panel">
            <div className="suggested-travelers-heading">
              <span className="feed-hero-badge">START YOUR CIRCLE</span>
              <h2>Suggested travelers</h2>
              <p>Meet explorers whose stories can shape your next journey.</p>
            </div>
            {suggestionsLoading && <p className="state-empty-subtle">Finding travelers…</p>}
            {suggestionsError && (
              <div className="state-empty-subtle" role="alert">
                <p>{suggestionsError}</p>
                <button type="button" className="btn-secondary-sm" onClick={loadSuggestions}>Retry</button>
              </div>
            )}
            {!suggestionsLoading && !suggestionsError && suggestions.length === 0 && (
              <p className="state-empty-subtle">No traveler suggestions yet. Check back soon.</p>
            )}
            {!suggestionsLoading && !suggestionsError && suggestions.length > 0 && (
              <div className="suggested-travelers-list">
                {suggestions.map((traveler) => {
                  const initial = (traveler.full_name || traveler.username || '?')[0].toUpperCase();
                  return (
                    <article className="suggested-traveler-row" key={traveler.id}>
                      <Link to={`/profile/${traveler.id}`} className="suggested-traveler-profile">
                        <Avatar src={traveler.profile_picture_url} alt={traveler.username} initials={initial} />
                        <span>
                          <strong>{traveler.full_name || traveler.username}</strong>
                          <small>@{traveler.username}</small>
                        </span>
                      </Link>
                      {Number.isFinite(traveler.mutual_count) && traveler.mutual_count > 0 && (
                        <span className="suggested-mutual-count">{traveler.mutual_count} mutual {traveler.mutual_count === 1 ? 'connection' : 'connections'}</span>
                      )}
                      <FollowButton
                        userId={traveler.id}
                        isMe={traveler.is_me}
                        initialIsFollowing={traveler.is_following}
                      />
                    </article>
                  );
                })}
              </div>
            )}
          </section>
        )}

        {/* Feed Posts */}
        {!loading && !error && items.length > 0 && (
          <div className="post-list">
            {items.map((post) => (
              <PostCard
                key={post.id}
                post={post}
                canDelete={Boolean(user && post.user && user.id === post.user.id)}
                onDelete={handleDelete}
              />
            ))}
          </div>
        )}

        {!loading && !error && moreError && (
          <div className="state-empty-subtle" role="alert">
            <p>{moreError}</p>
            <button type="button" className="btn-secondary-sm" onClick={loadMore} disabled={moreLoading}>Retry</button>
          </div>
        )}

        {!loading && !error && !moreError && items.length > 0 && items.length < total && (
          <div className="load-more-row">
            <button type="button" className="btn-secondary-sm" onClick={loadMore} disabled={moreLoading}>
              {moreLoading ? 'Loading…' : 'Load more stories'}
            </button>
          </div>
        )}
      </main>
    </div>
  );
}
