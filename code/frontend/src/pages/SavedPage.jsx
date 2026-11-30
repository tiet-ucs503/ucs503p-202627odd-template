import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { getSavedPosts } from '../api/users';
import { formatError } from '../utils/formatError';
import Navbar from '../components/Navbar';
import PostCard from '../components/PostCard';

const PAGE_SIZE = 20;

export default function SavedPage() {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [moreLoading, setMoreLoading] = useState(false);
  const [error, setError] = useState('');
  const [moreError, setMoreError] = useState('');

  const loadSaved = useCallback(async () => {
    setLoading(true);
    setError('');
    setMoreError('');
    try {
      const response = await getSavedPosts({ skip: 0, limit: PAGE_SIZE });
      setItems(response.data.items ?? []);
      setTotal(response.data.total ?? 0);
    } catch (err) {
      setError(formatError(err, 'Could not load your saved stories.'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSaved();
  }, [loadSaved]);

  const loadMore = async () => {
    if (moreLoading || items.length >= total) return;
    setMoreLoading(true);
    setMoreError('');
    try {
      const response = await getSavedPosts({ skip: items.length, limit: PAGE_SIZE });
      const nextItems = response.data.items ?? [];
      setItems((current) => {
        const existingIds = new Set(current.map((post) => post.id));
        return [...current, ...nextItems.filter((post) => !existingIds.has(post.id))];
      });
      setTotal(response.data.total ?? total);
    } catch (err) {
      setMoreError(formatError(err, 'Could not load more saved stories.'));
    } finally {
      setMoreLoading(false);
    }
  };

  const handleSaveChange = (postId, saved) => {
    if (saved) return;
    setItems((current) => current.filter((post) => post.id !== postId));
    setTotal((current) => Math.max(0, current - 1));
  };

  return (
    <div className="app-shell">
      <Navbar />
      <main className="page-container saved-page">
        <header className="page-header">
          <div>
            <span className="saved-page-kicker">YOUR COLLECTION</span>
            <h1 className="section-title">Saved Stories</h1>
            <p className="page-subtitle">Journeys you have kept close for later.</p>
          </div>
          <Link to="/explore" className="btn-secondary-sm">Explore stories</Link>
        </header>

        {loading && (
          <div className="skeleton-feed">
            {[1, 2].map((item) => (
              <div key={item} className="skeleton-card">
                <div className="skeleton-image" />
                <div className="skeleton-body"><div className="skeleton-line w-60" /></div>
              </div>
            ))}
          </div>
        )}

        {!loading && error && (
          <div className="state-card error-card" role="alert">
            <h2>Could not load saved stories</h2>
            <p>{error}</p>
            <button type="button" className="btn-secondary-sm" onClick={loadSaved}>Retry</button>
          </div>
        )}

        {!loading && !error && items.length === 0 && (
          <div className="state-card empty-card">
            <div className="state-icon" aria-hidden="true">☆</div>
            <h2>Nothing saved yet</h2>
            <p>Save posts to find them later.</p>
            <Link to="/explore" className="btn-primary-sm">Explore stories</Link>
          </div>
        )}

        {!loading && !error && items.length > 0 && (
          <div className="post-list">
            {items.map((post) => (
              <PostCard
                key={post.id}
                post={post}
                canDelete={false}
                onSaveChange={handleSaveChange}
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

        {!loading && !error && !moreError && items.length < total && (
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
