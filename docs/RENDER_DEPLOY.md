# GitHub + Render deployment

The repository now includes `render.yaml` and a root Docker context for the backend.

1. Push this repository to GitHub.
2. In Render, create a new Blueprint and select the GitHub repository.
3. Keep the `ai-map-agent-api` service on the Free plan.
4. Fill the secret `sync: false` variables in the Render dashboard.
5. Set `CORS_ORIGINS` to the deployed web origin, for example `https://your-web-site.onrender.com`.
6. Deploy and check `https://your-api.onrender.com/health`.

Render assigns the service port through `PORT`. The Docker entrypoint listens on `0.0.0.0` and uses that value.

Free web services spin down after 15 minutes without inbound traffic and can take about a minute to wake up. Their local filesystem is ephemeral, so the default SQLite memory store is suitable for a demo only. Use Render Postgres and a database adapter before relying on long-term memory in production.

Official references

- [Render free instances](https://render.com/docs/free)
- [Render Docker services](https://render.com/docs/docker)
- [Render Blueprint YAML](https://render.com/docs/blueprint-spec)
