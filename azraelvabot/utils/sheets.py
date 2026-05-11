# Google Sheets integration for Azrael MGMT
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import time
from typing import Dict
from datetime import datetime, timedelta
import os
import json

CREDENTIALS_FILE = "credentials.json"
_sheets_client = None
_current_sheet_url = None
_worksheet = None

def initialize_sheets() -> gspread.Client:
    """Initialize Google Sheets client with credentials."""
    global _sheets_client
    
    if _sheets_client is not None:
        return _sheets_client
    
    try:
        if not os.path.exists(CREDENTIALS_FILE):
            raise FileNotFoundError(
                f"Google Sheets credentials file not found: {CREDENTIALS_FILE}\n"
                "Please download your service account credentials from Google Cloud Console."
            )
        
        scope = [
            'https://spreadsheets.google.com/feeds',
            'https://www.googleapis.com/auth/drive'
        ]
        
        creds = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE, scope)
        _sheets_client = gspread.authorize(creds)
        
        print("✓ Google Sheets client initialized successfully")
        return _sheets_client
    
    except FileNotFoundError as e:
        print(f"ERROR: {e}")
        raise
    except Exception as e:
        print(f"ERROR initializing Google Sheets: {e}")
        raise

def get_worksheet() -> gspread.Worksheet:
    """Get or create the worksheet for applicant data."""
    global _current_sheet_url, _worksheet
    
    try:
        client = initialize_sheets()
        
        # Load config to get sheet ID
        with open("data/config.json", 'r') as f:
            config = json.load(f)
        
        sheet_id = config.get("google_sheet_id")
        
        if not sheet_id or sheet_id == "YOUR_GOOGLE_SHEET_ID_HERE":
            raise ValueError(
                "Please set your Google Sheet ID in data/config.json\n"
                "Create a new Google Sheet and copy its ID from the URL:\n"
                "https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID_HERE/edit"
            )
        
        # Open spreadsheet by ID
        spreadsheet = client.open_by_key(sheet_id)
        worksheet = spreadsheet.sheet1
        _current_sheet_url = spreadsheet.url
        _worksheet = worksheet
        
        # Setup headers if needed
        setup_sheet_headers(worksheet)
        
        print(f"✓ Connected to Google Sheet: {spreadsheet.title}")
        return worksheet
    
    except Exception as e:
        print(f"ERROR accessing Google Sheet: {e}")
        raise

def get_sheet_url() -> str:
    """Return the shareable URL for the Google Sheets document."""
    try:
        # Load config to get sheet ID
        with open("data/config.json", 'r') as f:
            config = json.load(f)
        
        sheet_id = config.get("google_sheet_id")
        
        if not sheet_id or sheet_id == "YOUR_GOOGLE_SHEET_ID_HERE":
            return "Sheet not initialized"
        
        # Construct URL directly from sheet ID
        return f"https://docs.google.com/spreadsheets/d/{sheet_id}/edit"
    
    except Exception as e:
        print(f"ERROR getting sheet URL: {e}")
        return "Sheet not initialized"

def setup_sheet_headers(worksheet: gspread.Worksheet) -> None:
    """Initialize worksheet with appropriate column headers."""
    try:
        # Check if headers already exist
        existing_headers = worksheet.row_values(1)
        if existing_headers and len(existing_headers) > 0:
            print("✓ Sheet headers already exist")
            return
        
        # Build headers
        headers = [
            "Timestamp",
            "User ID",
            "Username",
            "Selected Job",
            "Full Name",
            "Email",
            "Country/Timezone",
            "Role",
            "Years Experience",
            "Portfolio/CV",
            "Zoom Availability",
            "Proof of Work",
            "Weekly Hours",
            "References",
            "Detailed Experience",
            "Growth Question",
            "AI Score (0-100)",
            "AI Analysis",
            "Recommendation"
        ]
        
        # Write headers
        worksheet.update('A1', [headers])
        
        # Format header row (bold, background color)
        worksheet.format('A1:S1', {
            "backgroundColor": {"red": 0.2, "green": 0.2, "blue": 0.2},
            "textFormat": {"bold": True, "foregroundColor": {"red": 1, "green": 1, "blue": 1}},
            "horizontalAlignment": "CENTER"
        })
        
        print(f"✓ Sheet headers initialized ({len(headers)} columns)")
    
    except Exception as e:
        print(f"ERROR setting up headers: {e}")
        raise

def retry_with_backoff(func, max_attempts=3, base_delay=1):
    """Retry function with exponential backoff."""
    for attempt in range(max_attempts):
        try:
            return func()
        except Exception as e:
            if attempt == max_attempts - 1:
                raise
            delay = base_delay * (2 ** attempt)
            print(f"Retry attempt {attempt + 1}/{max_attempts} after {delay}s delay...")
            time.sleep(delay)

def write_applicant_data(applicant_data: Dict) -> bool:
    """
    Write applicant data to Google Sheets.
    Returns True if successful, False otherwise.
    """
    try:
        worksheet = get_worksheet()
        
        responses = applicant_data.get("responses", {})
        files = applicant_data.get("files", {})
        
        # Build row data
        row = [
            applicant_data.get("timestamp", ""),
            str(applicant_data.get("user_id", "")),
            applicant_data.get("username", ""),
            applicant_data.get("selected_job", ""),
            responses.get("full_name", ""),
            responses.get("email", ""),
            responses.get("country_timezone", ""),
            responses.get("role", ""),
            responses.get("years_experience", ""),
            responses.get("portfolio_cv", ""),
            responses.get("zoom_availability", ""),
            responses.get("proof_work", ""),
            responses.get("weekly_hours", ""),
            responses.get("references", ""),
            responses.get("detailed_experience", ""),
            responses.get("growth_question", ""),
            str(applicant_data.get("ai_score", "")),
            applicant_data.get("ai_analysis", ""),
            applicant_data.get("recommendation", "")
        ]
        
        # Write with retry logic
        def write_row():
            worksheet.append_row(row)
        
        retry_with_backoff(write_row)
        
        print(f"✓ Applicant data written to sheet (User ID: {applicant_data.get('user_id')})")
        return True
    
    except Exception as e:
        print(f"ERROR writing applicant data: {e}")
        return False

def get_daily_report() -> str:
    """Generate daily report of applications."""
    try:
        worksheet = get_worksheet()
        all_data = worksheet.get_all_records()
        
        # Filter today's applications
        today = datetime.now().date()
        today_apps = []
        
        for row in all_data:
            try:
                # Try both "Timestamp" and "TIMESTAMP" (case-insensitive)
                timestamp_str = row.get("Timestamp") or row.get("TIMESTAMP") or row.get("timestamp") or ""
                if timestamp_str:
                    timestamp = datetime.fromisoformat(timestamp_str).date()
                    if timestamp == today:
                        today_apps.append(row)
            except:
                continue
        
        report = f"📊 *Daily Report - {today.strftime('%B %d, %Y')}*\n\n"
        report += f"Total applications today: {len(today_apps)}\n\n"
        
        if today_apps:
            report += "*Recent Applications:*\n"
            for app in today_apps[-5:]:  # Last 5
                # Handle case-insensitive column names
                full_name = app.get('Full Name') or app.get('FULL NAME') or 'Unknown'
                selected_job = app.get('Selected Job') or app.get('SELECTED JOB') or 'Unknown'
                # Try AI Score first, then fall back to old column names
                score = app.get('AI Score (0-100)') or app.get('AI SCORE (0-100)') or app.get('Final Score (0-110)') or app.get('BASE SCORE') or 'N/A'
                report += f"• {full_name} - {selected_job} (AI Score: {score})\n"
        else:
            report += "No applications received today."
        
        return report
    
    except Exception as e:
        return f"Error generating daily report: {str(e)}"

def get_weekly_report() -> str:
    """Generate weekly report of applications."""
    try:
        worksheet = get_worksheet()
        all_data = worksheet.get_all_records()
        
        # Filter this week's applications
        today = datetime.now().date()
        week_start = today - timedelta(days=today.weekday())
        week_apps = []
        
        for row in all_data:
            try:
                # Try both "Timestamp" and "TIMESTAMP" (case-insensitive)
                timestamp_str = row.get("Timestamp") or row.get("TIMESTAMP") or row.get("timestamp") or ""
                if timestamp_str:
                    timestamp = datetime.fromisoformat(timestamp_str).date()
                    if timestamp >= week_start:
                        week_apps.append(row)
            except:
                continue
        
        report = f"📊 *Weekly Report - Week of {week_start.strftime('%B %d, %Y')}*\n\n"
        report += f"Total applications this week: {len(week_apps)}\n\n"
        
        if week_apps:
            # Count by job
            job_counts = {}
            for app in week_apps:
                # Handle case-insensitive column names
                job = app.get('Selected Job') or app.get('SELECTED JOB') or 'Unknown'
                job_counts[job] = job_counts.get(job, 0) + 1
            
            report += "*Applications by Job:*\n"
            for job, count in job_counts.items():
                report += f"• {job}: {count}\n"
            
            # Average score
            scores = []
            for app in week_apps:
                # Handle case-insensitive column names - AI Score (0-100)
                score_val = app.get('AI Score (0-100)') or app.get('AI SCORE (0-100)') or app.get('Final Score (0-110)') or app.get('BASE SCORE') or ''
                if score_val:
                    try:
                        scores.append(float(score_val))
                    except:
                        pass
            
            if scores:
                avg_score = sum(scores) / len(scores)
                report += f"\n*Average AI Score:* {avg_score:.1f}/100\n"
        else:
            report += "No applications received this week."
        
        return report
    
    except Exception as e:
        return f"Error generating weekly report: {str(e)}"
