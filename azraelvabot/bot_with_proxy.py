# Azrael MGMT Telegram Bot - With Proxy Support
import json
import logging
import os
from telegram import Update, BotCommand
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters
)
from telegram.request import HTTPXRequest

# Import handlers
from handlers.applicant_handlers import get_applicant_conversation_handler
from handlers.admin_handlers import (
    help_command,
    admin_dashboard,
    handle_admin_callback,
    get_add_job_conversation_handler,
    remove_job_command,
    set_requirements_command,
    set_price_command,
    handle_requirements_input,
    daily_report_command,
    weekly_report_command,
    add_admin_command,
    remove_admin_command,
    list_admins_command,
    reply_to_applicant_command,
    view_applicant_command,
    view_sheet_command,
    view_jobs_command,
    unknown_command
)

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def load_config() -> dict:
    """Load configuration from config.json."""
    config_file = "data/config.json"
    
    try:
        if not os.path.exists(config_file):
            raise FileNotFoundError(
                f"Configuration file not found: {config_file}\n"
                "Please create data/config.json with your bot token and settings."
            )
        
        with open(config_file, 'r') as f:
            config = json.load(f)
        
        # Validate required fields
        required_fields = ["telegram_bot_token", "google_sheet_id", "available_jobs"]
        for field in required_fields:
            if field not in config:
                raise ValueError(f"Missing required field in config.json: {field}")
        
        if config["telegram_bot_token"] == "YOUR_BOT_TOKEN_HERE":
            raise ValueError(
                "Please set your Telegram bot token in data/config.json\n"
                "Get your token from @BotFather on Telegram"
            )
        
        logger.info("✓ Configuration loaded successfully")
        return config
    
    except FileNotFoundError as e:
        logger.error(f"ERROR: {e}")
        raise
    except json.JSONDecodeError as e:
        logger.error(f"ERROR: Invalid JSON in {config_file}: {e}")
        raise
    except Exception as e:
        logger.error(f"ERROR loading configuration: {e}")
        raise

def setup_handlers(application: Application) -> None:
    """Register all handlers with the application."""
    
    # Add ConversationHandler for applicant flow (must be first)
    application.add_handler(get_applicant_conversation_handler())
    
    # Add ConversationHandler for add job flow
    application.add_handler(get_add_job_conversation_handler())
    
    # Admin command handlers (work regardless of conversation state)
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("admin", admin_dashboard))
    application.add_handler(CallbackQueryHandler(handle_admin_callback, pattern="^admin:"))
    application.add_handler(CommandHandler("removejob", remove_job_command))
    application.add_handler(CommandHandler("setrequirements", set_requirements_command))
    application.add_handler(CommandHandler("setprice", set_price_command))
    application.add_handler(CommandHandler("viewjobs", view_jobs_command))
    application.add_handler(CommandHandler("dailyreport", daily_report_command))
    application.add_handler(CommandHandler("weeklyreport", weekly_report_command))
    application.add_handler(CommandHandler("addadmin", add_admin_command))
    application.add_handler(CommandHandler("removeadmin", remove_admin_command))
    application.add_handler(CommandHandler("admins", list_admins_command))
    application.add_handler(CommandHandler("reply", reply_to_applicant_command))
    application.add_handler(CommandHandler("view", view_applicant_command))
    application.add_handler(CommandHandler("viewsheet", view_sheet_command))
    
    # Message handler for requirements input (must be before unknown command handler)
    application.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        handle_requirements_input
    ))
    
    # Unknown command handler (must be last)
    application.add_handler(MessageHandler(filters.COMMAND, unknown_command))
    
    logger.info("✓ All handlers registered")

async def post_init(application: Application) -> None:
    """Set up bot commands menu."""
    commands = [
        BotCommand("start", "Begin application process"),
        BotCommand("cancel", "Cancel current application"),
        BotCommand("help", "Show available commands"),
        BotCommand("admin", "Open admin dashboard"),
        BotCommand("addjob", "Add a new job position"),
        BotCommand("removejob", "Remove a job position"),
        BotCommand("setprice", "Edit job payment"),
        BotCommand("setrequirements", "Edit job requirements"),
        BotCommand("viewjobs", "View all jobs"),
        BotCommand("dailyreport", "Generate daily report"),
        BotCommand("weeklyreport", "Generate weekly report"),
        BotCommand("viewsheet", "Get Google Sheets link"),
        BotCommand("admins", "List all admins"),
        BotCommand("reply", "Reply to an applicant"),
        BotCommand("addadmin", "Add new admin (super admin only)"),
        BotCommand("removeadmin", "Remove admin (super admin only)"),
    ]
    await application.bot.set_my_commands(commands)
    logger.info("✓ Bot commands menu configured")

async def error_handler(update: Update, context) -> None:
    """Handle errors."""
    logger.error(f"Update {update} caused error: {context.error}")
    
    if update and update.effective_message:
        await update.effective_message.reply_text(
            "⚠️ An error occurred while processing your request. "
            "Please try again or contact the administrator."
        )

def main() -> None:
    """Initialize and run the bot."""
    try:
        # Load configuration
        config = load_config()
        
        # Initialize Google Sheets (will be created on first use)
        from utils.sheets import initialize_sheets
        try:
            initialize_sheets()
        except Exception as e:
            logger.warning(f"Google Sheets initialization skipped: {e}")
            logger.warning("Sheet will be accessed when first applicant completes interview")
        
        # PROXY CONFIGURATION
        # Uncomment and configure if you need to use a proxy
        proxy_url = None  # Example: "http://proxy.example.com:8080"
        # proxy_url = "socks5://127.0.0.1:1080"  # For SOCKS5 proxy
        
        # Create custom request with proxy if needed
        if proxy_url:
            logger.info(f"Using proxy: {proxy_url}")
            request = HTTPXRequest(
                proxy_url=proxy_url,
                connection_pool_size=8,
                connect_timeout=30.0,
                read_timeout=30.0,
            )
            application = (
                Application.builder()
                .token(config["telegram_bot_token"])
                .post_init(post_init)
                .request(request)
                .build()
            )
        else:
            # No proxy - normal connection
            application = (
                Application.builder()
                .token(config["telegram_bot_token"])
                .post_init(post_init)
                .build()
            )
        
        # Register handlers
        setup_handlers(application)
        
        # Register error handler
        application.add_error_handler(error_handler)
        
        # Start bot
        logger.info("🤖 Azrael MGMT Bot is starting...")
        logger.info("Press Ctrl+C to stop")
        
        application.run_polling(allowed_updates=Update.ALL_TYPES)
    
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"FATAL ERROR: {e}")
        raise

if __name__ == "__main__":
    main()
