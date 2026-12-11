import logging
from app.services.reminders import ReminderService

logger = logging.getLogger(__name__)

async def process_reminders():
    sent_reminders = await ReminderService.check_due_reminders()
    if sent_reminders:
        logger.info("Reminder job completed: %d reminder(s) delivered", len(sent_reminders),)
