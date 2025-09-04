"""
Monitoring and health check module for Discord Alert Automation Bot
"""
import logging
import psutil
import time
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from config import Config

logger = logging.getLogger(__name__)

class BotMonitor:
    """Monitor bot health and performance"""
    
    def __init__(self):
        """Initialize the monitor"""
        self.start_time = datetime.now()
        self.check_history = []
        self.error_history = []
        self.performance_metrics = {
            'cpu_usage': [],
            'memory_usage': [],
            'response_times': [],
            'error_rates': []
        }
        self.max_history_size = 100
    
    def log_check_cycle(self, offers_checked: int, changes: int, errors: int, duration: float):
        """
        Log a check cycle
        
        Args:
            offers_checked: Number of offers checked
            changes: Number of status changes detected
            errors: Number of errors encountered
            duration: Duration of the check cycle in seconds
        """
        cycle_data = {
            'timestamp': datetime.now(),
            'offers_checked': offers_checked,
            'changes': changes,
            'errors': errors,
            'duration': duration,
            'success_rate': (offers_checked - errors) / offers_checked if offers_checked > 0 else 0
        }
        
        self.check_history.append(cycle_data)
        
        # Keep only recent history
        if len(self.check_history) > self.max_history_size:
            self.check_history.pop(0)
        
        logger.info(f"Check cycle logged: {offers_checked} offers, {changes} changes, {errors} errors, {duration:.2f}s")
    
    def log_error(self, error_type: str, error_message: str, context: str = ""):
        """
        Log an error
        
        Args:
            error_type: Type of error
            error_message: Error message
            context: Additional context
        """
        error_data = {
            'timestamp': datetime.now(),
            'type': error_type,
            'message': error_message,
            'context': context
        }
        
        self.error_history.append(error_data)
        
        # Keep only recent errors
        if len(self.error_history) > self.max_history_size:
            self.error_history.pop(0)
        
        logger.error(f"Error logged: {error_type} - {error_message}")
    
    def get_system_metrics(self) -> Dict:
        """
        Get current system metrics
        
        Returns:
            Dictionary with system metrics
        """
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            memory_used_mb = memory.used / (1024 * 1024)
            memory_total_mb = memory.total / (1024 * 1024)
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_percent = disk.percent
            disk_free_gb = disk.free / (1024 * 1024 * 1024)
            
            # Process info
            process = psutil.Process()
            process_memory_mb = process.memory_info().rss / (1024 * 1024)
            process_cpu_percent = process.cpu_percent()
            
            # Update performance metrics
            self.performance_metrics['cpu_usage'].append(cpu_percent)
            self.performance_metrics['memory_usage'].append(memory_percent)
            
            # Keep only recent metrics
            for key in self.performance_metrics:
                if len(self.performance_metrics[key]) > self.max_history_size:
                    self.performance_metrics[key].pop(0)
            
            return {
                'timestamp': datetime.now(),
                'system': {
                    'cpu_percent': cpu_percent,
                    'memory_percent': memory_percent,
                    'memory_used_mb': memory_used_mb,
                    'memory_total_mb': memory_total_mb,
                    'disk_percent': disk_percent,
                    'disk_free_gb': disk_free_gb
                },
                'process': {
                    'memory_mb': process_memory_mb,
                    'cpu_percent': process_cpu_percent,
                    'pid': process.pid
                },
                'bot': {
                    'uptime_seconds': (datetime.now() - self.start_time).total_seconds(),
                    'total_checks': len(self.check_history),
                    'total_errors': len(self.error_history)
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting system metrics: {e}")
            return {}
    
    def get_health_status(self) -> Dict:
        """
        Get overall health status
        
        Returns:
            Dictionary with health status
        """
        try:
            metrics = self.get_system_metrics()
            
            # Calculate health indicators
            recent_checks = self.check_history[-10:] if len(self.check_history) >= 10 else self.check_history
            recent_errors = self.error_history[-10:] if len(self.error_history) >= 10 else self.error_history
            
            # Success rate
            if recent_checks:
                avg_success_rate = sum(check['success_rate'] for check in recent_checks) / len(recent_checks)
            else:
                avg_success_rate = 1.0
            
            # Error rate
            if recent_checks:
                error_rate = sum(check['errors'] for check in recent_checks) / sum(check['offers_checked'] for check in recent_checks)
            else:
                error_rate = 0.0
            
            # System health
            system_healthy = True
            if metrics:
                if metrics['system']['cpu_percent'] > 90:
                    system_healthy = False
                if metrics['system']['memory_percent'] > 90:
                    system_healthy = False
                if metrics['system']['disk_percent'] > 90:
                    system_healthy = False
            
            # Overall health
            overall_health = "healthy"
            if not system_healthy or avg_success_rate < 0.8 or error_rate > 0.2:
                overall_health = "unhealthy"
            elif avg_success_rate < 0.9 or error_rate > 0.1:
                overall_health = "warning"
            
            return {
                'overall_health': overall_health,
                'system_healthy': system_healthy,
                'success_rate': avg_success_rate,
                'error_rate': error_rate,
                'recent_checks': len(recent_checks),
                'recent_errors': len(recent_errors),
                'uptime_hours': (datetime.now() - self.start_time).total_seconds() / 3600,
                'metrics': metrics
            }
            
        except Exception as e:
            logger.error(f"Error getting health status: {e}")
            return {'overall_health': 'unknown', 'error': str(e)}
    
    def get_performance_summary(self, hours: int = 24) -> Dict:
        """
        Get performance summary for the last N hours
        
        Args:
            hours: Number of hours to look back
        
        Returns:
            Dictionary with performance summary
        """
        try:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            
            # Filter recent data
            recent_checks = [check for check in self.check_history if check['timestamp'] >= cutoff_time]
            recent_errors = [error for error in self.error_history if error['timestamp'] >= cutoff_time]
            
            if not recent_checks:
                return {'message': f'No data available for the last {hours} hours'}
            
            # Calculate statistics
            total_offers = sum(check['offers_checked'] for check in recent_checks)
            total_changes = sum(check['changes'] for check in recent_checks)
            total_errors = sum(check['errors'] for check in recent_checks)
            total_duration = sum(check['duration'] for check in recent_checks)
            
            avg_duration = total_duration / len(recent_checks) if recent_checks else 0
            success_rate = (total_offers - total_errors) / total_offers if total_offers > 0 else 0
            change_rate = total_changes / total_offers if total_offers > 0 else 0
            error_rate = total_errors / total_offers if total_offers > 0 else 0
            
            # CPU and memory trends
            recent_cpu = self.performance_metrics['cpu_usage'][-len(recent_checks):] if self.performance_metrics['cpu_usage'] else []
            recent_memory = self.performance_metrics['memory_usage'][-len(recent_checks):] if self.performance_metrics['memory_usage'] else []
            
            avg_cpu = sum(recent_cpu) / len(recent_cpu) if recent_cpu else 0
            avg_memory = sum(recent_memory) / len(recent_memory) if recent_memory else 0
            
            return {
                'period_hours': hours,
                'total_checks': len(recent_checks),
                'total_offers_checked': total_offers,
                'total_changes': total_changes,
                'total_errors': total_errors,
                'success_rate': success_rate,
                'change_rate': change_rate,
                'error_rate': error_rate,
                'avg_duration_seconds': avg_duration,
                'avg_cpu_percent': avg_cpu,
                'avg_memory_percent': avg_memory,
                'error_types': self._get_error_type_summary(recent_errors)
            }
            
        except Exception as e:
            logger.error(f"Error getting performance summary: {e}")
            return {'error': str(e)}
    
    def _get_error_type_summary(self, errors: List[Dict]) -> Dict[str, int]:
        """
        Get summary of error types
        
        Args:
            errors: List of error dictionaries
        
        Returns:
            Dictionary with error type counts
        """
        error_types = {}
        for error in errors:
            error_type = error.get('type', 'unknown')
            error_types[error_type] = error_types.get(error_type, 0) + 1
        return error_types
    
    def check_disk_space(self, min_free_gb: float = 1.0) -> bool:
        """
        Check if there's enough disk space
        
        Args:
            min_free_gb: Minimum free space required in GB
        
        Returns:
            True if enough space, False otherwise
        """
        try:
            disk = psutil.disk_usage('/')
            free_gb = disk.free / (1024 * 1024 * 1024)
            return free_gb >= min_free_gb
        except Exception as e:
            logger.error(f"Error checking disk space: {e}")
            return False
    
    def cleanup_old_logs(self, days: int = 7):
        """
        Clean up old log files
        
        Args:
            days: Number of days to keep logs
        """
        try:
            cutoff_time = datetime.now() - timedelta(days=days)
            log_dir = os.path.dirname(Config.LOG_FILE) or '.'
            
            for filename in os.listdir(log_dir):
                if filename.endswith('.log'):
                    filepath = os.path.join(log_dir, filename)
                    if os.path.isfile(filepath):
                        file_time = datetime.fromtimestamp(os.path.getmtime(filepath))
                        if file_time < cutoff_time:
                            os.remove(filepath)
                            logger.info(f"Cleaned up old log file: {filename}")
                            
        except Exception as e:
            logger.error(f"Error cleaning up old logs: {e}")

# Global monitor instance
monitor = BotMonitor()
