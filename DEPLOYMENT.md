# Deployment
Local Docker Compose requires POSTGRES_PASSWORD and JWT_SECRET in an ignored .env file. Generate random credentials and set CORS_ORIGINS to the actual frontend origin. Run docker compose up --build. Apply migrations through the backend container startup. The frontend uses VITE_API_URL (HTTPS in production).

A public deployment requires an always-on container service with WebSocket support, persistent PostgreSQL and an account for a static Vite frontend. Set backend environment variables on the hosting dashboard; set VITE_API_URL in Vercel and choose frontend as the root directory. Use a single backend process until distributed pub/sub and shared limiters have been tested. Configure Gemini or Groq with provider, model and key. Verify health, HTTPS/WSS, authentication, live updates, AI moderation and reconnect in an incognito browser.

Hosting account selection, uptime guarantees, cost, quota and public testing remain pending. Do not use a sleeping service for the final competition deployment.
