import React, { useState, useEffect, useCallback } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { getUser, getUserPosts, updateMe, getFollowers, getFollowing } from '../api/users';
import { uploadImage } from '../api/uploads';
import { deletePost } from '../api/posts';
import { formatError } from '../utils/formatError';
import Navbar from '../components/Navbar';
import PostCard from '../components/PostCard';
import Avatar from '../components/Avatar';
import FollowButton from '../components/FollowButton';

/**
 * ProfilePage - Traveler profile on Travel Sphere.
 * Shows stats, bio, destinations visited count, followers/following, and stories.
 */
export default function ProfilePage() {
  const { userId } = useParams();
  const { user: me } = useAuth();

  const [profile, setProfile] = useState(null);
  const [profileLoading, setProfileLoading] = useState(true);
  const [profileError, setProfileError] = useState('');

  const [followers, setFollowers] = useState([]);
  const [following, setFollowing] = useState([]);
  const [socialLoading, setSocialLoading] = useState(false);
  const [socialMoreLoading, setSocialMoreLoading] = useState(false);
  const [socialError, setSocialError] = useState('');
  const [socialMoreError, setSocialMoreError] = useState('');
  const [followersHasMore, setFollowersHasMore] = useState(false);
  const [followingHasMore, setFollowingHasMore] = useState(false);
  const [socialTab, setSocialTab] = useState(null); // 'followers' | 'following' | null

  const [posts, setPosts] = useState([]);
  const [postsLoading, setPostsLoading] = useState(true);
  const [postsError, setPostsError] = useState('');
  const [postsMoreLoading, setPostsMoreLoading] = useState(false);
  const [postsMoreError, setPostsMoreError] = useState('');
  const [postsTotal, setPostsTotal] = useState(0);

  // Edit profile state
  const [editing, setEditing] = useState(false);
  const [editForm, setEditForm] = useState({ full_name: '', bio: '', profile_picture_url: '' });
  const [editFile, setEditFile] = useState(null);
  const [editPreview, setEditPreview] = useState(null);
  const [editSaving, setEditSaving] = useState(false);
  const [editError, setEditError] = useState('');
  const [editSuccess, setEditSuccess] = useState('');

  const isOwnProfile = Boolean(me && parseInt(userId, 10) === me.id);

  useEffect(() => () => {
    if (editPreview?.startsWith('blob:')) URL.revokeObjectURL(editPreview);
  }, [editPreview]);

  const loadProfile = useCallback(async () => {
    setProfileLoading(true);
    setProfileError('');
    try {
      const res = await getUser(userId);
      setProfile(res.data);
      setEditForm({
        full_name: res.data.full_name || '',
        bio: res.data.bio || '',
        profile_picture_url: res.data.profile_picture_url || '',
      });
    } catch (err) {
      setProfileError(formatError(err, 'Traveler profile not found.'));
    } finally {
      setProfileLoading(false);
    }
  }, [userId]);

  const loadFollowers = useCallback(async () => {
    setSocialLoading(true);
    setSocialError('');
    try {
      const [followersRes, followingRes] = await Promise.all([
        getFollowers(userId, { skip: 0, limit: 100 }),
        getFollowing(userId, { skip: 0, limit: 100 }),
      ]);
      setFollowers(followersRes.data ?? []);
      setFollowing(followingRes.data ?? []);
      setFollowersHasMore((followersRes.data ?? []).length === 100);
      setFollowingHasMore((followingRes.data ?? []).length === 100);
    } catch (err) {
      setSocialError(formatError(err, 'Could not load this traveler’s connections.'));
    } finally {
      setSocialLoading(false);
    }
  }, [userId]);

  const loadPosts = useCallback(async () => {
    setPostsLoading(true);
    setPostsError('');
    setPostsMoreError('');
    setPosts([]);
    setPostsTotal(0);
    try {
      const res = await getUserPosts(userId, { skip: 0, limit: 20 });
      setPosts(res.data.items ?? []);
      setPostsTotal(res.data.total ?? 0);
    } catch (err) {
      setPostsError(formatError(err, 'Could not load this traveler’s stories.'));
    } finally {
      setPostsLoading(false);
    }
  }, [userId]);

  useEffect(() => {
    loadProfile();
    loadFollowers();
    loadPosts();
  }, [loadProfile, loadFollowers, loadPosts]);

  const handleProfileFollowChange = (nextFollowing) => {
    setProfile((current) => current ? {
      ...current,
      is_following: nextFollowing,
      followers_count: Math.max(0, (current.followers_count ?? 0) + (nextFollowing ? 1 : -1)),
    } : current);
  };

  const handleListFollowChange = (targetId, nextFollowing) => {
    const update = (list) => list.map((entry) => entry.id === targetId
      ? { ...entry, is_following: nextFollowing }
      : entry);
    setFollowers(update);
    setFollowing(update);
  };

  const loadMoreSocial = async () => {
    if (socialMoreLoading || !socialTab) return;
    const isFollowersTab = socialTab === 'followers';
    const current = isFollowersTab ? followers : following;
    const hasMore = isFollowersTab ? followersHasMore : followingHasMore;
    if (!hasMore) return;
    setSocialMoreLoading(true);
    setSocialMoreError('');
    try {
      const res = isFollowersTab
        ? await getFollowers(userId, { skip: current.length, limit: 100 })
        : await getFollowing(userId, { skip: current.length, limit: 100 });
      const nextItems = res.data ?? [];
      const mergeUnique = (list) => {
        const existingIds = new Set(list.map((entry) => entry.id));
        return [...list, ...nextItems.filter((entry) => !existingIds.has(entry.id))];
      };
      if (isFollowersTab) {
        setFollowers(mergeUnique);
        setFollowersHasMore(nextItems.length === 100);
      } else {
        setFollowing(mergeUnique);
        setFollowingHasMore(nextItems.length === 100);
      }
    } catch (err) {
      setSocialMoreError(formatError(err, 'Could not load more travelers.'));
    } finally {
      setSocialMoreLoading(false);
    }
  };

  const loadMorePosts = async () => {
    if (postsMoreLoading || posts.length >= postsTotal) return;
    setPostsMoreLoading(true);
    setPostsMoreError('');
    try {
      const res = await getUserPosts(userId, { skip: posts.length, limit: 20 });
      const nextItems = res.data.items ?? [];
      setPosts((current) => {
        const existingIds = new Set(current.map((post) => post.id));
        return [...current, ...nextItems.filter((post) => !existingIds.has(post.id))];
      });
      setPostsTotal(res.data.total ?? postsTotal);
    } catch (err) {
      setPostsMoreError(formatError(err, 'Could not load more stories.'));
    } finally {
      setPostsMoreLoading(false);
    }
  };

  const handleFileChange = (e) => {
    const file = e.target.files?.[0] || null;
    if (file) {
      const allowedTypes = ['image/jpeg', 'image/png', 'image/webp', 'image/gif'];
      if (!allowedTypes.includes(file.type) || file.size > 5 * 1024 * 1024) {
        setEditError(!allowedTypes.includes(file.type)
          ? 'Choose a JPEG, PNG, WebP, or GIF image.'
          : 'Images must be 5 MiB or smaller.');
        e.target.value = '';
        return;
      }
    }
    setEditError('');
    setEditFile(file);
    if (file) {
      setEditPreview(URL.createObjectURL(file));
    } else {
      setEditPreview(null);
    }
  };

  const handleRemovePhoto = () => {
    setEditFile(null);
    setEditPreview(null);
    setEditForm((current) => ({ ...current, profile_picture_url: '' }));
  };

  const handleCancelEdit = () => {
    setEditForm({
      full_name: profile.full_name || '',
      bio: profile.bio || '',
      profile_picture_url: profile.profile_picture_url || '',
    });
    setEditFile(null);
    setEditPreview(null);
    setEditing(false);
  };

  const handleEditSave = async (e) => {
    e.preventDefault();
    setEditSaving(true);
    setEditError('');
    setEditSuccess('');

    let pictureUrl = editForm.profile_picture_url;

    if (editFile) {
      try {
        const upRes = await uploadImage(editFile);
        pictureUrl = upRes.data.url;
      } catch (err) {
        setEditError(formatError(err, 'Failed to upload new profile photo.'));
        setEditSaving(false);
        return;
      }
    }

    try {
      // Preserves ability to clear full_name and bio with empty string
      const payload = {
        full_name: editForm.full_name,
        bio: editForm.bio,
      };
      if (pictureUrl) {
        payload.profile_picture_url = pictureUrl;
      } else if (profile.profile_picture_url) {
        payload.profile_picture_url = null;
      }

      await updateMe(payload);
      setEditSuccess('Profile updated successfully!');
      setEditing(false);
      setEditPreview(null);
      setEditFile(null);
      loadProfile();
    } catch (err) {
      setEditError(formatError(err, 'Failed to update profile.'));
    } finally {
      setEditSaving(false);
    }
  };

  const handleDeletePost = async (postId) => {
    try {
      await deletePost(postId);
      setPosts((prev) => prev.filter((p) => p.id !== postId));
      setPostsTotal((count) => Math.max(0, count - 1));
      setProfile((current) => current ? { ...current, post_count: Math.max(0, (current.post_count ?? 0) - 1) } : current);
    } catch (err) {
      alert(formatError(err, 'Failed to delete post.'));
    }
  };

  const userInitial = (profile?.full_name || profile?.username || '?')[0].toUpperCase();

  return (
    <div className="app-shell">
      <Navbar />

      <main className="page-container">
        {/* Loading */}
        {profileLoading && (
          <div className="skeleton-card">
            <div className="skeleton-header">
              <div className="skeleton-circle lg"></div>
              <div className="skeleton-lines">
                <div className="skeleton-line w-40"></div>
                <div className="skeleton-line w-20"></div>
                <div className="skeleton-line w-60"></div>
              </div>
            </div>
          </div>
        )}

        {/* Error */}
        {profileError && (
          <div className="state-card error-card">
            <h3>Profile not found</h3>
            <p>{profileError}</p>
            <button type="button" className="btn-secondary-sm" onClick={loadProfile}>Retry</button>
            <Link to="/explore" className="btn-secondary-sm">
              Discover Explorers
            </Link>
          </div>
        )}

        {/* Profile Content */}
        {profile && !profileLoading && (
          <>
            {/* Profile Header Card */}
            <section className="profile-hero-card">
              <div className="profile-hero-top">
                <div className="profile-avatar-wrapper">
                  <Avatar
                    src={profile.profile_picture_url}
                    alt={profile.username}
                    initials={userInitial}
                    imageClassName="profile-avatar-img"
                    fallbackClassName="profile-avatar-fallback"
                  />
                </div>

                <div className="profile-info-main">
                  <div className="profile-name-row">
                    <h1 className="profile-display-name">
                      {profile.full_name || profile.username}
                    </h1>
                    <span className="profile-handle-badge">@{profile.username}</span>
                  </div>

                  {profile.bio ? (
                    <p className="profile-bio-text">{profile.bio}</p>
                  ) : (
                    <p className="profile-bio-empty">No bio provided yet.</p>
                  )}

                  {/* Profile Action: Edit or Follow/Unfollow */}
                  <div className="profile-cta-row">
                    {isOwnProfile ? (
                      <button
                        className="btn-secondary-sm"
                        onClick={() => {
                          if (editing) handleCancelEdit();
                          else setEditing(true);
                          setEditError('');
                          setEditSuccess('');
                        }}
                      >
                        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                          <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path>
                          <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path>
                        </svg>
                        <span>{editing ? 'Cancel Editing' : 'Edit Profile'}</span>
                      </button>
                    ) : (
                      <FollowButton
                        userId={profile.id}
                        isMe={profile.is_me}
                        initialIsFollowing={profile.is_following}
                        onChange={handleProfileFollowChange}
                        followLabel="+ Follow"
                        followingLabel="Unfollow"
                      />
                    )}
                  </div>
                </div>
              </div>

              {/* Stats Bar */}
              <div className="profile-stats-grid">
                <div className="stat-box">
                  <span className="stat-number">{profile.post_count ?? 0}</span>
                  <span className="stat-label">Stories</span>
                </div>
                <div className="stat-box">
                  {/* CRITICAL: destinations_visited is an array; use .length */}
                  <span className="stat-number">{profile.destinations_visited?.length ?? 0}</span>
                  <span className="stat-label">Destinations</span>
                </div>
                <button
                  className={`stat-box stat-clickable ${socialTab === 'followers' ? 'active' : ''}`}
                  onClick={() => setSocialTab(socialTab === 'followers' ? null : 'followers')}
                  aria-pressed={socialTab === 'followers'}
                >
                  <span className="stat-number">{profile.followers_count ?? 0}</span>
                  <span className="stat-label">Followers</span>
                </button>
                <button
                  className={`stat-box stat-clickable ${socialTab === 'following' ? 'active' : ''}`}
                  onClick={() => setSocialTab(socialTab === 'following' ? null : 'following')}
                  aria-pressed={socialTab === 'following'}
                >
                  <span className="stat-number">{profile.following_count ?? 0}</span>
                  <span className="stat-label">Following</span>
                </button>
              </div>
              {profile.destinations_visited?.length > 0 && (
                <div className="profile-destinations-visited">
                  <span className="profile-destinations-label">TRAVELED TO</span>
                  <div className="profile-destinations-links">
                    {profile.destinations_visited.map((destination) => (
                      <Link key={destination.id} to={`/destination/${destination.id}`} className="destination-badge">
                        {destination.name}
                      </Link>
                    ))}
                  </div>
                </div>
              )}
            </section>

            {/* Edit Profile Drawer / Form */}
            {editing && (
              <div className="form-card edit-profile-card">
                <h3 className="section-title">Edit Explorer Profile</h3>
                {editError && <div className="auth-alert-error" role="alert">{editError}</div>}
                {editSuccess && <div className="state-success" role="status">{editSuccess}</div>}

                <form onSubmit={handleEditSave} noValidate>
                  <div className="form-group">
                    <label className="form-label" htmlFor="edit_fullname">
                      Full Name
                    </label>
                    <input
                      id="edit_fullname"
                      type="text"
                      className="form-input"
                      value={editForm.full_name}
                      onChange={(e) => setEditForm((p) => ({ ...p, full_name: e.target.value }))}
                      placeholder="Your full name"
                    />
                  </div>

                  <div className="form-group">
                    <label className="form-label" htmlFor="edit_bio">
                      Bio
                    </label>
                    <textarea
                      id="edit_bio"
                      className="form-textarea"
                      rows={3}
                      value={editForm.bio}
                      onChange={(e) => setEditForm((p) => ({ ...p, bio: e.target.value }))}
                      placeholder="Where are you traveling next? What kind of journeys inspire you?"
                    />
                  </div>

                  <div className="form-group">
                    <label className="form-label" htmlFor="edit_photo">
                      Update Profile Photo
                    </label>
                    <div className="edit-avatar-picker">
                      {(editPreview || editForm.profile_picture_url) && (
                        <Avatar
                          key={editPreview || editForm.profile_picture_url}
                          src={editPreview || editForm.profile_picture_url}
                          alt="Profile photo"
                          initials={userInitial}
                          imageClassName="edit-avatar-thumb"
                          fallbackClassName="edit-avatar-thumb edit-avatar-fallback"
                        />
                      )}
                      <input
                        id="edit_photo"
                        type="file"
                        accept="image/jpeg,image/png,image/webp,image/gif"
                        className="form-input"
                        onChange={handleFileChange}
                      />
                      {(editPreview || editForm.profile_picture_url) && (
                        <button type="button" className="btn-secondary-sm" onClick={handleRemovePhoto} disabled={editSaving}>
                          Remove photo
                        </button>
                      )}
                    </div>
                  </div>

                  <div className="form-actions-row">
                    <button type="submit" className="btn-primary-sm" disabled={editSaving}>
                      {editSaving ? 'Saving…' : 'Save Changes'}
                    </button>
                    <button
                      type="button"
                      className="btn-secondary-sm"
                      onClick={handleCancelEdit}
                      disabled={editSaving}
                    >
                      Cancel
                    </button>
                  </div>
                </form>
              </div>
            )}

            {/* Followers / Following List Overlay */}
            {socialTab && (
              <div className="social-panel-card">
                <div className="social-panel-header">
                  <h3 className="section-title">
                    {socialTab === 'followers' ? `Followers (${profile.followers_count ?? 0})` : `Following (${profile.following_count ?? 0})`}
                  </h3>
                  <button
                    className="btn-close-panel"
                    onClick={() => setSocialTab(null)}
                    aria-label="Close panel"
                  >
                    ✕
                  </button>
                </div>

                <div className="social-users-list">
                  {socialLoading && <p className="state-empty-subtle">Loading travelers…</p>}
                  {!socialLoading && socialError && (
                    <div className="state-empty-subtle" role="alert">
                      <p>{socialError}</p>
                      <button type="button" className="btn-secondary-sm" onClick={loadFollowers}>Retry</button>
                    </div>
                  )}
                  {!socialLoading && !socialError && (socialTab === 'followers' ? followers : following).map((u) => {
                    const initial = (u.full_name || u.username || '?')[0].toUpperCase();
                    return (
                      <div key={u.id} className="social-user-row">
                        <Link
                          to={`/profile/${u.id}`}
                          className="social-user-item"
                          onClick={() => setSocialTab(null)}
                        >
                          <div className="social-user-avatar">
                            <Avatar
                              src={u.profile_picture_url}
                              alt={u.username}
                              initials={initial}
                              imageClassName="social-user-avatar-img"
                            />
                          </div>
                          <div className="social-user-info">
                            <span className="social-user-name">{u.full_name || u.username}</span>
                            <span className="social-user-handle">@{u.username}</span>
                          </div>
                          <span className="social-user-arrow">→</span>
                        </Link>
                        <FollowButton
                          userId={u.id}
                          isMe={u.is_me}
                          initialIsFollowing={u.is_following}
                          onChange={(nextFollowing) => handleListFollowChange(u.id, nextFollowing)}
                          className="editorial-action-btn"
                          activeClassName="editorial-action-btn active"
                          followLabel="+ FOLLOW"
                          followingLabel="FOLLOWING"
                        />
                      </div>
                    );
                  })}

                  {!socialLoading && !socialError && (socialTab === 'followers' ? followers : following).length === 0 && (
                    <p className="state-empty-subtle">
                      No {socialTab === 'followers' ? 'followers' : 'following'} yet.
                    </p>
                  )}
                  {!socialLoading && !socialError && (socialTab === 'followers' ? followersHasMore : followingHasMore) && (
                    <button type="button" className="btn-secondary-sm" onClick={loadMoreSocial} disabled={socialMoreLoading}>
                      {socialMoreLoading ? 'Loading…' : 'Load more travelers'}
                    </button>
                  )}
                  {socialMoreError && <div className="state-empty-subtle" role="alert"><p>{socialMoreError}</p><button type="button" className="btn-secondary-sm" onClick={loadMoreSocial} disabled={socialMoreLoading}>Retry</button></div>}
                </div>
              </div>
            )}

            {/* User's Travel Stories */}
            <div className="profile-posts-header">
              <h2 className="section-title">
                {isOwnProfile ? 'My Travel Stories' : `Stories by ${profile.full_name || profile.username}`}
              </h2>
              <span className="badge-count">{postsTotal}</span>
            </div>

            {postsLoading && (
              <div className="skeleton-feed">
                <div className="skeleton-card">
                  <div className="skeleton-image"></div>
                  <div className="skeleton-body">
                    <div className="skeleton-line w-60"></div>
                  </div>
                </div>
              </div>
            )}

            {!postsLoading && posts.length === 0 && (
              !postsError &&
              <div className="state-card empty-card">
                <div className="state-icon">
                  <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                    <rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect>
                    <circle cx="8.5" cy="8.5" r="1.5"></circle>
                    <polyline points="21 15 16 10 5 21"></polyline>
                  </svg>
                </div>
                <h3>No stories shared yet</h3>
                <p>
                  {isOwnProfile
                    ? 'Start sharing your adventures and memories with fellow explorers.'
                    : `${profile.full_name || profile.username} has not posted any travel stories yet.`}
                </p>
                {isOwnProfile && (
                  <Link to="/create-post" className="btn-primary-sm">
                    + Share a Story
                  </Link>
                )}
              </div>
            )}

            {!postsLoading && postsError && (
              <div className="state-card error-card" role="alert">
                <p>{postsError}</p>
                <button type="button" className="btn-secondary-sm" onClick={loadPosts}>Retry</button>
              </div>
            )}

            {!postsLoading && posts.length > 0 && (
              <div className="post-list">
                {posts.map((post) => (
                  <PostCard
                    key={post.id}
                    post={post}
                    canDelete={isOwnProfile}
                    onDelete={handleDeletePost}
                  />
                ))}
              </div>
            )}

            {!postsLoading && posts.length > 0 && postsMoreError && (
              <div className="state-empty-subtle" role="alert">
                <p>{postsMoreError}</p>
                <button type="button" className="btn-secondary-sm" onClick={loadMorePosts} disabled={postsMoreLoading}>Retry</button>
              </div>
            )}

            {!postsLoading && !postsMoreError && posts.length < postsTotal && (
              <div className="load-more-row">
                <button type="button" className="btn-secondary-sm" onClick={loadMorePosts} disabled={postsMoreLoading}>
                  {postsMoreLoading ? 'Loading…' : 'Load more stories'}
                </button>
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}
