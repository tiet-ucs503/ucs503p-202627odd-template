import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { likePost, unlikePost } from '../api/interactions';
import { useAuth } from '../context/AuthContext';
import { formatError } from '../utils/formatError';

export default function LikeButton({ postId, initialLiked = false, initialLikeCount = 0, onChange }) {
  const { user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [liked, setLiked] = useState(Boolean(initialLiked));
  const [likeCount, setLikeCount] = useState(initialLikeCount ?? 0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    setLiked(Boolean(initialLiked));
    setLikeCount(initialLikeCount ?? 0);
    setError('');
  }, [postId, initialLiked, initialLikeCount]);

  const handleToggle = async () => {
    if (!user) {
      navigate('/login', { state: { from: `${location.pathname}${location.search}` } });
      return;
    }

    const previousLiked = liked;
    const previousCount = likeCount;
    const nextLiked = !previousLiked;
    setLiked(nextLiked);
    setLikeCount(Math.max(0, previousCount + (nextLiked ? 1 : -1)));
    setBusy(true);
    setError('');

    try {
      const response = nextLiked ? await likePost(postId) : await unlikePost(postId);
      const confirmedLiked = typeof response.data?.liked_by_me === 'boolean'
        ? response.data.liked_by_me
        : nextLiked;
      const countChange = confirmedLiked === previousLiked ? 0 : confirmedLiked ? 1 : -1;
      const confirmedCount = response.data?.like_count ?? previousCount + countChange;
      setLiked(confirmedLiked);
      setLikeCount(confirmedCount);
      onChange?.({ liked: confirmedLiked, likeCount: confirmedCount });
    } catch (err) {
      setLiked(previousLiked);
      setLikeCount(previousCount);
      setError(formatError(err, 'Could not update this like.'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="post-action-control">
      <button
        type="button"
        className={`post-action-btn${liked ? ' is-active' : ''}`}
        onClick={handleToggle}
        disabled={busy}
        aria-label={`${liked ? 'Unlike' : 'Like'} this post`}
        aria-pressed={liked}
        title={liked ? 'Unlike this story' : 'Like this story'}
      >
        <svg viewBox="0 0 24 24" aria-hidden="true" fill={liked ? 'currentColor' : 'none'}>
          <path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1.1-1.1a5.5 5.5 0 0 0-7.8 7.8l1.1 1.1L12 21l7.8-7.5 1.1-1.1a5.5 5.5 0 0 0-.1-7.8Z" />
        </svg>
        <span>{likeCount}</span>
      </button>
      {error && <span className="post-action-error" role="alert">{error}</span>}
    </div>
  );
}
