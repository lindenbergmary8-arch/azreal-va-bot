# Telegram Applicant Bot

A production-ready Telegram bot that conducts automated interviews with applicants, scores their responses, and stores all data in Google Sheets. Features role-based access control with super admin and admin roles for reviewing submissions.

## Features

- ✅ Sequential interview flow with multiple question types (text, file, button)
- ✅ Automatic application scoring with detailed reasons
- ✅ Google Sheets integration for data storage
- ✅ Role-based access control (Super Admin, Admin, Applicant)
- ✅ File upload support (CV, documents, images)
- ✅ Interactive inline buttons for quick responses
- ✅ Admin dashboard for managing users and viewing data
- ✅ Production-safe error handling and logging

## Project Structure

```
telegram-applicant-bot/
├── bot.py                          # Main entry point
├── handlers/
│   ├── applicant_handlers.py      # Interview flow handlers
│   └── admin_handlers.py           # Admin management handlers
├── utils/
│   ├── admin.py                    # Admin role management
│   ├── scoring.py                  # Application scoring logic
│   └── sheets.py                   # Google Sheets integration
├── data/
│   ├── config.json                 # Bot configuration
│   └── admins.json                 # Admin user IDs
├── credentials.json                # Google Sheets API credentials
├── requirements.txt                # Python dependencies
└── README.md                       # This file
```

## Setup Instructions

### 1. Prerequisites

- Python 3.8 or higher
- A Telegram account
- A Google Cloud account

### 2. Create a Telegram Bot

1. Open Telegram and search for `@BotFather`
2. Send `/newbot` and follow the instructions
3. Save the bot token (looks like `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)

### 3. Set Up Google Sheets API

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the Google Sheets API:
   - Go to "APIs & Services" > "Library"
   - Search for "Google Sheets API"
   - Click "Enable"
4. Create service account credentials:
   - Go to "APIs & Services" > "Credentials"
   - Click "Create Credentials" > "Service Account"
   - Fill in the details and click "Create"
   - Skip optional steps and click "Done"
5. Download the credentials:
   - Click on the created service account
   - Go to "Keys" tab
   - Click "Add Key" > "Create new key"
   - Choose "JSON" format
   - Save the downloaded file as `credentials.json` in the project root

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure the Bot

#### Edit `data/config.json`:

```json
{
  "telegram_bot_token": "YOUR_BOT_TOKEN_HERE",
  "google_sheet_name": "Applicant Data",
  "interview_questions": [
    {
      "id": 1,
      "text": "What is your full name?",
      "type": "text",
      "required": true
    },
    {
      "id": 2,
      "text": "Please upload your CV/Resume",
      "type": "file",
      "required": true
    },
    {
      "id": 3,
      "text": "Are you available for full-time work?",
      "type": "button",
      "options": ["Yes", "No"],
      "required": true
    }
  ]
}
```

**Question Types:**
- `text`: Free-form text response
- `file`: File upload (CV, documents, images)
- `button`: Multiple choice with inline buttons

#### Edit `data/admins.json`:

Replace the placeholder IDs with your Telegram user ID:

```json
{
  "super_admins": [YOUR_TELEGRAM_USER_ID],
  "admins": []
}
```

**How to find your Telegram User ID:**
1. Message `@userinfobot` on Telegram
2. It will reply with your user ID

### 6. Run the Bot

```bash
python bot.py
```

You should see:
```
✓ Configuration loaded successfully
✓ Google Sheets client initialized successfully
✓ All handlers registered
✓ Bot commands menu configured
🤖 Bot is starting...
Press Ctrl+C to stop
```

## Usage

### For Applicants

1. Start a chat with your bot on Telegram
2. Send `/start` to begin the application
3. Answer each question in sequence
4. Upload files when requested
5. Click buttons for multiple-choice questions
6. Receive confirmation when complete

### For Admins

**Available Commands:**

- `/help` - Show available commands
- `/admin` - Open admin dashboard
- `/viewsheet` - Get Google Sheets link to view applicant data
- `/listadmins` - List all admin users

### For Super Admins

All admin commands plus:

- `/addadmin <user_id> <role>` - Add new admin
  - Example: `/addadmin 123456789 admin`
  - Roles: `admin` or `super_admin`
- `/removeadmin <user_id>` - Remove admin access
  - Example: `/removeadmin 123456789`

## Google Sheets Structure

The bot automatically creates a Google Sheet with the following columns:

| Timestamp | User ID | Username | Q1: ... | Q2: ... | ... | CV/Files | Final Score | Score Reason |
|-----------|---------|----------|---------|---------|-----|----------|-------------|--------------|

- **Only final score and reason** are stored (no per-question scoring)
- **Files are stored as Telegram download links**
- **Sheet is automatically shared** with read-only access

## Scoring Logic

Applications are scored on a 0-10 scale based on:

- **Completeness (40%)**: All required questions answered
- **Quality (40%)**: Response length and detail
- **CV Presence (20%)**: CV/resume uploaded

Each application receives:
- A numerical score (0-10)
- A detailed reason explaining the score

## Troubleshooting

### Bot doesn't respond

- Check that the bot token in `config.json` is correct
- Ensure the bot is running (`python bot.py`)
- Check the console for error messages

### Google Sheets errors

- Verify `credentials.json` is in the project root
- Ensure Google Sheets API is enabled in Google Cloud Console
- Check that the service account has necessary permissions

### Admin commands not working

- Verify your user ID is in `data/admins.json`
- Check that you're using the correct user ID (message `@userinfobot`)
- Ensure you have the correct role (super_admin for management commands)

### File uploads failing

- Check file size (Telegram has limits)
- Ensure supported file types (PDF, DOC, DOCX, JPG, PNG)
- Verify bot has necessary permissions

## Development

### Running Tests

```bash
pytest
```

### Adding New Questions

Edit `data/config.json` and add questions to the `interview_questions` array:

```json
{
  "id": 6,
  "text": "Your question here?",
  "type": "text",
  "required": true
}
```

### Customizing Scoring

Edit `utils/scoring.py` to modify the scoring algorithm.

## Security Notes

- Keep `credentials.json` secure and never commit it to version control
- Keep your bot token secret
- Regularly review admin access
- Monitor the Google Sheet for unauthorized access

## License

This project is owned by Azrael MGMT and managed by Kingzedox.

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review the console logs for error messages
3. Ensure all configuration files are properly set up
4. Hit me up on telegram, @kingzedox
