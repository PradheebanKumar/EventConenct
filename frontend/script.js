const API_BASE_URL = "http://127.0.0.1:8000";

// --- State Management ---
let savedEvents = JSON.parse(localStorage.getItem('savedEvents')) || [];
let allEventsCache = []; // Cache for All Events page

// --- Initialization ---
document.addEventListener('DOMContentLoaded', () => {
    updateSavedCount();
    
    // Page Router
    const pageType = document.title.includes("All Events") ? "all-events" : 
                     document.title.includes("Saved") ? "saved-events" : "discover";
    
    if (pageType === 'discover') initDiscoverPage();
    else if (pageType === 'all-events') initAllEventsPage();
    else if (pageType === 'saved-events') initSavedPage();
});

// --- Discover Page Logic ---
function initDiscoverPage() {
    const form = document.getElementById('search-form');
    const input = document.getElementById('project-input');
    const chips = document.querySelectorAll('.chip');
    const clearBtn = document.getElementById('clear-btn');
    const resultsState = document.getElementById('results-state');
    
    // Handle Interest Selection
    let selectedInterests = [];
    chips.forEach(chip => {
        chip.addEventListener('click', () => {
            const val = chip.getAttribute('data-value');
            if (selectedInterests.includes(val)) {
                selectedInterests = selectedInterests.filter(i => i !== val);
                chip.classList.remove('selected');
            } else {
                if (selectedInterests.length >= 3) {
                    alert('You can only select up to 3 interests.');
                    return;
                }
                selectedInterests.push(val);
                chip.classList.add('selected');
            }
        });
    });

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const query = input.value.trim();
        if (!query) return;

        showLoading(true);
        resultsState.classList.remove('hidden');

        try {
            const res = await fetch(`${API_BASE_URL}/recommend`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ 
                    project_title: query,
                    interests: selectedInterests
                })
            });

            if (!res.ok) throw new Error("API Error");
            const data = await res.json();
            renderEvents(data.recommendations, true);
        } catch (error) {
            console.error(error);
            showError("Failed to fetch matches. Is the backend running?");
        } finally {
            showLoading(false);
        }
    });

    clearBtn.addEventListener('click', () => {
        resultsState.classList.add('hidden');
        input.value = '';
        selectedInterests = [];
        chips.forEach(c => c.classList.remove('selected'));
    });
}

// --- All Events Page Logic ---
async function initAllEventsPage() {
    const filterSelect = document.getElementById('filter-type');
    showLoading(true);
    
    try {
        const res = await fetch(`${API_BASE_URL}/events`);
        if (!res.ok) throw new Error("API Error");
        const data = await res.json();
        
        allEventsCache = data.events;
        document.getElementById('total-events-count').textContent = allEventsCache.length;
        renderEvents(allEventsCache, false);
        
        // Setup filtering
        filterSelect.addEventListener('change', (e) => {
            const val = e.target.value;
            if (val === 'all') {
                renderEvents(allEventsCache, false);
            } else {
                const filtered = allEventsCache.filter(ev => ev.type === val);
                renderEvents(filtered, false);
            }
        });
        
    } catch (error) {
        console.error(error);
        showError("Failed to fetch events from database.");
    } finally {
        showLoading(false);
    }
}

// --- Saved Page Logic ---
function initSavedPage() {
    document.getElementById('total-saved-count').textContent = savedEvents.length;
    
    if (savedEvents.length === 0) {
        document.getElementById('no-saved-message').classList.remove('hidden');
        document.getElementById('results-container').innerHTML = '';
    } else {
        document.getElementById('no-saved-message').classList.add('hidden');
        renderEvents(savedEvents, false);
    }
}


// --- Core UI Functions ---

function showLoading(show) {
    const spinner = document.getElementById('loading');
    const errorMsg = document.getElementById('error-message');
    const container = document.getElementById('results-container');
    
    if (show) {
        spinner.classList.remove('hidden');
        errorMsg.classList.add('hidden');
        container.innerHTML = '';
    } else {
        spinner.classList.add('hidden');
    }
}

function showError(msg) {
    const errorMsg = document.getElementById('error-message');
    errorMsg.textContent = msg;
    errorMsg.classList.remove('hidden');
}

function renderEvents(events, isAIResult = false) {
    const container = document.getElementById('results-container');
    container.innerHTML = '';
    
    if (!events || events.length === 0) {
        container.innerHTML = '<p style="grid-column: 1/-1; text-align: center; color: var(--text-muted);">No events found.</p>';
        return;
    }

    events.forEach(ev => {
        const isSaved = savedEvents.some(s => s.id === ev.id);
        const saveIconClass = isSaved ? 'ph-fill ph-bookmark saved' : 'ph ph-bookmark-simple';
        
        let aiBadgeHTML = '';
        if (isAIResult && ev.label) {
            const safeLabel = ev.label.replace(' ', '.'); // for CSS selection
            aiBadgeHTML = `<div class="smart-label label-${safeLabel}">${ev.label} (${ev.score}%)</div>`;
        }

        const tagsHTML = (ev.tags && ev.tags.length > 0) 
            ? ev.tags.map(t => `<span style="font-size: 0.75rem; color: var(--text-muted);">#${t}</span>`).join(' ') 
            : '';

        const card = document.createElement('div');
        card.className = 'event-card animate-fade-in';
        card.innerHTML = `
            <div class="card-header">
                <div>
                    <span class="event-type">${ev.type || 'Event'}</span>
                </div>
                ${aiBadgeHTML}
            </div>
            
            <h3 class="event-title">${ev.title}</h3>
            <p class="event-desc">${ev.description ? ev.description.substring(0, 100) + '...' : 'No description available.'}</p>
            
            <div style="margin-bottom: 0.5rem;">${tagsHTML}</div>
            
            <div class="event-meta">
                <div class="meta-item">
                    <i class="ph ph-map-pin"></i> ${ev.city || 'Online'}
                </div>
                <div class="meta-item">
                    <i class="ph ph-calendar-blank"></i> ${ev.date || 'TBD'}
                </div>
            </div>
            
            <div class="card-footer">
                <a href="${ev.link}" target="_blank" class="btn-link">View Details <i class="ph ph-arrow-up-right"></i></a>
                <button class="btn-icon" title="${isSaved ? 'Remove from Saved' : 'Save Event'}" onclick='toggleSave(${JSON.stringify(ev).replace(/'/g, "&#39;")})'>
                    <i class="${saveIconClass}" id="icon-${ev.id}"></i>
                </button>
            </div>
        `;
        container.appendChild(card);
    });
}

// --- Save Functionality Engine ---
window.toggleSave = function(eventObj) {
    const index = savedEvents.findIndex(ev => ev.id === eventObj.id);
    const icon = document.getElementById(`icon-${eventObj.id}`);
    
    if (index === -1) {
        // Not saved, so save it
        savedEvents.push(eventObj);
        icon.className = 'ph-fill ph-bookmark saved';
    } else {
        // Already saved, so remove it
        savedEvents.splice(index, 1);
        icon.className = 'ph ph-bookmark-simple';
        
        // If we're on the saved page, we should instantly remove the card
        if (document.title.includes("Saved")) {
            initSavedPage(); 
        }
    }
    
    localStorage.setItem('savedEvents', JSON.stringify(savedEvents));
    updateSavedCount();
}

function updateSavedCount() {
    const counts = document.querySelectorAll('#saved-count');
    counts.forEach(c => c.textContent = `(${savedEvents.length})`);
}