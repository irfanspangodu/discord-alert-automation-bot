#!/bin/bash

# Discord Alert Automation Bot - Deployment Script
# This script sets up the bot on a VPS (Ubuntu/Debian)

set -e

echo "🚀 Starting Discord Alert Bot deployment..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
BOT_USER="ubuntu"
BOT_DIR="/home/ubuntu/discord-alert-bot"
SERVICE_NAME="discord-bot"

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running as root
if [ "$EUID" -eq 0 ]; then
    print_error "Please do not run this script as root. Run as a regular user with sudo privileges."
    exit 1
fi

# Check if user has sudo privileges
if ! sudo -n true 2>/dev/null; then
    print_error "This script requires sudo privileges. Please run with sudo or ensure your user has sudo access."
    exit 1
fi

print_status "Updating system packages..."
sudo apt update && sudo apt upgrade -y

print_status "Installing required system packages..."
sudo apt install -y python3 python3-pip python3-venv git curl wget unzip

print_status "Installing Google Chrome and ChromeDriver..."
# Add Google Chrome repository
wget -q -O - https://dl.google.com/linux/linux_signing_key.pub | sudo apt-key add -
echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" | sudo tee /etc/apt/sources.list.d/google-chrome.list
sudo apt update
sudo apt install -y google-chrome-stable

# Install ChromeDriver
CHROME_VERSION=$(google-chrome --version | awk '{print $3}' | cut -d. -f1-3)
CHROMEDRIVER_VERSION=$(curl -s "https://chromedriver.storage.googleapis.com/LATEST_RELEASE_${CHROME_VERSION}")
wget -O /tmp/chromedriver.zip "https://chromedriver.storage.googleapis.com/${CHROMEDRIVER_VERSION}/chromedriver_linux64.zip"
sudo unzip /tmp/chromedriver.zip -d /usr/local/bin/
sudo chmod +x /usr/local/bin/chromedriver
rm /tmp/chromedriver.zip

print_status "Creating bot directory..."
sudo mkdir -p $BOT_DIR
sudo chown $BOT_USER:$BOT_USER $BOT_DIR

print_status "Setting up Python virtual environment..."
cd $BOT_DIR
python3 -m venv venv
source venv/bin/activate

print_status "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

print_status "Creating necessary directories..."
mkdir -p screenshots reference_images logs

print_status "Setting up systemd service..."
sudo cp discord-bot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable $SERVICE_NAME

print_status "Setting up log rotation..."
sudo tee /etc/logrotate.d/discord-bot > /dev/null <<EOF
$BOT_DIR/*.log {
    daily
    missingok
    rotate 7
    compress
    delaycompress
    notifempty
    create 644 $BOT_USER $BOT_USER
    postrotate
        systemctl reload $SERVICE_NAME
    endscript
}
EOF

print_status "Setting up firewall rules..."
sudo ufw allow ssh
sudo ufw allow out 80
sudo ufw allow out 443
sudo ufw --force enable

print_status "Creating configuration template..."
if [ ! -f "$BOT_DIR/.env" ]; then
    cp env.example $BOT_DIR/.env
    print_warning "Configuration file created at $BOT_DIR/.env"
    print_warning "Please edit this file with your actual configuration values before starting the bot."
fi

print_status "Setting up monitoring script..."
cat > $BOT_DIR/monitor_bot.sh << 'EOF'
#!/bin/bash
# Bot monitoring script

BOT_DIR="/home/ubuntu/discord-alert-bot"
SERVICE_NAME="discord-bot"

echo "=== Discord Alert Bot Status ==="
echo "Service Status: $(systemctl is-active $SERVICE_NAME)"
echo "Service Enabled: $(systemctl is-enabled $SERVICE_NAME)"
echo "Uptime: $(systemctl show $SERVICE_NAME --property=ActiveEnterTimestamp --value)"
echo "Memory Usage: $(ps aux | grep discord_bot.py | grep -v grep | awk '{print $4"%"}')"
echo "CPU Usage: $(ps aux | grep discord_bot.py | grep -v grep | awk '{print $3"%"}')"
echo "Log Size: $(du -h $BOT_DIR/*.log 2>/dev/null | awk '{print $1}' | head -1)"
echo "================================"
EOF

chmod +x $BOT_DIR/monitor_bot.sh

print_status "Setting up backup script..."
cat > $BOT_DIR/backup.sh << 'EOF'
#!/bin/bash
# Backup script for Discord Alert Bot

BOT_DIR="/home/ubuntu/discord-alert-bot"
BACKUP_DIR="/home/ubuntu/backups/discord-bot"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR
tar -czf "$BACKUP_DIR/discord-bot-backup-$DATE.tar.gz" -C $BOT_DIR .

# Keep only last 7 backups
find $BACKUP_DIR -name "discord-bot-backup-*.tar.gz" -mtime +7 -delete

echo "Backup completed: discord-bot-backup-$DATE.tar.gz"
EOF

chmod +x $BOT_DIR/backup.sh

print_status "Setting up cron jobs..."
# Add backup job to crontab
(crontab -l 2>/dev/null; echo "0 2 * * * $BOT_DIR/backup.sh") | crontab -

print_success "Deployment completed successfully!"
echo ""
echo "📋 Next steps:"
echo "1. Edit the configuration file: nano $BOT_DIR/.env"
echo "2. Add your Google Sheets credentials: cp your-credentials.json $BOT_DIR/credentials.json"
echo "3. Add reference images to: $BOT_DIR/reference_images/"
echo "4. Start the bot: sudo systemctl start $SERVICE_NAME"
echo "5. Check status: sudo systemctl status $SERVICE_NAME"
echo "6. View logs: journalctl -u $SERVICE_NAME -f"
echo ""
echo "🔧 Useful commands:"
echo "  Start bot:   sudo systemctl start $SERVICE_NAME"
echo "  Stop bot:    sudo systemctl stop $SERVICE_NAME"
echo "  Restart bot: sudo systemctl restart $SERVICE_NAME"
echo "  Check logs:  journalctl -u $SERVICE_NAME -f"
echo "  Monitor:     $BOT_DIR/monitor_bot.sh"
echo ""
print_warning "Remember to configure your .env file before starting the bot!"
