# Admin handlers for Azrael MGMT bot
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
from utils.admin import is_admin, is_super_admin, add_admin, remove_admin, get_all_admins
from utils.sheets import get_sheet_url, get_daily_report, get_weekly_report
import json
import re

# Conversation states for add job flow
ADD_JOB_TITLE, ADD_JOB_DESCRIPTION, ADD_JOB_PRICE, ADD_JOB_REQUIREMENTS = range(4)

def generate_slug(title: str) -> str:
    """Generate a URL-friendly slug from job title."""
    slug = title.lower().replace(' ', '-').replace('_', '-')
    slug = re.sub(r'[^a-z0-9-]', '', slug)
    slug = re.sub(r'-+', '-', slug).strip('-')
    return slug

async def add_job_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Start interactive job creation flow (admin only)."""
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text("❌ You don't have permission to use this command.")
        return ConversationHandler.END
    
    # Initialize job data storage
    context.user_data['new_job'] = {}
    
    await update.message.reply_text(
        "📝 *Let's add a new job!*\n\n"
        "I'll ask you a few questions to set up the job.\n\n"
        "*Question 1/4:*\n"
        "What is the job title?\n\n"
        "_Example: TikTok VA, Discord Moderator, etc._\n\n"
        "Send /cancel to abort.",
        parse_mode='Markdown'
    )
    
    return ADD_JOB_TITLE

async def handle_job_title(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle job title input."""
    job_title = update.message.text.strip()
    
    if not job_title:
        await update.message.reply_text("❌ Job title cannot be empty. Please enter a job title:")
        return ADD_JOB_TITLE
    
    # Auto-generate slug from title
    slug = generate_slug(job_title)
    
    # Check if job with this slug already exists
    try:
        with open("data/config.json", 'r') as f:
            config = json.load(f)
        
        if any(job["slug"] == slug for job in config.get("available_jobs", [])):
            await update.message.reply_text(
                f"❌ A job with similar title already exists (slug: `{slug}`).\n\n"
                f"Please use a different title or edit the existing job with:\n"
                f"• `/setprice {slug} <price>`\n"
                f"• `/setrequirements {slug}`",
                parse_mode='Markdown'
            )
            context.user_data.pop('new_job', None)
            return ConversationHandler.END
    except:
        pass
    
    context.user_data['new_job']['title'] = job_title
    context.user_data['new_job']['slug'] = slug
    
    default_description = f"{job_title} position at Azrael MGMT"
    
    await update.message.reply_text(
        f"✅ Job Title: *{job_title}*\n\n"
        f"*Question 2/4:*\n"
        f"What is the job description?\n\n"
        f"_Default: \"{default_description}\"_\n\n"
        f"Type your own description or send 'skip' to use the default.\n\n"
        f"Send /cancel to abort.",
        parse_mode='Markdown'
    )
    
    return ADD_JOB_DESCRIPTION

async def handle_job_description(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle job description input."""
    description = update.message.text.strip()
    
    if description.lower() == 'skip':
        job_title = context.user_data['new_job']['title']
        description = f"{job_title} position at Azrael MGMT"
    
    context.user_data['new_job']['description'] = description
    
    await update.message.reply_text(
        f"✅ Description set\n\n"
        f"*Question 3/4:*\n"
        f"What is the payment/price for this job?\n\n"
        f"_Examples: $500/month, $15/hour, $2000/project_\n\n"
        f"Type 'skip' for default ($500/month).\n\n"
        f"Send /cancel to abort.",
        parse_mode='Markdown'
    )
    
    return ADD_JOB_PRICE

async def handle_job_price(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle job price input."""
    price = update.message.text.strip()
    
    if price.lower() == 'skip':
        price = "$500/month"
    
    context.user_data['new_job']['price'] = price
    
    await update.message.reply_text(
        f"✅ Payment: *{price}*\n\n"
        f"*Question 4/4:*\n"
        f"What are the job requirements?\n\n"
        f"Send them as a numbered list, one per line:\n\n"
        f"_Example:_\n"
        f"1. 2+ years of experience\n"
        f"2. Strong communication skills\n"
        f"3. Portfolio required\n\n"
        f"Or type 'skip' to use default requirements.\n\n"
        f"Send /cancel to abort.",
        parse_mode='Markdown'
    )
    
    return ADD_JOB_REQUIREMENTS

async def handle_job_requirements(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle job requirements input and save the job."""
    text = update.message.text.strip()
    
    if text.lower() == 'skip':
        requirements = [
            "2+ years of relevant experience",
            "Strong communication skills",
            "Proven track record in similar roles"
        ]
    else:
        # Parse requirements from numbered list
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        requirements = []
        for line in lines:
            # Remove leading numbers and dots/parentheses
            cleaned = re.sub(r'^\d+[\.\)\-\:]\s*', '', line)
            if cleaned:
                requirements.append(cleaned)
        
        if not requirements:
            await update.message.reply_text(
                "❌ No valid requirements found. Please send a numbered list or type 'skip':"
            )
            return ADD_JOB_REQUIREMENTS
    
    context.user_data['new_job']['requirements'] = requirements
    
    # Save the job
    try:
        with open("data/config.json", 'r') as f:
            config = json.load(f)
        
        if "available_jobs" not in config:
            config["available_jobs"] = []
        
        new_job = context.user_data['new_job']
        config["available_jobs"].append(new_job)
        
        with open("data/config.json", 'w') as f:
            json.dump(config, f, indent=2)
        
        # Show summary
        reqs_text = "\n".join(f"• {req}" for req in requirements)
        
        await update.message.reply_text(
            f"✅ *Job Added Successfully!*\n\n"
            f"*Title:* {new_job['title']}\n"
            f"*Slug:* `{new_job['slug']}`\n"
            f"*Description:* {new_job['description']}\n"
            f"*Payment:* {new_job['price']}\n\n"
            f"*Requirements:*\n{reqs_text}\n\n"
            f"You can now edit this job using:\n"
            f"• `/setprice {new_job['slug']} <new_price>`\n"
            f"• `/setrequirements {new_job['slug']}`",
            parse_mode='Markdown'
        )
        
        # Clear user data
        context.user_data.pop('new_job', None)
        
        return ConversationHandler.END
    
    except Exception as e:
        await update.message.reply_text(f"❌ Error saving job: {str(e)}")
        context.user_data.pop('new_job', None)
        return ConversationHandler.END

async def cancel_add_job(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancel the add job conversation."""
    await update.message.reply_text(
        "❌ Job creation cancelled.\n\n"
        "You can start again anytime with /addjob"
    )
    context.user_data.pop('new_job', None)
    return ConversationHandler.END

def get_add_job_conversation_handler():
    """Return the ConversationHandler for add job flow."""
    from telegram.ext import CommandHandler, MessageHandler, filters
    
    return ConversationHandler(
        entry_points=[CommandHandler("addjob", add_job_command)],
        states={
            ADD_JOB_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_job_title)],
            ADD_JOB_DESCRIPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_job_description)],
            ADD_JOB_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_job_price)],
            ADD_JOB_REQUIREMENTS: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_job_requirements)],
        },
        fallbacks=[CommandHandler("cancel", cancel_add_job)],
        allow_reentry=False,
    )

async def remove_job_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Remove a job from the available jobs list (admin only)."""
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text("❌ You don't have permission to use this command.")
        return
    
    if len(context.args) < 1:
        await update.message.reply_text(
            "Usage: /removejob <job_slug>\n\n"
            "Example: /removejob reddit-va"
        )
        return
    
    job_slug = context.args[0]
    
    try:
        with open("data/config.json", 'r') as f:
            config = json.load(f)
        
        # Find and remove job
        original_count = len(config.get("available_jobs", []))
        config["available_jobs"] = [
            job for job in config.get("available_jobs", [])
            if job["slug"] != job_slug
        ]
        
        if len(config["available_jobs"]) == original_count:
            await update.message.reply_text(f"❌ Job with slug '{job_slug}' not found.")
            return
        
        with open("data/config.json", 'w') as f:
            json.dump(config, f, indent=2)
        
        await update.message.reply_text(f"✅ Job '{job_slug}' removed successfully!")
    
    except Exception as e:
        await update.message.reply_text(f"❌ Error removing job: {str(e)}")

async def set_requirements_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Set requirements for a job interactively (admin only)."""
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text("❌ You don't have permission to use this command.")
        return
    
    if len(context.args) < 1:
        await update.message.reply_text(
            "Usage: /setrequirements <job_slug>\n\n"
            "Example: /setrequirements reddit-va\n\n"
            "This will guide you through setting requirements for the job."
        )
        return
    
    job_slug = context.args[0]
    
    try:
        with open("data/config.json", 'r') as f:
            config = json.load(f)
        
        # Find the job
        job = None
        job_index = None
        for i, j in enumerate(config.get("available_jobs", [])):
            if j["slug"] == job_slug:
                job = j
                job_index = i
                break
        
        if not job:
            await update.message.reply_text(f"❌ Job with slug '{job_slug}' not found.")
            return
        
        # Show current requirements
        current_reqs = "\n".join(f"{i+1}. {req}" for i, req in enumerate(job.get("requirements", [])))
        
        await update.message.reply_text(
            f"📋 *Setting Requirements for: {job['title']}*\n\n"
            f"*Current Requirements:*\n{current_reqs}\n\n"
            f"*Instructions:*\n"
            f"Send your new requirements as a numbered list, one per line.\n\n"
            f"*Example:*\n"
            f"1. 2+ years of experience\n"
            f"2. Strong communication skills\n"
            f"3. Portfolio required\n\n"
            f"Send /cancel to abort.",
            parse_mode='Markdown'
        )
        
        # Store job info in user context for next message
        context.user_data['setting_requirements_for'] = job_slug
        context.user_data['setting_requirements_job_index'] = job_index
    
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")

async def set_price_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Set price for a job (admin only)."""
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text("❌ You don't have permission to use this command.")
        return
    
    if len(context.args) < 2:
        await update.message.reply_text(
            "Usage: /setprice <job_slug> <price>\n\n"
            "Example: /setprice reddit-va $500/month\n"
            "Example: /setprice twitter-va $15/hour"
        )
        return
    
    job_slug = context.args[0]
    price = " ".join(context.args[1:])
    
    try:
        with open("data/config.json", 'r') as f:
            config = json.load(f)
        
        # Find and update job
        job_found = False
        for job in config.get("available_jobs", []):
            if job["slug"] == job_slug:
                job["price"] = price
                job_found = True
                break
        
        if not job_found:
            await update.message.reply_text(f"❌ Job with slug '{job_slug}' not found.")
            return
        
        with open("data/config.json", 'w') as f:
            json.dump(config, f, indent=2)
        
        await update.message.reply_text(f"✅ Price for '{job_slug}' updated to: {price}")
    
    except Exception as e:
        await update.message.reply_text(f"❌ Error updating price: {str(e)}")

async def set_requirements_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Set requirements for a job interactively (admin only)."""
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text("❌ You don't have permission to use this command.")
        return
    
    if len(context.args) < 1:
        await update.message.reply_text(
            "Usage: /setrequirements <job_slug>\n\n"
            "Example: /setrequirements reddit-va\n\n"
            "This will guide you through setting requirements for the job."
        )
        return
    
    job_slug = context.args[0]
    
    try:
        with open("data/config.json", 'r') as f:
            config = json.load(f)
        
        # Find the job
        job = None
        job_index = None
        for i, j in enumerate(config.get("available_jobs", [])):
            if j["slug"] == job_slug:
                job = j
                job_index = i
                break
        
        if not job:
            await update.message.reply_text(f"❌ Job with slug '{job_slug}' not found.")
            return
        
        # Show current requirements
        current_reqs = "\n".join(f"{i+1}. {req}" for i, req in enumerate(job.get("requirements", [])))
        
        await update.message.reply_text(
            f"📋 *Setting Requirements for: {job['title']}*\n\n"
            f"*Current Requirements:*\n{current_reqs}\n\n"
            f"*Instructions:*\n"
            f"Send your new requirements as a numbered list, one per line.\n\n"
            f"*Example:*\n"
            f"1. 2+ years of experience\n"
            f"2. Strong communication skills\n"
            f"3. Portfolio required\n\n"
            f"Send /cancel to abort.",
            parse_mode='Markdown'
        )
        
        # Store job info in user context for next message
        context.user_data['setting_requirements_for'] = job_slug
        context.user_data['setting_requirements_job_index'] = job_index
    
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")

async def handle_requirements_input(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the requirements input from admin."""
    # Check if user is setting requirements
    if 'setting_requirements_for' not in context.user_data:
        return
    
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        return
    
    job_slug = context.user_data['setting_requirements_for']
    job_index = context.user_data['setting_requirements_job_index']
    
    # Parse the requirements from message
    text = update.message.text.strip()
    
    # Split by newlines and parse numbered list
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    
    requirements = []
    for line in lines:
        # Remove leading numbers and dots/parentheses
        cleaned = line
        # Remove patterns like "1.", "1)", "1 -", etc.
        import re
        cleaned = re.sub(r'^\d+[\.\)\-\:]\s*', '', cleaned)
        if cleaned:
            requirements.append(cleaned)
    
    if not requirements:
        await update.message.reply_text(
            "❌ No valid requirements found. Please send a numbered list.\n\n"
            "Example:\n"
            "1. 2+ years of experience\n"
            "2. Strong communication skills"
        )
        return
    
    try:
        # Update config
        with open("data/config.json", 'r') as f:
            config = json.load(f)
        
        config["available_jobs"][job_index]["requirements"] = requirements
        
        with open("data/config.json", 'w') as f:
            json.dump(config, f, indent=2)
        
        # Show updated requirements
        reqs_text = "\n".join(f"• {req}" for req in requirements)
        
        await update.message.reply_text(
            f"✅ *Requirements updated for {config['available_jobs'][job_index]['title']}!*\n\n"
            f"*New Requirements:*\n{reqs_text}",
            parse_mode='Markdown'
        )
        
        # Clear context
        del context.user_data['setting_requirements_for']
        del context.user_data['setting_requirements_job_index']
    
    except Exception as e:
        await update.message.reply_text(f"❌ Error updating requirements: {str(e)}")
        # Clear context on error
        context.user_data.pop('setting_requirements_for', None)
        context.user_data.pop('setting_requirements_job_index', None)


async def daily_report_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Generate daily report of applications (admin only)."""
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text("❌ You don't have permission to use this command.")
        return
    
    try:
        report = get_daily_report()
        await update.message.reply_text(report, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"❌ Error generating daily report: {str(e)}")

async def weekly_report_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Generate weekly report of applications (admin only)."""
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text("❌ You don't have permission to use this command.")
        return
    
    try:
        report = get_weekly_report()
        await update.message.reply_text(report, parse_mode='Markdown')
    except Exception as e:
        await update.message.reply_text(f"❌ Error generating weekly report: {str(e)}")

async def add_admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Add new admin user (super admin only)."""
    user_id = update.effective_user.id
    
    if not is_super_admin(user_id):
        await update.message.reply_text("❌ Only super admins can add new admins.")
        return
    
    if len(context.args) < 2:
        await update.message.reply_text(
            "Usage: /addadmin <user_id> <role>\n"
            "Roles: admin, super_admin\n\n"
            "Example: /addadmin 123456789 admin"
        )
        return
    
    try:
        new_user_id = int(context.args[0])
        role = context.args[1].lower()
        
        if role not in ["admin", "super_admin"]:
            await update.message.reply_text("❌ Invalid role. Must be 'admin' or 'super_admin'.")
            return
        
        success = add_admin(new_user_id, role)
        
        if success:
            await update.message.reply_text(f"✅ User {new_user_id} has been added as {role}.")
        else:
            await update.message.reply_text(f"❌ Failed to add admin. User may already be an admin.")
    
    except ValueError:
        await update.message.reply_text("❌ Invalid user ID. Must be a number.")
    except Exception as e:
        await update.message.reply_text(f"❌ Error adding admin: {str(e)}")

async def remove_admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Remove admin user (super admin only)."""
    user_id = update.effective_user.id
    
    if not is_super_admin(user_id):
        await update.message.reply_text("❌ Only super admins can remove admins.")
        return
    
    if len(context.args) < 1:
        await update.message.reply_text(
            "Usage: /removeadmin <user_id>\n\n"
            "Example: /removeadmin 123456789"
        )
        return
    
    try:
        remove_user_id = int(context.args[0])
        success = remove_admin(remove_user_id)
        
        if success:
            await update.message.reply_text(f"✅ User {remove_user_id} has been removed from admins.")
        else:
            await update.message.reply_text(f"❌ User {remove_user_id} is not an admin.")
    
    except ValueError:
        await update.message.reply_text("❌ Invalid user ID. Must be a number.")
    except Exception as e:
        await update.message.reply_text(f"❌ Error removing admin: {str(e)}")

async def list_admins_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """List all admin users with usernames (admin only)."""
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text("❌ You don't have permission to use this command.")
        return
    
    admins_data = get_all_admins()
    
    message = "👥 *Admin List*\n\n"
    
    message += "*Super Admins:*\n"
    if admins_data["super_admins"]:
        for admin_id in admins_data["super_admins"]:
            try:
                # Try to get user info
                user = await context.bot.get_chat(admin_id)
                username = f"@{user.username}" if user.username else user.first_name
                message += f"• {admin_id} - {username}\n"
            except:
                message += f"• {admin_id}\n"
    else:
        message += "None\n"
    
    message += "\n*Admins:*\n"
    if admins_data["admins"]:
        for admin_id in admins_data["admins"]:
            try:
                # Try to get user info
                user = await context.bot.get_chat(admin_id)
                username = f"@{user.username}" if user.username else user.first_name
                message += f"• {admin_id} - {username}\n"
            except:
                message += f"• {admin_id}\n"
    else:
        message += "None\n"
    
    await update.message.reply_text(message, parse_mode='Markdown')

async def reply_to_applicant_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Reply to an applicant (admin only)."""
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text("❌ You don't have permission to use this command.")
        return
    
    if len(context.args) < 2:
        await update.message.reply_text(
            "Usage: /reply <user_id> <message>\n\n"
            "Example: /reply 123456789 Thank you for applying!"
        )
        return
    
    try:
        target_user_id = int(context.args[0])
        message = " ".join(context.args[1:])
        
        await context.bot.send_message(
            chat_id=target_user_id,
            text=f"📩 Message from Azrael MGMT:\n\n{message}"
        )
        
        await update.message.reply_text(f"✅ Message sent to user {target_user_id}")
    
    except ValueError:
        await update.message.reply_text("❌ Invalid user ID. Must be a number.")
    except Exception as e:
        await update.message.reply_text(f"❌ Error sending message: {str(e)}")

async def view_applicant_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """View applicant information (admin only)."""
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text("❌ You don't have permission to use this command.")
        return
    
    if len(context.args) < 1:
        await update.message.reply_text(
            "Usage: /view <applicant_id>\n\n"
            "Example: /view 123456789"
        )
        return
    
    await update.message.reply_text(
        "📊 To view applicant data, please use the Google Sheets link.\n"
        "Use /viewsheet to get the link."
    )

async def view_sheet_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Provide Google Sheets link (admin only)."""
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text("❌ You don't have permission to use this command.")
        return
    
    sheet_url = get_sheet_url()
    
    if sheet_url and sheet_url != "Sheet not initialized":
        await update.message.reply_text(
            f"📊 Applicant Data Sheet\n\n{sheet_url}"
        )
    else:
        await update.message.reply_text(
            "⚠️ The Google Sheet has not been initialized yet.\n"
            "It will be created when the first applicant completes the interview."
        )

async def view_jobs_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """View all available jobs with requirements (admin only)."""
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text("❌ You don't have permission to use this command.")
        return
    
    try:
        with open("data/config.json", 'r') as f:
            config = json.load(f)
        
        jobs = config.get("available_jobs", [])
        
        if not jobs:
            await update.message.reply_text("No jobs available.")
            return
        
        message = "📋 *Available Jobs*\n\n"
        
        for job in jobs:
            message += f"*{job['title']}*\n"
            message += f"🔖 Slug: {job['slug']}\n"
            message += f"_{job['description']}_\n"
            if 'price' in job and job['price']:
                message += f"💰 {job['price']}\n"
            message += "\n*Requirements:*\n"
            for req in job.get('requirements', []):
                message += f"• {req}\n"
            message += "\n*Edit commands:*\n"
            message += f"• /setprice {job['slug']} <new\\_price>\n"
            message += f"• /setrequirements {job['slug']}\n"
            message += f"• /removejob {job['slug']}\n"
            message += "\n────────────────────────────────────────\n\n"
        
        await update.message.reply_text(message, parse_mode='Markdown')
    
    except Exception as e:
        await update.message.reply_text(f"❌ Error viewing jobs: {str(e)}")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Display available commands based on user role."""
    user_id = update.effective_user.id
    
    help_text = "📋 *Available Commands:*\n\n"
    help_text += "/start - Begin the application process\n"
    help_text += "/cancel - Cancel current application\n"
    help_text += "/help - Show this help message\n"
    
    if is_admin(user_id):
        help_text += "\n🔧 *Admin Commands:*\n"
        help_text += "/admin - Open admin dashboard (recommended!)\n"
        help_text += "/addjob - Add a new job position\n"
        help_text += "/removejob - Remove a job position\n"
        help_text += "/setprice - Edit job payment (for existing jobs)\n"
        help_text += "/setrequirements - Edit job requirements (for existing jobs)\n"
        help_text += "/viewjobs - View all jobs with requirements\n"
        help_text += "/dailyreport - Generate daily report\n"
        help_text += "/weeklyreport - Generate weekly report\n"
        help_text += "/viewsheet - Get Google Sheets link\n"
        help_text += "/admins - List all admins\n"
        help_text += "/reply - Reply to an applicant\n"
    
    if is_super_admin(user_id):
        help_text += "\n👑 *Super Admin Commands:*\n"
        help_text += "/addadmin - Add new admin\n"
        help_text += "/removeadmin - Remove admin\n"
    
    await update.message.reply_text(help_text, parse_mode='Markdown')

async def admin_dashboard(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show admin dashboard with inline buttons."""
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text("❌ You don't have permission to use this command.")
        return
    
    keyboard = [
        [InlineKeyboardButton("📊 Daily Report", callback_data="admin:daily_report")],
        [InlineKeyboardButton("📈 Weekly Report", callback_data="admin:weekly_report")],
        [InlineKeyboardButton("📋 View Jobs", callback_data="admin:view_jobs")],
    ]
    
    if is_super_admin(user_id):
        keyboard.append([InlineKeyboardButton("👥 Manage Admins", callback_data="admin:manage_admins")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    role = "Super Admin" if is_super_admin(user_id) else "Admin"
    
    await update.message.reply_text(
        f"🔧 *Admin Dashboard*\n\n"
        f"Your role: {role}\n\n"
        f"Select an option below:\n\n"
        f"_Use /viewsheet to get Google Sheets link_",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )

async def handle_admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle admin dashboard button callbacks."""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    
    if not is_admin(user_id):
        await query.edit_message_text("❌ You don't have permission to use this feature.")
        return
    
    action = query.data.split(":")[1]
    
    if action == "daily_report":
        report = get_daily_report()
        keyboard = [[InlineKeyboardButton("⬅️ Back to Dashboard", callback_data="admin:back")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(report, reply_markup=reply_markup, parse_mode='Markdown')
    
    elif action == "weekly_report":
        report = get_weekly_report()
        keyboard = [[InlineKeyboardButton("⬅️ Back to Dashboard", callback_data="admin:back")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(report, reply_markup=reply_markup, parse_mode='Markdown')
    
    elif action == "view_jobs":
        try:
            with open("data/config.json", 'r') as f:
                config = json.load(f)
            
            jobs = config.get("available_jobs", [])
            
            if not jobs:
                message = "No jobs available."
            else:
                message = "📋 *Available Jobs*\n\n"
                for job in jobs:
                    message += f"*{job['title']}*\n"
                    message += f"🔖 Slug: {job['slug']}\n"
                    message += f"_{job['description']}_\n"
                    if 'price' in job and job['price']:
                        message += f"💰 {job['price']}\n"
                    message += "\n*Requirements:*\n"
                    for req in job.get('requirements', []):
                        message += f"• {req}\n"
                    message += "\n*Edit:*\n"
                    message += f"/setprice {job['slug']} <price>\n"
                    message += f"/setrequirements {job['slug']}\n"
                    message += f"/removejob {job['slug']}\n"
                    message += "\n──────────────────────────────\n\n"
            
            keyboard = [[InlineKeyboardButton("⬅️ Back to Dashboard", callback_data="admin:back")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(message, reply_markup=reply_markup, parse_mode='Markdown')
        
        except Exception as e:
            await query.edit_message_text(f"❌ Error viewing jobs: {str(e)}")
    
    elif action == "manage_admins":
        if not is_super_admin(user_id):
            await query.edit_message_text("❌ Only super admins can manage admins.")
            return
        
        admins_data = get_all_admins()
        
        message = "👥 *Admin Management*\n\n"
        message += "*Super Admins:*\n"
        if admins_data["super_admins"]:
            for admin_id in admins_data["super_admins"]:
                try:
                    user = await context.bot.get_chat(admin_id)
                    username = f"@{user.username}" if user.username else user.first_name
                    message += f"• {admin_id} - {username}\n"
                except:
                    message += f"• {admin_id}\n"
        else:
            message += "None\n"
        
        message += "\n*Admins:*\n"
        if admins_data["admins"]:
            for admin_id in admins_data["admins"]:
                try:
                    user = await context.bot.get_chat(admin_id)
                    username = f"@{user.username}" if user.username else user.first_name
                    message += f"• {admin_id} - {username}\n"
                except:
                    message += f"• {admin_id}\n"
        else:
            message += "None\n"
        
        message += "\n_Use /addadmin and /removeadmin commands to manage admins._"
        
        keyboard = [[InlineKeyboardButton("⬅️ Back to Dashboard", callback_data="admin:back")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(message, reply_markup=reply_markup, parse_mode='Markdown')
    
    elif action == "back":
        # Recreate dashboard
        keyboard = [
            [InlineKeyboardButton("📊 Daily Report", callback_data="admin:daily_report")],
            [InlineKeyboardButton("📈 Weekly Report", callback_data="admin:weekly_report")],
            [InlineKeyboardButton("📋 View Jobs", callback_data="admin:view_jobs")],
        ]
        
        if is_super_admin(user_id):
            keyboard.append([InlineKeyboardButton("👥 Manage Admins", callback_data="admin:manage_admins")])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        role = "Super Admin" if is_super_admin(user_id) else "Admin"
        
        await query.edit_message_text(
            f"🔧 *Admin Dashboard*\n\n"
            f"Your role: {role}\n\n"
            f"Select an option below:",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )

async def unknown_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle unknown commands."""
    await update.message.reply_text(
        "❓ Unknown command. Use /help to see available commands."
    )
