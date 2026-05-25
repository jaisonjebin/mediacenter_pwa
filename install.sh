#!/bin/bash
# ═══════════════════════════════════════════════════════════════
#  Media Center PWA — Ubuntu Server Install Script
#  Runs on your Dell OptiPlex (same machine as your *arr stack)
#  Serves the PWA on port 8888 via nginx
# ═══════════════════════════════════════════════════════════════

set -e

PWA_DIR="/opt/mediacenter-pwa"
PORT=8888

echo ">>> Installing Media Center PWA..."

# 1. Install nginx if not already present
if ! command -v nginx &> /dev/null; then
  echo ">>> Installing nginx..."
  sudo apt update && sudo apt install -y nginx
fi

# 2. Create the web root
sudo mkdir -p "$PWA_DIR"
sudo chown -R $USER:$USER "$PWA_DIR"

# 3. Copy PWA files to web root
echo ">>> Copying PWA files..."
cp -r ./* "$PWA_DIR/"

# 4. Write nginx config
sudo tee /etc/nginx/sites-available/mediacenter > /dev/null << EOF
server {
    listen $PORT;
    server_name _;
    root $PWA_DIR;
    index index.html;

    # Serve PWA files
    location / {
        try_files \$uri \$uri/ /index.html;
        add_header Cache-Control "no-cache";
    }

    # Cache assets (logos, posters, icons)
    location ~* \.(jpg|jpeg|png|gif|ico|svg|webp)$ {
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    # Service worker — never cache
    location /sw.js {
        add_header Cache-Control "no-cache";
        add_header Service-Worker-Allowed "/";
    }

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN";
    add_header X-Content-Type-Options "nosniff";
}
EOF

# 5. Enable the site
sudo ln -sf /etc/nginx/sites-available/mediacenter \
            /etc/nginx/sites-enabled/mediacenter

# 6. Test and reload nginx
sudo nginx -t && sudo systemctl reload nginx

# 7. Allow port through firewall (if ufw is active)
if sudo ufw status | grep -q "Status: active"; then
  sudo ufw allow $PORT/tcp
  echo ">>> Firewall: opened port $PORT"
fi

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "  ✓ Media Center PWA is live!"
echo ""
echo "  Open on any device on your network:"
echo "  http://$(hostname -I | awk '{print $1}'):$PORT"
echo ""
echo "  On iPhone/iPad: open in Safari → Share → Add to Home Screen"
echo "  On Android:     open in Chrome  → menu → Add to Home Screen"
echo "═══════════════════════════════════════════════════════════"
