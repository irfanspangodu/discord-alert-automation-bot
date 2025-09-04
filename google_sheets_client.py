"""
Google Sheets API integration for Discord Alert Automation Bot
"""
import logging
from typing import List, Dict, Optional, Tuple
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import time
from config import Config

logger = logging.getLogger(__name__)

class GoogleSheetsClient:
    """Client for interacting with Google Sheets API"""
    
    def __init__(self):
        """Initialize Google Sheets client"""
        self.service = None
        self.sheet_id = Config.GOOGLE_SHEET_ID
        self.range_name = Config.GOOGLE_SHEET_RANGE
        self._authenticate()
    
    def _authenticate(self):
        """Authenticate with Google Sheets API"""
        try:
            # Define the scopes
            scopes = ['https://www.googleapis.com/auth/spreadsheets']
            
            # Load credentials from file
            credentials = Credentials.from_service_account_file(
                Config.GOOGLE_SHEETS_CREDENTIALS_FILE,
                scopes=scopes
            )
            
            # Build the service
            self.service = build('sheets', 'v4', credentials=credentials)
            logger.info("Successfully authenticated with Google Sheets API")
            
        except Exception as e:
            logger.error(f"Failed to authenticate with Google Sheets API: {e}")
            raise
    
    def get_offers_data(self) -> List[Dict[str, str]]:
        """
        Fetch all offers data from Google Sheet
        
        Returns:
            List of dictionaries containing offer data
        """
        try:
            # Call the Sheets API
            sheet = self.service.spreadsheets()
            result = sheet.values().get(
                spreadsheetId=self.sheet_id,
                range=self.range_name
            ).execute()
            
            values = result.get('values', [])
            
            if not values:
                logger.warning("No data found in the sheet")
                return []
            
            # Convert to list of dictionaries
            offers = []
            headers = ['link', 'status', 'last_checked']
            
            for i, row in enumerate(values):
                # Pad row with empty strings if it's shorter than expected
                padded_row = row + [''] * (len(headers) - len(row))
                
                offer = {
                    'row_number': i + 1,  # 1-indexed row number
                    'link': padded_row[0].strip() if len(padded_row) > 0 else '',
                    'status': padded_row[1].strip() if len(padded_row) > 1 else '',
                    'last_checked': padded_row[2].strip() if len(padded_row) > 2 else ''
                }
                
                # Only include offers with valid links
                if offer['link'] and offer['link'].startswith(('http://', 'https://')):
                    offers.append(offer)
            
            logger.info(f"Successfully fetched {len(offers)} offers from Google Sheet")
            return offers
            
        except HttpError as e:
            logger.error(f"Google Sheets API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error fetching offers data: {e}")
            raise
    
    def update_offer_status(self, row_number: int, status: str, last_checked: str = None) -> bool:
        """
        Update the status and last_checked timestamp for a specific offer
        
        Args:
            row_number: Row number in the sheet (1-indexed)
            status: New status (Active, Sold, Error)
            last_checked: Timestamp when last checked (optional)
        
        Returns:
            True if successful, False otherwise
        """
        try:
            if last_checked is None:
                last_checked = time.strftime('%Y-%m-%d %H:%M:%S')
            
            # Calculate the range for the specific row
            range_name = f"Sheet1!B{row_number}:C{row_number}"
            
            # Prepare the values to update
            values = [[status, last_checked]]
            
            # Update the sheet
            body = {'values': values}
            
            result = self.service.spreadsheets().values().update(
                spreadsheetId=self.sheet_id,
                range=range_name,
                valueInputOption='RAW',
                body=body
            ).execute()
            
            logger.info(f"Successfully updated row {row_number} with status: {status}")
            return True
            
        except HttpError as e:
            logger.error(f"Google Sheets API error updating row {row_number}: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error updating row {row_number}: {e}")
            return False
    
    def batch_update_offers(self, updates: List[Dict[str, str]]) -> bool:
        """
        Batch update multiple offers at once
        
        Args:
            updates: List of dictionaries with 'row_number', 'status', and 'last_checked'
        
        Returns:
            True if all updates successful, False otherwise
        """
        try:
            if not updates:
                return True
            
            # Prepare batch update request
            requests = []
            
            for update in updates:
                row_number = update['row_number']
                status = update['status']
                last_checked = update.get('last_checked', time.strftime('%Y-%m-%d %H:%M:%S'))
                
                # Create update request for this row
                range_name = f"Sheet1!B{row_number}:C{row_number}"
                values = [[status, last_checked]]
                
                requests.append({
                    'range': range_name,
                    'values': values
                })
            
            # Execute batch update
            body = {
                'valueInputOption': 'RAW',
                'data': requests
            }
            
            result = self.service.spreadsheets().values().batchUpdate(
                spreadsheetId=self.sheet_id,
                body=body
            ).execute()
            
            logger.info(f"Successfully batch updated {len(updates)} offers")
            return True
            
        except HttpError as e:
            logger.error(f"Google Sheets API error in batch update: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error in batch update: {e}")
            return False
    
    def test_connection(self) -> bool:
        """
        Test the connection to Google Sheets
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            # Try to get a small range to test connection
            result = self.service.spreadsheets().values().get(
                spreadsheetId=self.sheet_id,
                range='Sheet1!A1:C1'
            ).execute()
            
            logger.info("Google Sheets connection test successful")
            return True
            
        except Exception as e:
            logger.error(f"Google Sheets connection test failed: {e}")
            return False
