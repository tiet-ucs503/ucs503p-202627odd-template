import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { savePost, unsavePost } from '../api/interactions';
import { useAuth } from '../context/AuthContext';
import { formatError } from '../utils/formatError';

export default function SaveButton({ postId, initialSaved = false, onChange }) {
  const { user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [saved, setSaved] = useState(Boolean(initialSaved));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    setSaved(Boolean(initialSaved));
    setError('');
  }, [postId, initialSaved]);

  const handleToggle = async () => {
    if (!user) {
      navigate('/login', { state: { from: `${location.pathname}${location.search}` } });
      return;
    }

    const previousSaved = saved;
    const nextSaved = !previousSaved;
    setSaved(nextSaved);
    setBusy(true);
    setError('');

    try {
      const response = nextSaved ? await savePost(postId) : await unsavePost(postId);
      const confirmedSaved = typeof response.data?.saved_by_me === 'boolean'
        ? response.data.saved_by_me
        : nextSaved;
      setSaved(confirmedSaved);
      onChange?.({ saved: confirmedSaved });
    } catch (err) {
      setSaved(previousSaved);
      setError(formatError(err, 'Could not update saved stories.'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="post-action-control">
      <button
        type="button"
        className={`post-action-btn${saved ? ' is-active' : ''}`}
        onClick={handleToggle}
        disabled={busy}
        aria-label={saved ? 'Remove from saved posts' : 'Save this post'}
        aria-pressed={saved}
        title={saved ? 'Remove from saved stories' : 'Save this story'}
      >
        <svg viewBox="0 0 24 24" aria-hidden="true" fill={saved ? 'currentColor' : 'none'}>
          <path d="M6 3.75A1.75 1.75 0 0 1 7.75 2h8.5A1.75 1.75 0 0 1 18 3.75V22l-6-3.75L6 22V3.75Z" />
        </svg>
        <span>{saved ? 'SAVED' : 'SAVE'}</span>
      </button>
      {error && <span className="post-action-error" role="alert">{error}</span>}
    </div>
  );
}
