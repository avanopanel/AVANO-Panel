# Frontend

React + TypeScript + Vite admin interface. The initial UI includes:
- Persian RTL administrator login using the FastAPI JWT endpoint.
- Session-scoped access token storage.
- Brand selector and role-aware navigation.
- API-backed views/forms for brands, administrators, nodes, inbounds, plans, clients, subscriptions, store products, store orders, and audit logs.
- Manual store order approval/payment confirmation/fulfillment actions.

## Local development

Run the backend first on `http://127.0.0.1:8000`, then:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` requests to the local backend. For another API host, set `VITE_API_BASE_URL` at build time.

For production, serve the built `dist` directory behind a TLS reverse proxy that routes `/api` to the FastAPI service. Set `AVANO_CORS_ORIGINS` to the exact frontend origin.

## Limitations

This is an initial administration interface, not a finished commercial dashboard. It does not yet include edit/delete workflows, advanced filtering, pagination, export, chart-based traffic analytics, or customer self-service. Store payment confirmation is a manual admin action and must only be used after external verification.
