from app.services.reminders import ReminderService

async def process_reminders():
    reminders = await ReminderService.check_due_reminders()
    for reminder in reminders:
        print(f"Reminder due: {reminder.id} - {reminder.message}")