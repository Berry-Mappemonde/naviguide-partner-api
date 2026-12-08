# Deployment

Deployed on 6 December 2026 as the Render Starter web service `naviguide-partner-api`
(`srv-dcar5dlg1s2s73c476ig`, Frankfurt), auto-deploying `main`:
https://naviguide-partner-api.onrender.com. The custom domain and its DNS record (Option A,
steps 2 and 3) are still to do in the Render dashboard and in the OVH zone of naviguide.fr.
The data is a frozen GET-only snapshot of NAVIGUIDE (`scripts/build_snapshot.py`): legs are
rebuilt from official marks (Halifax/Saint-Pierre, sea-day fixes, closed loop), then NAVIGUIDE
itself is never modified.

The target host is `api.naviguide.fr`. The service is one process, `uvicorn server.app:app`, that serves
the API under `/api/` and the agentic website (the `site/` folder) at `/`. Agent sites must
reach both on the same origin over HTTPS.

## Option A: Render web service

1. Create a Render web service from this repository (Python runtime). `render.yaml` holds the
   settings: build `pip install -r requirements.txt`, start
   `uvicorn server.app:app --host 0.0.0.0 --port $PORT`, health check `/api/health`.
2. In the service's Settings, add the custom domain `api.naviguide.fr`.
3. DNS, at the zone's registrar:

   | Name | Type | Value | TTL |
   |---|---|---|---|
   | `api.naviguide.fr` | CNAME | `naviguide-partner-api.onrender.com` (the exact name Render shows for the service) | 3600 |

4. Wait for Render to issue the TLS certificate, then check:
   `curl -sI -H "Origin: https://example.org" https://api.naviguide.fr/api/health`
   must show `access-control-allow-origin: *`.

## Option B: Contabo VPS (Docker or systemd behind Caddy)

1. On the VPS: `git clone`, `python3 -m venv .venv`, `.venv/bin/pip install -r requirements.txt`,
   then run `uvicorn server.app:app --host 127.0.0.1 --port 8811` as a systemd service.
2. Reverse proxy with automatic TLS (Caddy):

   ```
   api.naviguide.fr {
       reverse_proxy 127.0.0.1:8811
   }
   ```

3. DNS:

   | Name | Type | Value | TTL |
   |---|---|---|---|
   | `api.naviguide.fr` | A | the VPS's public IPv4 address | 3600 |
   | `api.naviguide.fr` | AAAA | the VPS's public IPv6 address, if it has one | 3600 |

   Check that no other record (CNAME, old A) already exists for this name before adding it.

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `PARTNER_ALLOWED_ORIGINS` | `*` | Comma-separated CORS origins. The data is public, so `*` is the intended value. |

## Check from an agent site

```
node agentify-website/scripts/check_partner.mjs https://api.naviguide.fr/naviguide_partner --origin https://<calling site>
```
