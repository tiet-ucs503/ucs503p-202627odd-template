import apiClient from './client';

/** GET /users/{user_id} */
export const getUser = (userId) => apiClient.get(`/users/${userId}`);

/** GET /users/{user_id}/posts?skip=0&limit=20 (paginated) */
export const getUserPosts = (userId, { skip = 0, limit = 20 } = {}) =>
  apiClient.get(`/users/${userId}/posts`, { params: { skip, limit } });

/** GET /users/suggestions?limit=6 */
export const getSuggestedUsers = (limit = 6) =>
  apiClient.get('/users/suggestions', { params: { limit } });

/** GET /users/me/saved?skip=0&limit=20 (paginated) */
export const getSavedPosts = ({ skip = 0, limit = 20 } = {}) =>
  apiClient.get('/users/me/saved', { params: { skip, limit } });

/** PATCH /users/me */
export const updateMe = (data) => apiClient.patch('/users/me', data);

/** GET /users?search={query} */
export const searchUsers = (query) =>
  apiClient.get('/users', { params: { search: query } });

/** GET /users/{user_id}/followers */
export const getFollowers = (userId, { skip = 0, limit = 100 } = {}) =>
  apiClient.get(`/users/${userId}/followers`, { params: { skip, limit } });

/** GET /users/{user_id}/following */
export const getFollowing = (userId, { skip = 0, limit = 100 } = {}) =>
  apiClient.get(`/users/${userId}/following`, { params: { skip, limit } });
