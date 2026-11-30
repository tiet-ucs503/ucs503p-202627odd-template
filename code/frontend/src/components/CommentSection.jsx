import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { createComment, deleteComment, getComments } from '../api/comments';
import { useAuth } from '../context/AuthContext';
import { formatError } from '../utils/formatError';
import Avatar from './Avatar';

const PAGE_SIZE = 20;
const relativeTime = new Intl.RelativeTimeFormat(undefined, { numeric: 'auto' });

function formatTimeAgo(value) {
  const timestamp = new Date(value).getTime();
  if (!Number.isFinite(timestamp)) return '';
  const seconds = Math.round((timestamp - Date.now()) / 1000);
  const steps = [
    ['year', 60 * 60 * 24 * 365],
    ['month', 60 * 60 * 24 * 30],
    ['week', 60 * 60 * 24 * 7],
    ['day', 60 * 60 * 24],
    ['hour', 60 * 60],
    ['minute', 60],
  ];
  for (const [unit, size] of steps) {
    if (Math.abs(seconds) >= size) return relativeTime.format(Math.round(seconds / size), unit);
  }
  return relativeTime.format(seconds, 'second');
}

export default function CommentSection({ postId, post, onCountChange, onPostNotFound }) {
  const { user } = useAuth();
  const location = useLocation();
  const [comments, setComments] = useState([]);
  const [total, setTotal] = useState(0);
  const [serverLoadedCount, setServerLoadedCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [moreLoading, setMoreLoading] = useState(false);
  const [error, setError] = useState('');
  const [moreError, setMoreError] = useState('');
  const [content, setContent] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState('');
  const [deletingId, setDeletingId] = useState(null);
  const [actionError, setActionError] = useState('');
  const loadedServerIds = useRef(new Set());
  const localCommentIds = useRef(new Set());
  const onPostNotFoundRef = useRef(onPostNotFound);

  useEffect(() => {
    onPostNotFoundRef.current = onPostNotFound;
  }, [onPostNotFound]);

  const handlePostNotFound = useCallback(() => onPostNotFoundRef.current?.(), []);

  const loadComments = useCallback(async () => {
    setLoading(true);
    setError('');
    setComments([]);
    setTotal(0);
    setServerLoadedCount(0);
    loadedServerIds.current = new Set();
    localCommentIds.current = new Set();
    try {
      const response = await getComments(postId, { skip: 0, limit: PAGE_SIZE });
      const page = response.data.items ?? [];
      setComments(page);
      setTotal(response.data.total ?? 0);
      setServerLoadedCount(page.length);
      loadedServerIds.current = new Set(page.map((comment) => comment.id));
    } catch (err) {
      if (err?.response?.status === 404) handlePostNotFound();
      else setError(formatError(err, 'Could not load comments.'));
    } finally {
      setLoading(false);
    }
  }, [postId, handlePostNotFound]);

  useEffect(() => {
    loadComments();
  }, [loadComments]);

  const loadMore = async () => {
    if (moreLoading || serverLoadedCount >= total) return;
    setMoreLoading(true);
    setMoreError('');
    try {
      const response = await getComments(postId, { skip: serverLoadedCount, limit: PAGE_SIZE });
      const page = response.data.items ?? [];
      const localIds = localCommentIds.current;
      setComments((current) => {
        const nextUnique = page.filter((comment) => !current.some((item) => item.id === comment.id));
        const localComments = current.filter((comment) => localIds.has(comment.id));
        const loadedComments = current.filter((comment) => !localIds.has(comment.id));
        return [...loadedComments, ...nextUnique, ...localComments];
      });
      page.forEach((comment) => loadedServerIds.current.add(comment.id));
      setServerLoadedCount((count) => count + page.length);
      setTotal(response.data.total ?? total);
    } catch (err) {
      if (err?.response?.status === 404) handlePostNotFound();
      else setMoreError(formatError(err, 'Could not load older comments.'));
    } finally {
      setMoreLoading(false);
    }
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    const trimmed = content.trim();
    if (!trimmed) {
      setFormError('Write a comment before posting.');
      return;
    }
    if (trimmed.length > 500) {
      setFormError('Comments must be 500 characters or fewer.');
      return;
    }

    setSubmitting(true);
    setFormError('');
    try {
      const response = await createComment(postId, trimmed);
      const comment = response.data;
      localCommentIds.current.add(comment.id);
      setComments((current) => [...current, comment]);
      setTotal((count) => count + 1);
      onCountChange?.(1);
      setContent('');
    } catch (err) {
      if (err?.response?.status === 404) handlePostNotFound();
      else setFormError(formatError(err, 'Could not post your comment.'));
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (comment) => {
    if (!window.confirm('Delete this comment?')) return;
    setDeletingId(comment.id);
    setActionError('');
    try {
      await deleteComment(comment.id);
      setComments((current) => current.filter((item) => item.id !== comment.id));
      setTotal((count) => Math.max(0, count - 1));
      if (loadedServerIds.current.has(comment.id)) {
        loadedServerIds.current.delete(comment.id);
        setServerLoadedCount((count) => Math.max(0, count - 1));
      }
      localCommentIds.current.delete(comment.id);
      onCountChange?.(-1);
    } catch (err) {
      setActionError(formatError(err, 'Could not delete this comment.'));
    } finally {
      setDeletingId(null);
    }
  };

  const trimmedLength = content.trim().length;
  const postOwnerId = post?.user?.id;

  return (
    <section className="comment-section" aria-labelledby="comments-heading">
      <div className="comment-section-heading">
        <div>
          <span className="comment-section-kicker">THE CONVERSATION</span>
          <h2 id="comments-heading">Comments <span>{total}</span></h2>
        </div>
      </div>

      {loading && (
        <div className="comment-loading" aria-label="Loading comments">
          <div className="skeleton-line w-40" />
          <div className="skeleton-line w-80" />
        </div>
      )}

      {!loading && error && (
        <div className="comment-state-error" role="alert">
          <p>{error}</p>
          <button type="button" className="btn-secondary-sm" onClick={loadComments}>Retry</button>
        </div>
      )}

      {!loading && !error && comments.length === 0 && (
        <p className="comment-empty-state">No comments yet. Be the first to share a thought.</p>
      )}

      {!loading && !error && comments.length > 0 && (
        <div className="comment-list">
          {comments.map((comment) => {
            const initial = (comment.user?.full_name || comment.user?.username || '?')[0].toUpperCase();
            const canDelete = Boolean(user && (user.id === comment.user?.id || user.id === postOwnerId));
            const timeLabel = formatTimeAgo(comment.created_at);
            return (
              <article key={comment.id} className="comment-item">
                <Link to={`/profile/${comment.user?.id}`} className="comment-avatar-link" aria-label={`View ${comment.user?.full_name || comment.user?.username || 'traveler'} profile`}>
                  <Avatar
                    src={comment.user?.profile_picture_url}
                    alt={comment.user?.username || 'Traveler'}
                    initials={initial}
                    imageClassName="comment-avatar-image"
                  />
                </Link>
                <div className="comment-main">
                  <div className="comment-meta">
                    <Link to={`/profile/${comment.user?.id}`} className="comment-author">
                      {comment.user?.full_name || comment.user?.username || 'Traveler'}
                    </Link>
                    <span className="comment-handle">@{comment.user?.username}</span>
                    {timeLabel && <time dateTime={comment.created_at} className="comment-time">{timeLabel}</time>}
                  </div>
                  <p className="comment-content">{comment.content}</p>
                </div>
                {canDelete && (
                  <button
                    type="button"
                    className="comment-delete-button"
                    onClick={() => handleDelete(comment)}
                    disabled={deletingId === comment.id}
                    aria-label={`Delete comment by ${comment.user?.full_name || comment.user?.username || 'traveler'}`}
                  >
                    {deletingId === comment.id ? '…' : 'DELETE'}
                  </button>
                )}
              </article>
            );
          })}
        </div>
      )}

      {moreError && (
        <div className="comment-state-error" role="alert">
          <p>{moreError}</p>
          <button type="button" className="btn-secondary-sm" onClick={loadMore} disabled={moreLoading}>Retry</button>
        </div>
      )}

      {!loading && !error && serverLoadedCount < total && (
        <div className="comment-load-more-row">
          <button type="button" className="btn-secondary-sm" onClick={loadMore} disabled={moreLoading}>
            {moreLoading ? 'Loading…' : 'Load older comments'}
          </button>
        </div>
      )}

      {actionError && <p className="comment-form-error" role="alert">{actionError}</p>}

      {user ? (
        <form className="comment-form" onSubmit={handleSubmit} noValidate>
          <label htmlFor="post-comment-input" className="comment-form-label">ADD YOUR THOUGHT</label>
          <textarea
            id="post-comment-input"
            className="form-textarea comment-textarea"
            value={content}
            onChange={(event) => {
              setContent(event.target.value);
              setFormError('');
            }}
            maxLength={500}
            rows={3}
            placeholder="Share a thoughtful note about this journey…"
            aria-invalid={Boolean(formError)}
            aria-describedby={formError ? 'post-comment-error post-comment-count' : 'post-comment-count'}
          />
          <div className="comment-form-footer">
            <span id="post-comment-count" className="comment-character-count">{trimmedLength} / 500</span>
            <button type="submit" className="btn-primary-sm" disabled={submitting || !content.trim()}>
              {submitting ? 'Posting…' : 'Post comment'}
            </button>
          </div>
          {formError && <p id="post-comment-error" className="comment-form-error" role="alert">{formError}</p>}
        </form>
      ) : (
        <p className="comment-login-prompt">
          <Link to="/login" state={{ from: `${location.pathname}${location.search}` }}>Log in to comment</Link>
        </p>
      )}
    </section>
  );
}
