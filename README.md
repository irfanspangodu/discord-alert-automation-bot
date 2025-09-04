# Discord Alert Automation Bot

A powerful Python-based automation bot that monitors offer links in Google Sheets and sends Discord notifications when offers become sold or unavailable. Perfect for tracking online marketplace listings, product availability, or any web-based offers.

## Features

- **Google Sheets Integration**: Automatically fetches offer links from your Google Sheet
- **Smart Link Checking**: Uses both content analysis and image comparison to detect offer status
- **Discord Notifications**: Instant alerts when offers change status (Active → Sold/Error)
- **Image Recognition**: Compares page screenshots with reference images for accurate detection
- **Automated Scheduling**: Runs 24/7 with configurable check intervals
- **Auto-Restart**: Built-in systemd service for automatic restart on VPS reboots
- **Monitoring**: Comprehensive logging and performance monitoring
- **Error Handling**: Robust error handling with retry mechanisms
- **Easy Configuration**: Simple environment-based configuration

## Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Google Sheet  │───▶│   Discord Bot    │───▶│  Discord Webhook│
│   (Offer Links) │    │   (Python)       │    │  (Notifications)│
└─────────────────┘    └──────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌──────────────────┐
                       │   Web Scraper    │
                       │  (Selenium/BS4)  │
                       └──────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.8+
- Google Cloud Project with Sheets API enabled
- Discord webhook URL
- VPS or server for 24/7 operation (Ubuntu/Debian recommended)

### 1. Clone and Setup

```bash
git clone <repository-url>
cd discord-alert-bot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Google Sheets Setup

1. **Create a Google Cloud Project**:
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project or select existing one
   - Enable the Google Sheets API

2. **Create Service Account**:
   - Go to IAM & Admin → Service Accounts
   - Create a new service account
   - Download the JSON credentials file as `credentials.json`

3. **Setup Your Google Sheet**:
   - Create a new Google Sheet
   - Share it with your service account email (found in credentials.json)
   - Structure your sheet as follows:

   | Column A (Links) | Column B (Status) | Column C (Last Checked) |
   |------------------|-------------------|-------------------------|
   | https://example.com/offer1 | Active | 2024-01-01 12:00:00 |
   | https://example.com/offer2 | Active | 2024-01-01 12:00:00 |

### 3. Discord Setup

1. **Create Discord Webhook**:
   - Go to your Discord server settings
   - Navigate to Integrations → Webhooks
   - Create a new webhook
   - Copy the webhook URL

### 4. Configuration

1. **Copy environment template**:
   ```bash
   cp env.example .env
   ```

2. **Edit configuration**:
   ```bash
   nano .env
   ```

   Update the following values:
   ```env
   GOOGLE_SHEET_ID=your_google_sheet_id_here
   DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/your_webhook_url_here
   CHECK_INTERVAL_MINUTES=5
   ```

3. **Add credentials**:
   ```bash
   cp your-credentials.json credentials.json
   ```

### 5. Reference Images (Optional but Recommended)

For better accuracy, add reference images to compare against:

```bash
mkdir reference_images
# Add your reference images:
# - active.png (screenshot of an active offer page)
# - sold.png (screenshot of a sold offer page)
```

### 6. Test the Setup

```bash
python test_bot.py
```

### 7. Run the Bot

**Local testing**:
```bash
python discord_bot.py
```

**Production (VPS)**:
```bash
# Use the deployment script
chmod +x deploy.sh
./deploy.sh

# Or manually setup systemd service
sudo systemctl start discord-bot
sudo systemctl enable discord-bot
```

## Configuration Options

| Variable | Description | Default |
|----------|-------------|---------|
| `GOOGLE_SHEET_ID` | Your Google Sheet ID | Required |
| `DISCORD_WEBHOOK_URL` | Discord webhook URL | Required |
| `CHECK_INTERVAL_MINUTES` | Check interval in minutes | 5 |
| `REQUEST_TIMEOUT` | HTTP request timeout | 30 |
| `SELENIUM_HEADLESS` | Run browser in headless mode | True |
| `IMAGE_SIMILARITY_THRESHOLD` | Image comparison threshold | 0.8 |
| `LOG_LEVEL` | Logging level (DEBUG/INFO/WARNING/ERROR) | INFO |

## Advanced Features

### Image Comparison

The bot can use reference images for more accurate status detection:

1. Take screenshots of:
   - An active offer page → save as `reference_images/active.png`
   - A sold offer page → save as `reference_images/sold.png`

2. The bot will compare each page against these references using computer vision

### Custom Status Detection

You can customize how the bot detects offer status by modifying the `_analyze_content` method in `web_scraper.py`:

```python
# Add your custom indicators
sold_indicators = [
    'sold', 'unavailable', 'not available', 'out of stock',
    'your_custom_indicator'
]
```

### Monitoring and Logs

- **Logs**: Check `discord_bot.log` for detailed logs
- **System Status**: `./monitor_bot.sh` for system metrics
- **Service Status**: `sudo systemctl status discord-bot`

## Troubleshooting

### Common Issues

1. **Google Sheets API Error**:
   - Verify credentials.json is correct
   - Ensure service account has access to the sheet
   - Check if Google Sheets API is enabled

2. **Discord Webhook Not Working**:
   - Verify webhook URL is correct
   - Check if webhook is still active in Discord
   - Test with: `python -c "from discord_notifier import DiscordNotifier; DiscordNotifier().test_webhook()"`

3. **Selenium/Chrome Issues**:
   - Install Chrome and ChromeDriver: `sudo apt install google-chrome-stable`
   - Check Chrome version compatibility
   - Try running in non-headless mode for debugging

4. **Permission Errors**:
   - Ensure bot has write permissions to log and screenshot directories
   - Check file ownership: `sudo chown -R ubuntu:ubuntu /path/to/bot`

### Debug Mode

Run with debug logging:
```bash
LOG_LEVEL=DEBUG python discord_bot.py
```

### Manual Testing

Test individual components:
```bash
# Test Google Sheets
python -c "from google_sheets_client import GoogleSheetsClient; print(GoogleSheetsClient().test_connection())"

# Test Discord webhook
python -c "from discord_notifier import DiscordNotifier; print(DiscordNotifier().test_webhook())"

# Test web scraper
python -c "from web_scraper import WebScraper; scraper = WebScraper(); print(scraper.check_offer_status('https://httpbin.org/get')); scraper.cleanup()"
```

## Monitoring

### System Metrics

The bot includes built-in monitoring:

```bash
# Check bot status
./monitor_bot.sh

# View real-time logs
journalctl -u discord-bot -f

# Check system resources
htop
```

### Performance Metrics

- CPU and memory usage tracking
- Response time monitoring
- Error rate analysis
- Success rate calculation

## Maintenance

### Log Rotation

Logs are automatically rotated daily and kept for 7 days.

### Backup

Automatic daily backups are created:
```bash
# Manual backup
./backup.sh

# Restore from backup
tar -xzf backup-file.tar.gz
```

### Updates

To update the bot:
```bash
git pull
source venv/bin/activate
pip install -r requirements.txt
sudo systemctl restart discord-bot
```

## Deployment on VPS

### Recommended VPS Providers

- **DigitalOcean**: $5/month droplet
- **Hetzner**: €3.29/month VPS
- **Vultr**: $2.50/month instance
- **Linode**: $5/month nanode

### VPS Requirements

- **OS**: Ubuntu 20.04+ or Debian 11+
- **RAM**: 1GB minimum (2GB recommended)
- **Storage**: 20GB minimum
- **CPU**: 1 vCPU minimum

### Automated Deployment

Use the provided deployment script:

```bash
# On your VPS
wget https://your-repo-url/raw/main/deploy.sh
chmod +x deploy.sh
./deploy.sh
```

## Performance Optimization

### For High-Volume Monitoring

1. **Increase check interval** for less critical offers
2. **Use batch processing** for Google Sheets updates
3. **Implement caching** for frequently checked URLs
4. **Use multiple worker processes** for parallel checking

### Resource Management

- Monitor memory usage (Chrome can be memory-intensive)
- Set appropriate timeouts
- Clean up old screenshots regularly
- Use headless mode in production

## Security Considerations

- Store credentials securely
- Use environment variables for sensitive data
- Regularly rotate API keys
- Monitor access logs
- Keep dependencies updated

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

If you encounter issues:

1. Check the troubleshooting section
2. Review the logs
3. Run the test suite
4. Open an issue with detailed information

## Roadmap

- [ ] Web dashboard for monitoring
- [ ] Multiple Google Sheets support
- [ ] Advanced image recognition
- [ ] Email notifications
- [ ] Slack integration
- [ ] REST API for external control
- [ ] Docker containerization
- [ ] Kubernetes deployment

---
