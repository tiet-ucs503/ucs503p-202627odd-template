import apiClient from './client';

/** GET /notifications?skip=0&limit=20&unread_only=false */
export const getNotifications = ({ skip = 0, limit = 20, unreadOnly = false } = {}) =>
  apiClient.get('/notifications', { params: { skip, limit, unread_only: unreadOnly } });

/** GET /notifications/unread-count */
export const getUnreadCount = () => apiClient.get('/notifications/unread-count');

/** POST /notifications/{notification_id}/read */
export const markRead = (notificationId) =>
  apiClient.post(`/notifications/${notificationId}/read`);

/** POST /notifications/read-all */
export const markAllRead = () => apiClient.post('/notifications/read-all');
