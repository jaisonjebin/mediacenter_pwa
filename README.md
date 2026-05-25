# Media Center PWA — Setup Guide

Self-hosted dashboard for your homelab services (Radarr, Sonarr, qBittorrent, Portainer, custom apps, etc.). Install as a PWA on phone, tablet, or desktop; all devices share the same configuration when deployed with Docker + SQLite.

## Features

- **PIN lock** — 4-digit PIN stored locally per device (not on the server)
- **Service dashboard** — Cards with name, description, logo, port, and custom colors
- **Full service CRUD** — Add, edit, delete services from **Manage Services** or the **+** button on the home screen
- **Shared SQLite database** — Server IP, service list, and order sync across every client (Docker deploy)
- **In-app webview** — Apps that allow embedding (Radarr, Sonarr, etc.) open inside the PWA
- **New tab mode** — qBittorrent, Portainer, Navidrome, and similar apps that block iframes open in the browser
- **Login screen** — Angled poster mosaic background with transparent PIN overlay

---

## Folder structure on your server

Copy everything so it looks like this:

```
/opt/mediacenter-pwa/                    # or your git clone path
├── index.html                           # PWA shell + UI
├── manifest.json
├── sw.js
├── install.sh                           # nginx-only install (no API/DB)
├── Dockerfile
├── docker-compose.yml                   # compose from project root (optional)
├── nginx.conf
├── start.sh                             # nginx + gunicorn inside container
├── server/
│   ├── app.py                           # Flask REST API
│   ├── db.py                            # SQLite schema + defaults
│   └── requirements.txt
├── deploy/
│   └── mediacenter-pwa/
│       ├── docker-compose.yml           # template
│       ├── setup.sh                     # install compose to ~/docker/compose/...
│       └── README.md
├── icon-192.png          ← copy from Flutter: assets/icon/app_icon.png (resize to 192x192)
├── icon-512.png          ← copy from Flutter: assets/icon/app_icon.png (resize to 512x512)
├── logos/
│   ├── radarr.png
│   ├── sonarr.png
│   ├── bazarr.png
│   ├── prowlarr.png
│   ├── qbittorrent.png
│   ├── jellyseerr.png
│   └── homepage.png
└── posters/
    ├── dark_knight.jpg
    ├── got.jpg
    ├── dark.jpg
    ├── true_detective.jpg
    ├── breaking_bad.jpg
    ├── pluribus.jpg
    ├── better_call_saul.jpg
    ├── angry_men.jpg
    ├── inception.jpg
    ├── godfather.jpg
    ├── silence_lambs.jpg
    ├── fight_club.jpg
    ├── 2001_space_odyssey.jpg
    ├── lost.jpg
    ├── chernobyl.jpg
    ├── memento.jpg
    ├── loki.jpg
    ├── the_pitt.jpg
    ├── man_from_earth.jpg
    ├── spiderverse.jpg
    ├── mad_max.jpg
    ├── mindhunter.jpg
    ├── spartacus.jpg
    ├── logan.jpg
    └── good_bad_ugly.jpg
```

---

## Icons — resize app_icon.png

On your Mac, run this in Terminal to create the two icon sizes:

```bash
sips -z 192 192 assets/icon/app_icon.png --out icon-192.png
sips -z 512 512 assets/icon/app_icon.png --out icon-512.png
```

Then copy both icon files to your server.

---

## Docker deploy (recommended — shared SQLite database)

All devices (desktop, phone, tablet) share the same **services** and **server IP** via SQLite on the host. The stack runs **nginx** (static PWA) + **Flask/gunicorn** (API) in one container.

### Option A — Compose in `~/docker/compose/mediacenter-pwa` (recommended)

Keeps data and compose files separate from the source repo.

**One-time setup:**

```bash
chmod +x /mnt/storage/workspace/mediacenter_pwa/deploy/mediacenter-pwa/setup.sh
/mnt/storage/workspace/mediacenter_pwa/deploy/mediacenter-pwa/setup.sh /home/jebin/docker/compose/mediacenter-pwa
```

**Start / rebuild after code changes:**

```bash
cd /home/jebin/docker/compose/mediacenter-pwa
docker compose down          # stop old stack if needed
docker compose up -d --build
```

- **URL:** `http://YOUR_SERVER_IP:8888`
- **Database file:** `./data/mediacenter.db` (in the compose directory)
- **Build context:** points at your project repo (set by `setup.sh`)

If logos/posters exist in the project, `setup.sh` adds volume mounts automatically.

### Option B — Compose from project root

```bash
cd /opt/mediacenter-pwa
docker compose up -d --build
```

- **URL:** `http://YOUR_SERVER_IP:8888`
- **Database:** Docker volume `mediacenter_data` at `/data/mediacenter.db` inside the container

### Copy assets into a running container

If logos/posters were not mounted at build time:

```bash
docker cp logos mediacenter-pwa:/usr/share/nginx/html/
docker cp posters mediacenter-pwa:/usr/share/nginx/html/
```

(Container name may differ; check with `docker ps`.)

### First run / migration

On first visit with the API online, any services previously stored in the browser may be migrated once into SQLite. Set **Settings → Server IP Address** and tap **Save** — the IP is stored in the database and shared by all clients.

---

## API (Docker only)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Health check |
| GET | `/api/bootstrap` | IP, order, and all services |
| GET/PUT | `/api/settings` | Read/update server IP and card order |
| GET/POST | `/api/services` | List / create service |
| GET/PUT/DELETE | `/api/services/:id` | Read / update / delete service |
| POST | `/api/migrate` | One-time import from browser storage (if DB empty) |

`python3 -m http.server` does **not** serve the API — use Docker for shared data.

---

## Managing services

1. Open the sidebar → **Manage Services**, or tap **+** on the home screen.
2. Per service: **name**, **description**, **port**, **card color**, **logo** (path or upload), **how to open**:
   - **Inside app (iframe)** — Radarr, Sonarr, Jellyseerr, etc.
   - **New browser tab** — qBittorrent, Portainer, Navidrome, etc. (required when Firefox shows “will not allow … embedded”)

Default seeds include Radarr, Sonarr, Bazarr, Prowlarr, qBittorrent (tab mode), Jellyseerr, and Homepage.

---

## Deploy steps (nginx only, no shared DB)

Use this only if you are **not** using Docker. Services and IP stay in each browser’s local storage.

1. On your Mac, open Terminal and SSH into your server:

   ```bash
   ssh youruser@192.168.1.100
   ```

2. Create the folder:

   ```bash
   sudo mkdir -p /opt/mediacenter-pwa
   sudo chown -R $USER /opt/mediacenter-pwa
   ```

3. From your Mac, copy all files to the server (run on Mac, not server):

   ```bash
   scp -r /path/to/mediacenter_pwa/* youruser@192.168.1.100:/opt/mediacenter-pwa/
   ```

   Also copy logos and posters from your Flutter project:

   ```bash
   scp -r ~/Desktop/media_center/assets/logos youruser@192.168.1.100:/opt/mediacenter-pwa/
   scp -r ~/Desktop/media_center/assets/posters youruser@192.168.1.100:/opt/mediacenter-pwa/
   scp icon-192.png icon-512.png youruser@192.168.1.100:/opt/mediacenter-pwa/
   ```

4. On your server, run the install script:

   ```bash
   cd /opt/mediacenter-pwa
   chmod +x install.sh
   ./install.sh
   ```

5. Open on any device:

   ```text
   http://YOUR_SERVER_IP:8888
   ```

   `install.sh` configures nginx on port **8888** (not Docker).

---

## Add to Home Screen

**iPhone/iPad (Safari):**

1. Open `http://YOUR_SERVER_IP:8888` in Safari  
2. Tap the Share button (box with arrow)  
3. Tap **Add to Home Screen**  
4. Tap **Add**  
→ App icon appears on the home screen; opens fullscreen without browser UI  

**Android (Chrome):**

1. Open `http://YOUR_SERVER_IP:8888` in Chrome  
2. Tap the 3-dot menu  
3. Tap **Add to Home Screen** or **Install App**  
→ Works the same way  

---

## Troubleshooting

| Issue | What to do |
|-------|------------|
| Services differ on phone vs desktop | Use Docker; avoid nginx-only deploy for multi-device sync |
| Server IP resets | Deploy latest build; save IP in **Settings** with API online (Settings shows “Connected to server database”) |
| Firefox blocks embedded page | Edit service → **How to open** → **New browser tab** |
| Port 8888 already in use | Stop old container or `python3 -m http.server`; then `docker compose up -d` |
| Cards stacked on login/home | Hard-refresh; rebuild Docker image after pulling latest `index.html` |

---

## Local development

```bash
# Static only — no SQLite API
python3 -m http.server 8889

# Full stack (matches production)
cd /home/jebin/docker/compose/mediacenter-pwa
docker compose up -d --build
```
