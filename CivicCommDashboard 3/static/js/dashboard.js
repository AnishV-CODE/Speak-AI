// CivicComm Dashboard JavaScript

class CivicCommDashboard {
    constructor() {
        this.socket = io();
        this.currentTheme = localStorage.getItem('theme') || 'light';
        this.filters = {
            status: '',
            language: '',
            priority: ''
        };
        
        this.init();
    }

    init() {
        this.setupSocketListeners();
        this.setupEventListeners();
        this.applyTheme();
        this.startRealTimeUpdates();
        this.initializeFilters();
    }

    setupSocketListeners() {
        this.socket.on('connect', () => {
            console.log('Connected to CivicComm server');
            this.showNotification('Connected to live updates', 'success');
        });

        this.socket.on('disconnect', () => {
            console.log('Disconnected from server');
            this.showNotification('Disconnected from server', 'warning');
        });

        this.socket.on('new_conversation', (data) => {
            this.handleNewConversation(data);
        });

        this.socket.on('conversation_flagged', (data) => {
            this.updateConversationStatus(data.conversation_id, 'flagged');
        });

        this.socket.on('new_response', (data) => {
            this.handleNewResponse(data);
        });
    }

    setupEventListeners() {
        // Theme toggle
        const themeToggle = document.getElementById('themeToggle');
        if (themeToggle) {
            themeToggle.addEventListener('click', () => this.toggleTheme());
        }

        // Filter controls
        document.querySelectorAll('.filter-control').forEach(control => {
            control.addEventListener('change', (e) => {
                this.updateFilter(e.target.name, e.target.value);
            });
        });

        // Action buttons
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('flag-btn')) {
                this.flagConversation(e.target.dataset.conversationId);
            }
            
            if (e.target.classList.contains('respond-btn')) {
                this.openResponseModal(e.target.dataset.conversationId);
            }
        });

        // Response form
        const responseForm = document.getElementById('responseForm');
        if (responseForm) {
            responseForm.addEventListener('submit', (e) => {
                e.preventDefault();
                this.submitResponse();
            });
        }

        // Export button
        const exportBtn = document.getElementById('exportBtn');
        if (exportBtn) {
            exportBtn.addEventListener('click', () => this.exportConversations());
        }

        // Refresh button
        const refreshBtn = document.getElementById('refreshBtn');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => this.refreshDashboard());
        }
    }

    toggleTheme() {
        this.currentTheme = this.currentTheme === 'light' ? 'dark' : 'light';
        localStorage.setItem('theme', this.currentTheme);
        this.applyTheme();
    }

    applyTheme() {
        document.documentElement.setAttribute('data-theme', this.currentTheme);
        
        const themeIcon = document.querySelector('#themeToggle i');
        if (themeIcon) {
            themeIcon.className = this.currentTheme === 'light' ? 
                'fas fa-moon' : 'fas fa-sun';
        }
    }

    updateFilter(filterType, value) {
        this.filters[filterType] = value;
        this.applyFilters();
    }

    applyFilters() {
        const conversations = document.querySelectorAll('.conversation-item');
        
        conversations.forEach(item => {
            let show = true;
            
            if (this.filters.status && !item.classList.contains(`status-${this.filters.status}`)) {
                show = false;
            }
            
            if (this.filters.language) {
                const langElement = item.querySelector('.language-tag');
                if (!langElement || !langElement.textContent.includes(this.filters.language)) {
                    show = false;
                }
            }
            
            if (this.filters.priority && !item.classList.contains(`priority-${this.filters.priority}`)) {
                show = false;
            }
            
            item.style.display = show ? 'block' : 'none';
        });
    }

    initializeFilters() {
        // Set up filter dropdowns with available options
        this.populateLanguageFilter();
        this.updateConversationCounts();
    }

    populateLanguageFilter() {
        const languageFilter = document.getElementById('languageFilter');
        if (!languageFilter) return;

        const languages = new Set();
        document.querySelectorAll('.language-tag').forEach(tag => {
            languages.add(tag.textContent.trim());
        });

        // Clear existing options except "All Languages"
        while (languageFilter.children.length > 1) {
            languageFilter.removeChild(languageFilter.lastChild);
        }

        // Add language options
        languages.forEach(lang => {
            const option = document.createElement('option');
            option.value = lang;
            option.textContent = lang;
            languageFilter.appendChild(option);
        });
    }

    updateConversationCounts() {
        const total = document.querySelectorAll('.conversation-item').length;
        const active = document.querySelectorAll('.conversation-item.status-active').length;
        const flagged = document.querySelectorAll('.conversation-item.status-flagged').length;

        // Update metrics cards if they exist
        this.updateMetricCard('totalConversations', total);
        this.updateMetricCard('activeConversations', active);
        this.updateMetricCard('flaggedConversations', flagged);
    }

    updateMetricCard(id, value) {
        const card = document.getElementById(id);
        if (card) {
            const valueElement = card.querySelector('h3');
            if (valueElement) {
                this.animateValue(valueElement, parseInt(valueElement.textContent) || 0, value, 1000);
            }
        }
    }

    animateValue(element, start, end, duration) {
        const range = end - start;
        const minTimer = 50;
        const stepTime = Math.abs(Math.floor(duration / range));
        const timer = stepTime < minTimer ? minTimer : stepTime;
        const startTime = new Date().getTime();
        const endTime = startTime + duration;
        
        const run = () => {
            const now = new Date().getTime();
            const remaining = Math.max((endTime - now) / duration, 0);
            const value = Math.round(end - (remaining * range));
            element.textContent = value;
            
            if (value !== end) {
                setTimeout(run, timer);
            }
        };
        
        run();
    }

    handleNewConversation(data) {
        // Add new conversation to the list
        const conversationsList = document.getElementById('conversationsList');
        if (!conversationsList) return;

        const conversationElement = this.createConversationElement(data);
        conversationsList.insertBefore(conversationElement, conversationsList.firstChild);
        
        // Add fade-in animation
        conversationElement.classList.add('fade-in');
        
        // Update counts
        this.updateConversationCounts();
        
        // Show notification
        this.showNotification(`New conversation from ${data.caller_id}`, 'info');
    }

    createConversationElement(data) {
        const div = document.createElement('div');
        div.className = `conversation-item priority-${data.priority} status-${data.status}`;
        div.innerHTML = `
            <div class="d-flex justify-content-between align-items-start mb-2">
                <div>
                    <strong>${data.caller_id}</strong>
                    <span class="language-tag ms-2">${data.source_language}</span>
                </div>
                <span class="status-badge status-${data.status}">${data.status}</span>
            </div>
            <p class="text-muted mb-2">Just now</p>
            <div class="d-flex justify-content-between align-items-center">
                <div class="waveform">
                    <div class="waveform-bar"></div>
                    <div class="waveform-bar"></div>
                    <div class="waveform-bar"></div>
                    <div class="waveform-bar"></div>
                    <div class="waveform-bar"></div>
                </div>
                <div>
                    <button class="action-btn btn-flag flag-btn" data-conversation-id="${data.id}">
                        <i class="fas fa-flag"></i>
                    </button>
                    <button class="action-btn btn-respond respond-btn" data-conversation-id="${data.id}">
                        <i class="fas fa-reply"></i>
                    </button>
                </div>
            </div>
        `;
        return div;
    }

    updateConversationStatus(conversationId, status) {
        const conversation = document.querySelector(`[data-conversation-id="${conversationId}"]`);
        if (conversation) {
            const conversationItem = conversation.closest('.conversation-item');
            if (conversationItem) {
                // Remove old status classes
                conversationItem.className = conversationItem.className.replace(/status-\w+/g, '');
                // Add new status class
                conversationItem.classList.add(`status-${status}`);
                
                // Update status badge
                const statusBadge = conversationItem.querySelector('.status-badge');
                if (statusBadge) {
                    statusBadge.className = `status-badge status-${status}`;
                    statusBadge.textContent = status;
                }
            }
        }
        
        this.updateConversationCounts();
    }

    flagConversation(conversationId) {
        if (!confirm('Are you sure you want to flag this conversation for review?')) {
            return;
        }

        fetch(`/api/flag_conversation/${conversationId}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                this.showNotification('Conversation flagged successfully', 'success');
            } else {
                this.showNotification('Failed to flag conversation', 'error');
            }
        })
        .catch(error => {
            console.error('Error flagging conversation:', error);
            this.showNotification('Error flagging conversation', 'error');
        });
    }

    openResponseModal(conversationId) {
        const modal = document.getElementById('responseModal');
        if (modal) {
            const modalInstance = new bootstrap.Modal(modal);
            document.getElementById('currentConversationId').value = conversationId;
            modalInstance.show();
        }
    }

    submitResponse() {
        const conversationId = document.getElementById('currentConversationId').value;
        const response = document.getElementById('responseText').value;

        if (!response.trim()) {
            this.showNotification('Please enter a response', 'warning');
            return;
        }

        fetch(`/api/respond/${conversationId}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ response: response })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                this.showNotification('Response sent successfully', 'success');
                document.getElementById('responseText').value = '';
                bootstrap.Modal.getInstance(document.getElementById('responseModal')).hide();
            } else {
                this.showNotification('Failed to send response', 'error');
            }
        })
        .catch(error => {
            console.error('Error sending response:', error);
            this.showNotification('Error sending response', 'error');
        });
    }

    exportConversations() {
        this.showNotification('Preparing export...', 'info');
        window.location.href = '/export_conversations';
    }

    refreshDashboard() {
        window.location.reload();
    }

    startRealTimeUpdates() {
        // Simulate real-time confidence score updates
        setInterval(() => {
            this.updateConfidenceScores();
        }, 5000);

        // Simulate waveform animations for active conversations
        this.animateWaveforms();
    }

    updateConfidenceScores() {
        document.querySelectorAll('.confidence-fill').forEach(fill => {
            const currentWidth = parseFloat(fill.style.width) || 0;
            const variation = (Math.random() - 0.5) * 10; // ±5% variation
            const newWidth = Math.max(60, Math.min(98, currentWidth + variation));
            fill.style.width = `${newWidth}%`;
            
            // Update confidence class
            fill.className = 'confidence-fill';
            if (newWidth >= 90) fill.classList.add('confidence-high');
            else if (newWidth >= 75) fill.classList.add('confidence-medium');
            else fill.classList.add('confidence-low');
        });
    }

    animateWaveforms() {
        document.querySelectorAll('.waveform').forEach(waveform => {
            if (waveform.closest('.status-active')) {
                waveform.style.opacity = '1';
            } else {
                waveform.style.opacity = '0.3';
            }
        });
    }

    showNotification(message, type = 'info') {
        // Create notification element
        const notification = document.createElement('div');
        notification.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
        notification.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
        notification.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;

        document.body.appendChild(notification);

        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (notification && notification.parentNode) {
                notification.remove();
            }
        }, 5000);
    }

    handleNewResponse(data) {
        // Update conversation status to 'responded'
        this.updateConversationStatus(data.conversation_id, 'responded');
        this.showNotification('New response received', 'success');
    }
}

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.dashboard = new CivicCommDashboard();
});

// Utility functions
function formatTimeAgo(timestamp) {
    const now = new Date();
    const time = new Date(timestamp);
    const diffInSeconds = Math.floor((now - time) / 1000);
    
    if (diffInSeconds < 60) return 'Just now';
    if (diffInSeconds < 3600) return `${Math.floor(diffInSeconds / 60)}m ago`;
    if (diffInSeconds < 86400) return `${Math.floor(diffInSeconds / 3600)}h ago`;
    return `${Math.floor(diffInSeconds / 86400)}d ago`;
}

function getConfidenceColor(score) {
    if (score >= 0.9) return 'success';
    if (score >= 0.75) return 'warning';
    return 'danger';
}

function getPriorityColor(priority) {
    switch (priority) {
        case 'urgent': return 'danger';
        case 'high': return 'warning';
        case 'normal': return 'info';
        case 'low': return 'secondary';
        default: return 'secondary';
    }
}
