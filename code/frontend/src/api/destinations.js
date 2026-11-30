import apiClient from './client';

/** GET /destinations?search={query} */
export const searchDestinations = (query) =>
  apiClient.get('/destinations', { params: { search: query } });

/** GET /destinations/popular?limit={limit} */
export const getPopularDestinations = (limit = 10) =>
  apiClient.get('/destinations/popular', { params: { limit } });

/** GET /destinations/{destination_id} */
export const getDestination = (destinationId) =>
  apiClient.get(`/destinations/${destinationId}`);

/** GET /destinations/{destination_id}/posts */
export const getDestinationPosts = (destinationId, { skip = 0, limit = 100 } = {}) =>
  apiClient.get(`/destinations/${destinationId}/posts`, { params: { skip, limit } });

/** GET /destinations/{destination_id}/travelers */
export const getDestinationTravelers = (destinationId) =>
  apiClient.get(`/destinations/${destinationId}/travelers`);
