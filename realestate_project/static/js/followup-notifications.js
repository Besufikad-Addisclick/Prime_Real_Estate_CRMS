// Follow-up Notification System
// This script handles browser notifications for lead follow-up reminders

class FollowUpNotificationManager {
    constructor() {
        this.notifications = new Map(); // Store notifications to avoid duplicates
        this.notificationQueue = [];
        this.isProcessing = false;
        this.checkInterval = null;
        this.init();
    }

    init() {
        // Request notification permission
        if ('Notification' in window) {
            Notification.requestPermission().then(permission => {
                if (permission === 'granted') {
                    console.log('Notification permission granted');
                    this.startPeriodicCheck();
                } else {
                    console.log('Notification permission denied');
                }
            });
        }
    }

    startPeriodicCheck() {
        // Check for follow-up reminders every 5 minutes
        this.checkInterval = setInterval(() => {
            this.checkFollowUpReminders();
        }, 5 * 60 * 1000); // 5 minutes in milliseconds
    }

    async checkFollowUpReminders() {
        if (this.isProcessing) return;
        this.isProcessing = true;

        try {
            // Fetch follow-up reminders from server
            const response = await fetch('/api/followup-reminders/', {
                method: 'GET',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'Content-Type': 'application/json',
                }
            });

            if (response.ok) {
                const data = await response.json();
                this.processFollowUpReminders(data.reminders || []);
            }
        } catch (error) {
            console.error('Error checking follow-up reminders:', error);
        } finally {
            this.isProcessing = false;
        }
    }

    processFollowUpReminders(reminders) {
        const now = new Date();
        
        reminders.forEach(reminder => {
            const followUpDate = new Date(reminder.followup_date);
            const timeDiff = followUpDate - now;
            
            // Only notify for follow-ups that are:
            // 1. Today or in the past
            // 2. Within the next 24 hours
            // 3. Not already notified
            const shouldNotify = timeDiff <= 24 * 60 * 60 * 1000 && // Within 24 hours
                               !this.notifications.has(reminder.id); // Not already notified

            if (shouldNotify) {
                this.showFollowUpNotification(reminder);
                this.notifications.set(reminder.id, true);
                
                // Also update the notification bell in the header
                this.updateNotificationBell(reminder);
            }
        });
    }

    showFollowUpNotification(reminder) {
        const notification = new Notification('Follow-up Reminder', {
            body: `${reminder.lead_name} - Follow-up scheduled for ${reminder.followup_date_display}`,
            icon: '/static/favicon.ico',
            tag: 'followup-reminder',
            requireInteraction: false,
            silent: false
        });

        // Handle notification click
        notification.onclick = () => {
            window.open(`/leads/${reminder.lead_id}/`, '_blank');
            notification.close();
        };

        // Show the notification
        notification.show();
    }

    updateNotificationBell(reminder) {
        // Update the notification bell in the header to show new follow-up reminders
        const bell = document.querySelector('.notification-bell');
        if (bell) {
            // Add a pulse animation to draw attention
            bell.style.animation = 'pulse 1s ease-in-out 3';
            
            // Update badge count if it exists
            const badge = bell.querySelector('.notification-badge');
            if (badge) {
                const currentCount = parseInt(badge.textContent) || 0;
                badge.textContent = currentCount + 1;
                badge.style.display = 'inline-block';
            }
        }
    }

    // Method to add notification to the existing notification system
    addToNotificationSystem(reminder) {
        // Add to the existing notification dropdown
        const notificationList = document.querySelector('.notification-list');
        if (notificationList) {
            const notificationItem = document.createElement('div');
            notificationItem.className = 'list-group-item list-group-item-action followup-reminder';
            notificationItem.innerHTML = `
                <div class="d-flex w-100 justify-content-between">
                    <div>
                        <h6 class="mb-1">
                            <i class="fas fa-calendar-check me-2 text-warning"></i>
                            Follow-up Reminder
                        </h6>
                        <p class="mb-1">${reminder.lead_name} - Follow-up scheduled for ${reminder.followup_date_display}</p>
                        <small class="text-muted">
                            <i class="fas fa-clock me-1"></i>
                            ${new Date(reminder.created_at).toLocaleString()}
                        </small>
                    </div>
                    <div>
                        <button class="btn btn-sm btn-outline-primary" onclick="window.open('/leads/${reminder.lead_id}/', '_blank')">
                            <i class="fas fa-eye me-1"></i>
                            View Lead
                        </button>
                    </div>
                </div>
            `;
            
            // Add to the top of the notification list
            notificationList.insertBefore(notificationItem, notificationList.firstChild);
            
            // Update the notification badge
            this.updateNotificationBadge(reminder);
        }
    }

    updateNotificationBadge(reminder) {
        // Update the notification bell badge count
        const badge = document.querySelector('.notification-badge');
        if (badge) {
            const currentCount = parseInt(badge.textContent) || 0;
            badge.textContent = currentCount + 1;
            badge.style.display = 'inline-block';
            badge.classList.add('bg-warning'); // Yellow for follow-up reminders
        }
    }

    // Public method to manually check for reminders
    checkNow() {
        this.checkFollowUpReminders();
    }
}

// Initialize the notification manager when DOM is ready
document.addEventListener('DOMContentLoaded', function() {
    if (window.followUpNotificationManager) {
        window.followUpNotificationManager.checkNow();
    } else {
        window.followUpNotificationManager = new FollowUpNotificationManager();
    }
});
