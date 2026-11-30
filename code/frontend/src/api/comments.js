import apiClient from './client';

/** GET /posts/{post_id}/comments?skip=0&limit=20 (paginated, oldest first) */
export const getComments = (postId, { skip = 0, limit = 20 } = {}) =>
  apiClient.get(`/posts/${postId}/comments`, { params: { skip, limit } });

/** POST /posts/{post_id}/comments */
export const createComment = (postId, content) =>
  apiClient.post(`/posts/${postId}/comments`, { content });

/** DELETE /comments/{comment_id} */
export const deleteComment = (commentId) =>
  apiClient.delete(`/comments/${commentId}`);
