"""
Advanced logging configuration for Discord Alert Automation Bot
"""
import logging
import logging.handlers
import os
import sys
from datetime import datetime
from config import Config

class ColoredFormatter(logging.Formatter):
    """Colored formatter for console output"""
    
    COLORS = {
        'DEBUG': '\033[36m',    # Cyan
        'INFO': '\033[32m',     # Green
        'WARNING': '\033[33m',  # Yellow
        'ERROR': '\033[31m',    # Red
        'CRITICAL': '\033[35m', # Magenta
        'RESET': '\033[0m'      # Reset
    }
    
    def format(self, record):
        # Add color to the level name
        if record.levelname in self.COLORS:
            record.levelname = f"{self.COLORS[record.levelname]}{record.levelname}{self.COLORS['RESET']}"
        
        return super().format(record)

class BotLogger:
    """Custom logger for Discord Alert Bot"""
    
    def __init__(self):
        self.logger = None
        self._setup_logger()
    
    def _setup_logger(self):
        """Setup the logger with multiple handlers"""
        # Create logger
        self.logger = logging.getLogger('discord_alert_bot')
        self.logger.setLevel(getattr(logging, Config.LOG_LEVEL.upper()))
        
        # Clear existing handlers
        self.logger.handlers.clear()
        
        # Create formatters
        detailed_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
        )
        
        simple_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s'
        )
        
        colored_formatter = ColoredFormatter(
            '%(asctime)s - %(levelname)s - %(message)s'
        )
        
        # File handler with rotation
        file_handler = logging.handlers.RotatingFileHandler(
            Config.LOG_FILE,
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(detailed_formatter)
        
        # Console handler with colors
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, Config.LOG_LEVEL.upper()))
        console_handler.setFormatter(colored_formatter)
        
        # Error file handler
        error_handler = logging.handlers.RotatingFileHandler(
            'errors.log',
            maxBytes=5*1024*1024,  # 5MB
            backupCount=3
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(detailed_formatter)
        
        # Add handlers
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
        self.logger.addHandler(error_handler)
        
        # Prevent duplicate logs
        self.logger.propagate = False
    
    def get_logger(self):
        """Get the configured logger"""
        return self.logger
    
    def log_bot_start(self, config_info: dict):
        """Log bot startup information"""
        self.logger.info("=" * 60)
        self.logger.info("DISCORD ALERT BOT STARTING")
        self.logger.info("=" * 60)
        self.logger.info(f"Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self.logger.info(f"Log Level: {Config.LOG_LEVEL}")
        self.logger.info(f"Check Interval: {Config.CHECK_INTERVAL_MINUTES} minutes")
        self.logger.info(f"Google Sheet ID: {Config.GOOGLE_SHEET_ID}")
        self.logger.info(f"Discord Webhook: {'Configured' if Config.DISCORD_WEBHOOK_URL else 'Not configured'}")
        self.logger.info("=" * 60)
    
    def log_bot_stop(self, stats: dict):
        """Log bot shutdown information"""
        self.logger.info("=" * 60)
        self.logger.info("DISCORD ALERT BOT STOPPING")
        self.logger.info("=" * 60)
        self.logger.info(f"Stop Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self.logger.info(f"Total Checks: {stats.get('total_checks', 0)}")
        self.logger.info(f"Status Changes: {stats.get('status_changes', 0)}")
        self.logger.info(f"Errors: {stats.get('errors', 0)}")
        if stats.get('start_time'):
            uptime = datetime.now() - stats['start_time']
            self.logger.info(f"Uptime: {uptime}")
        self.logger.info("=" * 60)
    
    def log_offer_check_start(self, total_offers: int):
        """Log start of offer checking cycle"""
        self.logger.info(f"Starting offer check cycle - {total_offers} offers to check")
    
    def log_offer_check_complete(self, checked: int, changes: int, errors: int):
        """Log completion of offer checking cycle"""
        self.logger.info(f"Offer check cycle completed - Checked: {checked}, Changes: {changes}, Errors: {errors}")
    
    def log_status_change(self, url: str, old_status: str, new_status: str, row: int):
        """Log offer status change"""
        self.logger.info(f"STATUS CHANGE - Row {row}: {old_status} → {new_status} | {url}")
    
    def log_error(self, error: str, context: str = ""):
        """Log error with context"""
        if context:
            self.logger.error(f"ERROR in {context}: {error}")
        else:
            self.logger.error(f"ERROR: {error}")
    
    def log_warning(self, warning: str, context: str = ""):
        """Log warning with context"""
        if context:
            self.logger.warning(f"WARNING in {context}: {warning}")
        else:
            self.logger.warning(f"WARNING: {warning}")

# Global logger instance
bot_logger = BotLogger()
logger = bot_logger.get_logger()

def get_logger(name: str = None):
    """Get a logger instance"""
    if name:
        return logging.getLogger(f'discord_alert_bot.{name}')
    return logger
