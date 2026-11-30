import apiClient from './client';

/** POST /posts/{post_id}/like */
export const likePost = (postId) => apiClient.post(`/posts/${postId}/like`);

/** DELETE /posts/{post_id}/like */
export const unlikePost = (postId) => apiClient.delete(`/posts/${postId}/like`);

/** POST /posts/{post_id}/save */
export const savePost = (postId) => apiClient.post(`/posts/${postId}/save`);

/** DELETE /posts/{post_id}/save */
export const unsavePost = (postId) => apiClient.delete(`/posts/${postId}/save`);
