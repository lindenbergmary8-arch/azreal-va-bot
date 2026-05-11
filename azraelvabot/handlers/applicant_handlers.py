# Applicant handlers for Azrael MGMT bot
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters
)
from datetime import datetime
import json
from utils.scoring import score_application
from utils.ai_scoring import ai_analyze_application, calculate_hybrid_score, get_ai_recommendation, combine_reviews
from utils.sheets import write_applicant_data

# Conversation states
(SELECTING_JOB, FULL_NAME, EMAIL, COUNTRY_TIMEZONE, ROLE, 
 YEARS_EXPERIENCE, PORTFOLIO_CV, ZOOM_AVAILABILITY, PROOF_WORK,
 WEEKLY_HOURS, REFERENCES, DETAILED_EXPERIENCE, GROWTH_QUESTION) = range(13)

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle /start command - show welcome message with job selection button."""
    welcome_message = (
        "Welcome to Azrael MGMT!\n\n"
        "We're excited that you want to apply. To get started:\n\n"
        "1️⃣ Click the button below to see the list of available jobs.\n"
        "2️⃣ Select the job you want to apply for.\n"
        "3️⃣ Answer the questions one by one.\n"
        "4️⃣ Once finished, your application will be reviewed and we'll get back to you shortly after\n\n"
        "Good luck!"
    )
    
    keyboard = [[InlineKeyboardButton("View Available Jobs", callback_data="view_jobs")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(welcome_message, reply_markup=reply_markup)
    return SELECTING_JOB

async def view_jobs(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Show available job positions."""
    query = update.callback_query
    await query.answer()
    
    # Load jobs from config
    with open("data/config.json", 'r') as f:
        config = json.load(f)
    
    jobs = config.get("available_jobs", [])
    
    keyboard = []
    for job in jobs:
        keyboard.append([InlineKeyboardButton(
            job["title"], 
            callback_data=f"job:{job['slug']}"
        )])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        "📋 Available Positions:\n\nPlease select the role you want to apply for:",
        reply_markup=reply_markup
    )
    return SELECTING_JOB

async def select_job(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle job selection and start interview."""
    query = update.callback_query
    await query.answer()
    
    # Extract job slug from callback data
    job_slug = query.data.split(":")[1]
    
    # Load jobs from config
    with open("data/config.json", 'r') as f:
        config = json.load(f)
    
    jobs = config.get("available_jobs", [])
    selected_job = next((job for job in jobs if job["slug"] == job_slug), None)
    
    if not selected_job:
        await query.edit_message_text("Error: Job not found. Please try again with /start")
        return ConversationHandler.END
    
    # Initialize user data
    context.user_data["selected_job"] = selected_job["title"]
    context.user_data["selected_job_slug"] = selected_job["slug"]
    context.user_data["responses"] = {}
    context.user_data["files"] = {}
    
    # Build requirements message
    requirements_text = f"✅ You selected: *{selected_job['title']}*\n\n"
    requirements_text += f"_{selected_job['description']}_\n\n"
    
    # Show price if available
    if 'price' in selected_job and selected_job['price']:
        requirements_text += f"💰 *Payment:* {selected_job['price']}\n\n"
    
    requirements_text += "*Job Requirements:*\n"
    
    for req in selected_job.get('requirements', []):
        requirements_text += f"• {req}\n"
    
    requirements_text += "\n📝 Great! Let's begin the interview.\n\n"
    requirements_text += "*Question 1/12:*\nWhat is your full name?"
    
    await query.edit_message_text(
        requirements_text,
        parse_mode='Markdown'
    )
    
    return FULL_NAME

async def handle_full_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle full name response."""
    context.user_data["responses"]["full_name"] = update.message.text
    
    await update.message.reply_text(
        "Question 2/12:\nWhat is your email address?"
    )
    return EMAIL

async def handle_email(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle email response."""
    context.user_data["responses"]["email"] = update.message.text
    
    await update.message.reply_text(
        "Question 3/12:\nWhat is your country and timezone?"
    )
    return COUNTRY_TIMEZONE

async def handle_country_timezone(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle country/timezone response."""
    context.user_data["responses"]["country_timezone"] = update.message.text
    
    # Pre-fill role from job selection
    selected_job = context.user_data.get("selected_job", "Unknown")
    context.user_data["responses"]["role"] = selected_job
    
    await update.message.reply_text(
        f"Question 4/12:\nRole applying for: {selected_job}\n\n"
        f"Question 5/12:\nHow many years of experience do you have in this role?"
    )
    return YEARS_EXPERIENCE

async def handle_years_experience(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle years of experience response."""
    context.user_data["responses"]["years_experience"] = update.message.text
    
    await update.message.reply_text(
        "Question 6/12:\nPlease provide your portfolio link or upload your CV\n\n"
        "You can send a link or upload a file (PDF, DOC, DOCX, etc.)"
    )
    return PORTFOLIO_CV

async def handle_portfolio_cv(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle portfolio/CV response (text link or file)."""
    if update.message.document:
        # Handle file upload
        file = update.message.document
        file_obj = await context.bot.get_file(file.file_id)
        file_link = file_obj.file_path
        context.user_data["responses"]["portfolio_cv"] = f"File: {file_link}"
        context.user_data["files"]["cv"] = file_link
    elif update.message.text:
        # Handle text link
        context.user_data["responses"]["portfolio_cv"] = update.message.text
    else:
        await update.message.reply_text("Please send a link or upload a file.")
        return PORTFOLIO_CV
    
    await update.message.reply_text(
        "Question 7/12:\nWhen are you available for a Zoom call?"
    )
    return ZOOM_AVAILABILITY

async def handle_zoom_availability(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle Zoom availability response."""
    context.user_data["responses"]["zoom_availability"] = update.message.text
    
    await update.message.reply_text(
        "Question 8/12:\nPlease upload proof of your previous work (file or image)"
    )
    return PROOF_WORK

async def handle_proof_work(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle proof of work upload."""
    if update.message.document:
        file = update.message.document
        file_obj = await context.bot.get_file(file.file_id)
        file_link = file_obj.file_path
        context.user_data["responses"]["proof_work"] = f"File: {file_link}"
        if "proof_files" not in context.user_data["files"]:
            context.user_data["files"]["proof_files"] = []
        context.user_data["files"]["proof_files"].append(file_link)
    elif update.message.photo:
        photo = update.message.photo[-1]
        file_obj = await context.bot.get_file(photo.file_id)
        file_link = file_obj.file_path
        context.user_data["responses"]["proof_work"] = f"Image: {file_link}"
        if "proof_files" not in context.user_data["files"]:
            context.user_data["files"]["proof_files"] = []
        context.user_data["files"]["proof_files"].append(file_link)
    else:
        await update.message.reply_text("Please upload a file or image.")
        return PROOF_WORK
    
    await update.message.reply_text(
        "Question 9/12:\nHow many hours per week can you commit?"
    )
    return WEEKLY_HOURS

async def handle_weekly_hours(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle weekly hours commitment response."""
    context.user_data["responses"]["weekly_hours"] = update.message.text
    
    await update.message.reply_text(
        "Question 10/12:\nPlease upload a screenshot of your references (optional)\n\n"
        "You can skip this by typing 'skip'"
    )
    return REFERENCES

async def handle_references(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle references screenshot (optional)."""
    if update.message.text and update.message.text.lower() == "skip":
        context.user_data["responses"]["references"] = "Skipped"
    elif update.message.photo:
        photo = update.message.photo[-1]
        file_obj = await context.bot.get_file(photo.file_id)
        file_link = file_obj.file_path
        context.user_data["responses"]["references"] = f"Image: {file_link}"
        if "reference_files" not in context.user_data["files"]:
            context.user_data["files"]["reference_files"] = []
        context.user_data["files"]["reference_files"].append(file_link)
    elif update.message.document:
        file = update.message.document
        file_obj = await context.bot.get_file(file.file_id)
        file_link = file_obj.file_path
        context.user_data["responses"]["references"] = f"File: {file_link}"
        if "reference_files" not in context.user_data["files"]:
            context.user_data["files"]["reference_files"] = []
        context.user_data["files"]["reference_files"].append(file_link)
    else:
        await update.message.reply_text("Please upload an image/file or type 'skip'")
        return REFERENCES
    
    await update.message.reply_text(
        "Question 11/12:\nHow many years of direct, active experience do you have performing this role end-to-end?"
    )
    return DETAILED_EXPERIENCE

async def handle_detailed_experience(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle detailed experience question."""
    context.user_data["responses"]["detailed_experience"] = update.message.text
    
    await update.message.reply_text(
        "Question 12/12:\nAt what point did growth start to slow or break, what metric showed it first, and what did you change to stabilize it?"
    )
    return GROWTH_QUESTION

async def handle_growth_question(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle final growth question and complete interview."""
    context.user_data["responses"]["growth_question"] = update.message.text
    
    # Complete the interview
    await complete_interview(update, context)
    return ConversationHandler.END

async def complete_interview(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Finalize interview and save to Google Sheets."""
    user = update.effective_user
    
    # Send immediate confirmation to applicant
    await update.message.reply_text(
        "✅ Thank you for completing your application!\n\n"
        "Your responses have been submitted successfully.\n"
        "We will review your application and get back to you shortly.\n\n"
        "Good luck! 🍀"
    )
    
    # Get job requirements
    job_slug = context.user_data.get("selected_job_slug", "")
    job_requirements = []
    
    try:
        with open("data/config.json", 'r') as f:
            config = json.load(f)
        jobs = config.get("available_jobs", [])
        selected_job = next((job for job in jobs if job["slug"] == job_slug), None)
        if selected_job:
            job_requirements = selected_job.get("requirements", [])
    except:
        pass
    
    # Prepare applicant data
    applicant_data = {
        "user_id": user.id,
        "username": user.username or user.first_name,
        "timestamp": datetime.now().isoformat(),
        "selected_job": context.user_data.get("selected_job", "Unknown"),
        "responses": context.user_data.get("responses", {}),
        "files": context.user_data.get("files", {})
    }
    
    # Calculate base score
    base_score, base_reason = score_application(
        applicant_data["responses"], 
        applicant_data["files"],
        job_requirements
    )
    
    # Get AI analysis (runs in background, applicant doesn't see this)
    ai_analysis, ai_score = ai_analyze_application(
        applicant_data["responses"],
        applicant_data["files"],
        job_requirements
    )
    
    # Get recommendation based on AI score
    recommendation = get_ai_recommendation(ai_score)
    
    # Store all data
    applicant_data["ai_score"] = ai_score
    applicant_data["ai_analysis"] = ai_analysis
    applicant_data["recommendation"] = recommendation
    
    # Save to Google Sheets
    try:
        success = write_applicant_data(applicant_data)
        
        if not success:
            # Log error but don't notify applicant (they already got confirmation)
            print(f"ERROR: Failed to write applicant data for user {user.id}")
    except Exception as e:
        print(f"ERROR in complete_interview: {e}")
        # Don't notify applicant - they already got confirmation

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancel the conversation."""
    await update.message.reply_text(
        "Application cancelled. You can start again anytime with /start"
    )
    return ConversationHandler.END

# Create the conversation handler
def get_applicant_conversation_handler():
    """Return the ConversationHandler for applicant flow."""
    return ConversationHandler(
        entry_points=[CommandHandler("start", start_command)],
        states={
            SELECTING_JOB: [
                CallbackQueryHandler(view_jobs, pattern="^view_jobs$"),
                CallbackQueryHandler(select_job, pattern="^job:"),
            ],
            FULL_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_full_name)],
            EMAIL: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_email)],
            COUNTRY_TIMEZONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_country_timezone)],
            YEARS_EXPERIENCE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_years_experience)],
            PORTFOLIO_CV: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_portfolio_cv),
                MessageHandler(filters.Document.ALL, handle_portfolio_cv),
            ],
            ZOOM_AVAILABILITY: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_zoom_availability)],
            PROOF_WORK: [
                MessageHandler(filters.Document.ALL | filters.PHOTO, handle_proof_work),
            ],
            WEEKLY_HOURS: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_weekly_hours)],
            REFERENCES: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_references),
                MessageHandler(filters.PHOTO | filters.Document.ALL, handle_references),
            ],
            DETAILED_EXPERIENCE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_detailed_experience)],
            GROWTH_QUESTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_growth_question)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True,
    )
