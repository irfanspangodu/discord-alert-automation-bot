"""
Discord webhook notification system for Discord Alert Automation Bot
"""
import logging
import requests
import time
from typing import Dict, List, Optional
from discord_webhook import DiscordWebhook, DiscordEmbed
from config import Config

logger = logging.getLogger(__name__)

class DiscordNotifier:
    """Discord webhook notification handler"""
    
    def __init__(self):
        """Initialize Discord notifier"""
        self.webhook_url = Config.DISCORD_WEBHOOK_URL
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'User-Agent': 'DiscordBot/1.0'
        })
    
    def send_offer_status_change(self, offer_data: Dict[str, str], old_status: str, new_status: str) -> bool:
        """
        Send notification when offer status changes
        
        Args:
            offer_data: Dictionary containing offer information
            old_status: Previous status
            new_status: New status
        
        Returns:
            True if notification sent successfully, False otherwise
        """
        try:
            # Create webhook
            webhook = DiscordWebhook(url=self.webhook_url)
            
            # Create embed
            embed = self._create_status_change_embed(offer_data, old_status, new_status)
            webhook.add_embed(embed)
            
            # Send notification
            response = webhook.execute()
            
            if response.status_code == 204:
                logger.info(f"Successfully sent Discord notification for offer status change: {offer_data['link']}")
                return True
            else:
                logger.error(f"Failed to send Discord notification. Status code: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending Discord notification: {e}")
            return False
    
    def send_batch_notifications(self, notifications: List[Dict[str, str]]) -> bool:
        """
        Send multiple notifications in batch
        
        Args:
            notifications: List of notification data
        
        Returns:
            True if all notifications sent successfully, False otherwise
        """
        try:
            if not notifications:
                return True
            
            # Send each notification individually
            success_count = 0
            for notification in notifications:
                if self.send_offer_status_change(
                    notification['offer_data'],
                    notification['old_status'],
                    notification['new_status']
                ):
                    success_count += 1
                else:
                    logger.warning(f"Failed to send notification for offer: {notification['offer_data']['link']}")
            
            logger.info(f"Sent {success_count}/{len(notifications)} Discord notifications")
            return success_count == len(notifications)
            
        except Exception as e:
            logger.error(f"Error sending batch Discord notifications: {e}")
            return False
    
    def send_bot_status_notification(self, status: str, message: str, details: Dict = None) -> bool:
        """
        Send bot status notification
        
        Args:
            status: Status type (started, stopped, error, etc.)
            message: Status message
            details: Additional details dictionary
        
        Returns:
            True if notification sent successfully, False otherwise
        """
        try:
            webhook = DiscordWebhook(url=self.webhook_url)
            embed = self._create_bot_status_embed(status, message, details)
            webhook.add_embed(embed)
            
            response = webhook.execute()
            
            if response.status_code == 204:
                logger.info(f"Successfully sent bot status notification: {status}")
                return True
            else:
                logger.error(f"Failed to send bot status notification. Status code: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending bot status notification: {e}")
            return False
    
    def _create_status_change_embed(self, offer_data: Dict[str, str], old_status: str, new_status: str) -> DiscordEmbed:
        """
        Create Discord embed for offer status change
        
        Args:
            offer_data: Offer information
            old_status: Previous status
            new_status: New status
        
        Returns:
            DiscordEmbed object
        """
        embed = DiscordEmbed()
        
        # Set title and color based on status change
        if new_status == Config.STATUS_SOLD:
            embed.title = "🔴 Offer Sold / Not Available"
            embed.color = 0xFF0000  # Red
        elif new_status == Config.STATUS_ERROR:
            embed.title = "⚠️ Offer Error / Link Down"
            embed.color = 0xFFA500  # Orange
        elif new_status == Config.STATUS_ACTIVE and old_status != Config.STATUS_ACTIVE:
            embed.title = "🟢 Offer Available Again"
            embed.color = 0x00FF00  # Green
        else:
            embed.title = "📊 Offer Status Update"
            embed.color = 0x0099FF  # Blue
        
        # Add fields
        embed.add_embed_field(
            name="🔗 Link",
            value=f"[Click here]({offer_data['link']})",
            inline=False
        )
        
        embed.add_embed_field(
            name="📊 Status",
            value=f"**{old_status}** → **{new_status}**",
            inline=True
        )
        
        embed.add_embed_field(
            name="📍 Location",
            value=f"Row {offer_data['row_number']} in Google Sheet",
            inline=True
        )
        
        embed.add_embed_field(
            name="⏰ Time",
            value=f"<t:{int(time.time())}:F>",
            inline=True
        )
        
        # Add footer
        embed.set_footer(text="Discord Alert Bot", icon_url="https://cdn.discordapp.com/embed/avatars/0.png")
        embed.set_timestamp()
        
        return embed
    
    def _create_bot_status_embed(self, status: str, message: str, details: Dict = None) -> DiscordEmbed:
        """
        Create Discord embed for bot status
        
        Args:
            status: Status type
            message: Status message
            details: Additional details
        
        Returns:
            DiscordEmbed object
        """
        embed = DiscordEmbed()
        
        # Set title and color based on status
        status_config = {
            'started': ("🤖 Bot Started", 0x00FF00),
            'stopped': ("🛑 Bot Stopped", 0xFF0000),
            'error': ("❌ Bot Error", 0xFF0000),
            'warning': ("⚠️ Bot Warning", 0xFFA500),
            'info': ("ℹ️ Bot Info", 0x0099FF)
        }
        
        title, color = status_config.get(status, ("📊 Bot Status", 0x0099FF))
        embed.title = title
        embed.color = color
        
        # Add description
        embed.description = message
        
        # Add details if provided
        if details:
            for key, value in details.items():
                embed.add_embed_field(
                    name=key.replace('_', ' ').title(),
                    value=str(value),
                    inline=True
                )
        
        # Add timestamp
        embed.set_timestamp()
        embed.set_footer(text="Discord Alert Bot")
        
        return embed
    
    def test_webhook(self) -> bool:
        """
        Test Discord webhook connection
        
        Returns:
            True if webhook is working, False otherwise
        """
        try:
            webhook = DiscordWebhook(url=self.webhook_url)
            embed = DiscordEmbed(
                title="🧪 Webhook Test",
                description="This is a test message from the Discord Alert Bot",
                color=0x0099FF
            )
            embed.set_timestamp()
            webhook.add_embed(embed)
            
            response = webhook.execute()
            
            if response.status_code == 204:
                logger.info("Discord webhook test successful")
                return True
            else:
                logger.error(f"Discord webhook test failed. Status code: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Discord webhook test error: {e}")
            return False
    
    def send_daily_summary(self, summary_data: Dict[str, int]) -> bool:
        """
        Send daily summary of bot activity
        
        Args:
            summary_data: Dictionary with summary statistics
        
        Returns:
            True if summary sent successfully, False otherwise
        """
        try:
            webhook = DiscordWebhook(url=self.webhook_url)
            embed = DiscordEmbed(
                title="📊 Daily Summary",
                description="Daily activity summary from Discord Alert Bot",
                color=0x0099FF
            )
            
            # Add summary fields
            for key, value in summary_data.items():
                embed.add_embed_field(
                    name=key.replace('_', ' ').title(),
                    value=str(value),
                    inline=True
                )
            
            embed.set_timestamp()
            embed.set_footer(text="Discord Alert Bot - Daily Summary")
            webhook.add_embed(embed)
            
            response = webhook.execute()
            
            if response.status_code == 204:
                logger.info("Successfully sent daily summary")
                return True
            else:
                logger.error(f"Failed to send daily summary. Status code: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending daily summary: {e}")
            return False
