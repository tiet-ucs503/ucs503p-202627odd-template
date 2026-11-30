# Travel Sphere Frontend

Travel Sphere is a React application for discovering destinations, sharing travel stories, and connecting with other travelers. It includes a public intro canvas and editorial landing page, Explore, and authenticated feed and account features.

## Requirements

- Node.js with npm
- The Travel Sphere API for live data (the Vite development server proxies API and upload requests to `http://localhost:8000` by default)

## Run locally

```bash
npm install
npm run dev
```

Open `http://localhost:5173`. For a different API origin, set `VITE_API_BASE_URL` in a Vite environment file such as `.env.local`:

```env
VITE_API_BASE_URL=http://localhost:8000
```

Set this to the API **origin**, without `/api` and without a trailing slash. The API client appends `/api`; media URLs use the same origin. If unset, API calls use `/api` and media URLs fall back to `http://localhost:8000`.

## Build and preview

```bash
npm run build
npm run preview
```

The production bundle is written to `dist/`.

## Structure

- `src/api/` — endpoint functions and the shared Axios client
- `src/components/` — navigation, post interactions, reusable UI, and the intro experience
- `src/context/` — authentication and notification state
- `src/pages/` — route-level screens
- `src/utils/` — API error formatting, media URL resolution, and time formatting
- `src/App.jsx` — React Router routes and route-level providers
- `src/App.css` — shared editorial design system and page styles

## API conventions

Keep HTTP calls in `src/api/*.js` and use the shared `apiClient` from `src/api/client.js`; its request interceptor attaches the stored access token. Pages and components should call those API functions, present failures through `formatError`, and resolve backend image paths through `mediaUrl`. Paginated endpoints should keep the response shape defined by the backend: some return `{ items, total }`, while older list endpoints return arrays. Check the [Frontend API Guide](FRONTEND_API_GUIDE.md) for the endpoint contract and UI behavior notes.

## Production notes

- Set `VITE_API_BASE_URL` to the deployed API origin. It is used for API requests and backend image URLs.
- Configure the backend's `FRONTEND_ORIGIN` to include the deployed frontend origin so browser requests pass CORS checks.
- This app uses `BrowserRouter`. Configure the static host to rewrite unknown paths to `index.html` so routes such as `/explore`, `/feed`, and `/post/:postId` work on a direct visit or refresh. For example, use a Netlify `_redirects` rule or a Vercel rewrite to `/index.html`. No hosting provider is configured in this repository, so no host-specific rewrite file is included.
