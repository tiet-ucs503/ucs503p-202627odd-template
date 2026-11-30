import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { followUser, unfollowUser } from '../api/follows';
import { useAuth } from '../context/AuthContext';
import { formatError } from '../utils/formatError';

export default function FollowButton({
  userId,
  initialIsFollowing = false,
  isMe = false,
  onChange,
  className = 'btn-primary-sm',
  activeClassName = 'btn-secondary-sm',
  followLabel = '+ Follow',
  followingLabel = 'Following',
}) {
  const { user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [following, setFollowing] = useState(Boolean(initialIsFollowing));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    setFollowing(Boolean(initialIsFollowing));
    setError('');
  }, [userId, initialIsFollowing]);

  if (isMe) return null;

  const handleToggle = async () => {
    if (!user) {
      navigate('/login', { state: { from: `${location.pathname}${location.search}` } });
      return;
    }

    const nextFollowing = !following;
    setFollowing(nextFollowing);
    setBusy(true);
    setError('');
    onChange?.(nextFollowing);
    try {
      if (nextFollowing) await followUser(userId);
      else await unfollowUser(userId);
    } catch (err) {
      setFollowing(!nextFollowing);
      onChange?.(!nextFollowing);
      setError(formatError(err, 'Could not update follow status.'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="follow-button-wrap">
      <button
        type="button"
        onClick={handleToggle}
        disabled={busy}
        aria-pressed={following}
        className={`${following ? activeClassName : className}${busy ? ' is-busy' : ''}`}
      >
        {busy ? 'Updating…' : following ? followingLabel : followLabel}
      </button>
      {error && <span className="follow-button-error" role="alert">{error}</span>}
    </div>
  );
}
