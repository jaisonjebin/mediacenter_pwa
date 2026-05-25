# Media Center PWA — Docker Compose (external directory)

Run the stack from `~/docker/compose/mediacenter-pwa` while the app source stays in the project repo.

## One-time setup

```bash
chmod +x /mnt/storage/workspace/mediacenter_pwa/deploy/mediacenter-pwa/setup.sh
/mnt/storage/workspace/mediacenter_pwa/deploy/mediacenter-pwa/setup.sh /home/jebin/docker/compose/mediacenter-pwa
```

## Start / update

```bash
cd /home/jebin/docker/compose/mediacenter-pwa
docker compose up -d --build
```

SQLite database: `./data/mediacenter.db` (persists in this folder).

## Stop old container

If you previously ran compose from the project root:

```bash
cd /mnt/storage/workspace/mediacenter_pwa && docker compose down
cd /home/jebin/docker/compose/mediacenter-pwa && docker compose up -d --build
```

## Change project path

Edit `docker-compose.yml` → `build.context` to your repo path, or re-run `setup.sh`.
