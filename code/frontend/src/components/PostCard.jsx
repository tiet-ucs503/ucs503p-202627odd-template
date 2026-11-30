import React from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { mediaUrl } from '../utils/mediaUrl';
import Avatar from './Avatar';
import LikeButton from './LikeButton';
import SaveButton from './SaveButton';

/**
 * PostCard - Image-first, editorial travel story card.
 * Minimalist, typography-driven, and cinematic micro-interactions.
 */
export default function PostCard({ post, canDelete, onDelete, onSaveChange }) {
  const handleDelete = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (window.confirm('Are you sure you want to delete this travel story?')) {
      onDelete(post.id);
    }
  };

  const userInitial = (post.user?.full_name || post.user?.username || '?')[0].toUpperCase();
  const destination = post.destination;
  const destinationName = destination?.name;
  const destinationLabel = [destinationName, destination?.country].filter(Boolean).join(', ');

  return (
    <motion.article
      className="editorial-card"
      initial={{ opacity: 0, y: 20 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: '-30px' }}
      transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
    >
      {/* Visual / Media Anchor */}
      {post.image_url ? (
        <div className="card-media-frame">
          <Link to={`/post/${post.id}`} className="card-media-link" tabIndex={-1}>
            <img
              src={mediaUrl(post.image_url)}
              alt={destinationName ? `Journey through ${destinationName}` : 'Travel story'}
              className="card-media-img"
              loading="lazy"
              onError={(e) => { e.currentTarget.style.display = 'none'; }}
            />
            <div className="card-media-vignette" />
          </Link>

          {destinationName && (
            destination?.id ? (
              <Link to={`/destination/${destination.id}`} className="card-media-tag">
                {destinationLabel.toUpperCase()}
              </Link>
            ) : (
              <span className="card-media-tag">{destinationLabel.toUpperCase()}</span>
            )
          )}
        </div>
      ) : (
        destinationName && (
          <div className="card-text-location">
            <span className="location-pip" />
            {destination?.id ? (
              <Link to={`/destination/${destination.id}`} className="location-name">
                {destinationLabel.toUpperCase()}
              </Link>
            ) : (
              <span className="location-name">{destinationLabel.toUpperCase()}</span>
            )}
          </div>
        )
      )}

      {/* Editorial Content */}
      <div className="card-body">
        <Link to={`/post/${post.id}`} className="card-title-link">
          <p className="card-narrative">{post.content}</p>
        </Link>

        {/* Story Metadata & Author */}
        <div className="card-meta-bar">
          {post.user ? (
            <Link to={`/profile/${post.user.id}`} className="card-author">
              <div className="author-glyph">
                <Avatar
                  src={post.user.profile_picture_url}
                  alt={post.user.username}
                  initials={userInitial}
                  imageClassName="author-avatar-image"
                  fallbackClassName="avatar-fallback"
                />
              </div>
              <div className="author-names">
                <span className="author-display">{post.user.full_name || post.user.username}</span>
                <span className="author-handle">@{post.user.username}</span>
              </div>
            </Link>
          ) : (
            <span className="author-unknown">Explorer</span>
          )}

          <div className="card-actions">
            <Link to={`/post/${post.id}`} className="card-read-link">
              <span>EXPLORE</span>
              <span className="arrow-glyph">→</span>
            </Link>

            {canDelete && (
              <button
                onClick={handleDelete}
                className="card-delete-btn"
                title="Delete this story"
                aria-label="Delete post"
              >
                DELETE
              </button>
            )}
          </div>
        </div>

        <div className="post-engagement-row">
          <LikeButton
            postId={post.id}
            initialLiked={post.liked_by_me}
            initialLikeCount={post.like_count}
          />
          <SaveButton
            postId={post.id}
            initialSaved={post.saved_by_me}
            onChange={({ saved }) => onSaveChange?.(post.id, saved)}
          />
          <Link to={`/post/${post.id}`} className="post-comment-count" aria-label={`${post.comment_count ?? 0} comments`}>
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M20 11.5a7.5 7.5 0 0 1-7.5 7.5H6l-3 2v-9.5A7.5 7.5 0 0 1 10.5 4H12A8 8 0 0 1 20 11.5Z" />
            </svg>
            <span>{post.comment_count ?? 0} COMMENTS</span>
          </Link>
        </div>
      </div>
    </motion.article>
  );
}
