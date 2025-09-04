"""
Web scraping and image comparison module for Discord Alert Automation Bot
"""
import logging
import time
import os
import requests
from typing import Optional, Tuple
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from PIL import Image
import cv2
import numpy as np
from bs4 import BeautifulSoup
from config import Config

logger = logging.getLogger(__name__)

class WebScraper:
    """Web scraper with image comparison capabilities"""
    
    def __init__(self):
        """Initialize the web scraper"""
        self.driver = None
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': Config.USER_AGENT
        })
        self._setup_directories()
    
    def _setup_directories(self):
        """Create necessary directories for screenshots and reference images"""
        os.makedirs(Config.SCREENSHOT_DIR, exist_ok=True)
        os.makedirs(Config.REFERENCE_IMAGES_DIR, exist_ok=True)
    
    def _init_driver(self):
        """Initialize Selenium WebDriver"""
        try:
            chrome_options = Options()
            
            if Config.SELENIUM_HEADLESS:
                chrome_options.add_argument('--headless')
            
            chrome_options.add_argument(f'--window-size={Config.SELENIUM_WINDOW_SIZE}')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--disable-extensions')
            chrome_options.add_argument('--disable-logging')
            chrome_options.add_argument('--disable-web-security')
            chrome_options.add_argument('--allow-running-insecure-content')
            chrome_options.add_argument(f'--user-agent={Config.USER_AGENT}')
            
            # Additional stability options
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            logger.info("Selenium WebDriver initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize WebDriver: {e}")
            raise
    
    def _cleanup_driver(self):
        """Clean up WebDriver resources"""
        if self.driver:
            try:
                self.driver.quit()
                self.driver = None
                logger.debug("WebDriver cleaned up successfully")
            except Exception as e:
                logger.warning(f"Error cleaning up WebDriver: {e}")
    
    def check_offer_status(self, url: str, reference_images: dict = None) -> Tuple[str, str, Optional[str]]:
        """
        Check the status of an offer by analyzing the webpage
        
        Args:
            url: The offer URL to check
            reference_images: Dictionary with 'active' and 'sold' reference image paths
        
        Returns:
            Tuple of (status, error_message, screenshot_path)
            status: 'Active', 'Sold', or 'Error'
            error_message: Error description if status is 'Error'
            screenshot_path: Path to screenshot if taken
        """
        screenshot_path = None
        
        try:
            # First try with requests for faster checking
            try:
                response = self.session.get(url, timeout=Config.REQUEST_TIMEOUT)
                response.raise_for_status()
                
                # If we have reference images, we need to use Selenium for visual comparison
                if reference_images and ('active' in reference_images or 'sold' in reference_images):
                    return self._check_with_selenium(url, reference_images)
                else:
                    # Use basic content analysis
                    return self._analyze_content(response.text, url)
                    
            except requests.exceptions.RequestException as e:
                logger.warning(f"Requests failed for {url}, trying with Selenium: {e}")
                return self._check_with_selenium(url, reference_images)
                
        except Exception as e:
            logger.error(f"Unexpected error checking offer {url}: {e}")
            return Config.STATUS_ERROR, str(e), screenshot_path
    
    def _check_with_selenium(self, url: str, reference_images: dict = None) -> Tuple[str, str, Optional[str]]:
        """
        Check offer status using Selenium for visual comparison
        
        Args:
            url: The offer URL to check
            reference_images: Dictionary with reference image paths
        
        Returns:
            Tuple of (status, error_message, screenshot_path)
        """
        screenshot_path = None
        
        try:
            # Initialize driver if not already done
            if not self.driver:
                self._init_driver()
            
            # Navigate to the URL
            self.driver.get(url)
            
            # Wait for page to load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Take screenshot
            screenshot_path = self._take_screenshot(url)
            
            if reference_images:
                # Compare with reference images
                return self._compare_with_reference_images(screenshot_path, reference_images)
            else:
                # Fallback to content analysis
                page_source = self.driver.page_source
                return self._analyze_content(page_source, url)
                
        except TimeoutException:
            error_msg = f"Timeout loading page: {url}"
            logger.error(error_msg)
            return Config.STATUS_ERROR, error_msg, screenshot_path
            
        except WebDriverException as e:
            error_msg = f"WebDriver error: {str(e)}"
            logger.error(error_msg)
            return Config.STATUS_ERROR, error_msg, screenshot_path
            
        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            logger.error(error_msg)
            return Config.STATUS_ERROR, error_msg, screenshot_path
    
    def _take_screenshot(self, url: str) -> str:
        """
        Take a screenshot of the current page
        
        Args:
            url: URL being screenshotted (for filename)
        
        Returns:
            Path to the screenshot file
        """
        try:
            # Generate filename from URL
            filename = url.replace('https://', '').replace('http://', '').replace('/', '_')
            filename = f"{filename}_{int(time.time())}.png"
            screenshot_path = os.path.join(Config.SCREENSHOT_DIR, filename)
            
            # Take screenshot
            self.driver.save_screenshot(screenshot_path)
            logger.debug(f"Screenshot saved: {screenshot_path}")
            
            return screenshot_path
            
        except Exception as e:
            logger.error(f"Failed to take screenshot: {e}")
            return None
    
    def _compare_with_reference_images(self, screenshot_path: str, reference_images: dict) -> Tuple[str, str, str]:
        """
        Compare screenshot with reference images to determine status
        
        Args:
            screenshot_path: Path to the current screenshot
            reference_images: Dictionary with reference image paths
        
        Returns:
            Tuple of (status, error_message, screenshot_path)
        """
        try:
            if not screenshot_path or not os.path.exists(screenshot_path):
                return Config.STATUS_ERROR, "Screenshot not available", screenshot_path
            
            # Load current screenshot
            current_img = cv2.imread(screenshot_path)
            if current_img is None:
                return Config.STATUS_ERROR, "Failed to load screenshot", screenshot_path
            
            # Compare with reference images
            best_match = 0
            best_status = Config.STATUS_ERROR
            
            for status, ref_path in reference_images.items():
                if os.path.exists(ref_path):
                    similarity = self._calculate_image_similarity(current_img, ref_path)
                    logger.debug(f"Similarity with {status} reference: {similarity}")
                    
                    if similarity > best_match:
                        best_match = similarity
                        best_status = status
            
            # Determine final status based on similarity threshold
            if best_match >= Config.IMAGE_SIMILARITY_THRESHOLD:
                return best_status, "", screenshot_path
            else:
                # If no good match, try content analysis as fallback
                return self._analyze_content_from_screenshot(screenshot_path)
                
        except Exception as e:
            logger.error(f"Error comparing with reference images: {e}")
            return Config.STATUS_ERROR, str(e), screenshot_path
    
    def _calculate_image_similarity(self, img1: np.ndarray, ref_path: str) -> float:
        """
        Calculate similarity between two images using template matching
        
        Args:
            img1: Current image as numpy array
            ref_path: Path to reference image
        
        Returns:
            Similarity score between 0 and 1
        """
        try:
            # Load reference image
            ref_img = cv2.imread(ref_path)
            if ref_img is None:
                return 0.0
            
            # Resize images to same size for comparison
            height = min(img1.shape[0], ref_img.shape[0])
            width = min(img1.shape[1], ref_img.shape[1])
            
            img1_resized = cv2.resize(img1, (width, height))
            ref_img_resized = cv2.resize(ref_img, (width, height))
            
            # Convert to grayscale
            gray1 = cv2.cvtColor(img1_resized, cv2.COLOR_BGR2GRAY)
            gray2 = cv2.cvtColor(ref_img_resized, cv2.COLOR_BGR2GRAY)
            
            # Calculate structural similarity
            from skimage.metrics import structural_similarity as ssim
            similarity = ssim(gray1, gray2)
            
            return max(0.0, similarity)  # Ensure non-negative
            
        except Exception as e:
            logger.error(f"Error calculating image similarity: {e}")
            return 0.0
    
    def _analyze_content(self, content: str, url: str) -> Tuple[str, str, Optional[str]]:
        """
        Analyze page content to determine offer status
        
        Args:
            content: HTML content of the page
            url: URL being analyzed
        
        Returns:
            Tuple of (status, error_message, screenshot_path)
        """
        try:
            soup = BeautifulSoup(content, 'html.parser')
            
            # Common indicators for sold/unavailable offers
            sold_indicators = [
                'sold', 'unavailable', 'not available', 'out of stock',
                'no longer available', 'item not found', 'expired',
                'removed', 'deleted', 'discontinued'
            ]
            
            # Common indicators for active offers
            active_indicators = [
                'available', 'in stock', 'for sale', 'buy now',
                'add to cart', 'purchase', 'order now'
            ]
            
            # Get text content
            text_content = soup.get_text().lower()
            
            # Check for sold indicators
            sold_score = sum(1 for indicator in sold_indicators if indicator in text_content)
            active_score = sum(1 for indicator in active_indicators if indicator in text_content)
            
            # Check for common error patterns
            if any(error in text_content for error in ['404', 'not found', 'page not found', 'error']):
                return Config.STATUS_ERROR, "Page not found or error", None
            
            # Determine status based on scores
            if sold_score > active_score and sold_score > 0:
                return Config.STATUS_SOLD, "", None
            elif active_score > 0:
                return Config.STATUS_ACTIVE, "", None
            else:
                # Default to active if no clear indicators
                return Config.STATUS_ACTIVE, "", None
                
        except Exception as e:
            logger.error(f"Error analyzing content: {e}")
            return Config.STATUS_ERROR, str(e), None
    
    def _analyze_content_from_screenshot(self, screenshot_path: str) -> Tuple[str, str, str]:
        """
        Analyze content from screenshot using OCR (if available) or basic analysis
        
        Args:
            screenshot_path: Path to screenshot
        
        Returns:
            Tuple of (status, error_message, screenshot_path)
        """
        try:
            # For now, return active as default
            # In a more advanced implementation, you could use OCR here
            return Config.STATUS_ACTIVE, "", screenshot_path
            
        except Exception as e:
            logger.error(f"Error analyzing screenshot content: {e}")
            return Config.STATUS_ERROR, str(e), screenshot_path
    
    def cleanup(self):
        """Clean up resources"""
        self._cleanup_driver()
        self.session.close()
        logger.info("WebScraper cleanup completed")
