function toggleHeroImage(type) {
    const gifImg = document.querySelector('.hero-gif');
    const portraitImg = document.getElementById('fallback-portrait');
    const btnGif = document.getElementById('btn-gif');
    const btnPortrait = document.getElementById('btn-portrait');
    
    if (type === 'gif') {
        // Show GIF, hide portrait
        if (gifImg) gifImg.style.display = 'block';
        if (portraitImg) portraitImg.style.display = 'none';
        
        // Update buttons
        btnGif.classList.add('active');
        btnPortrait.classList.remove('active');
        
    } else if (type === 'portrait') {
        // Show portrait, hide GIF
        if (gifImg) gifImg.style.display = 'none';
        if (portraitImg) {
            portraitImg.style.display = 'block';
            portraitImg.classList.remove('hidden-initially');
        }
        
        // Update buttons
        btnGif.classList.remove('active');
        btnPortrait.classList.add('active');
    }
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    // If there's no GIF, hide toggle buttons
    const toggleDiv = document.querySelector('.hero-toggle');
    const gifImg = document.querySelector('.hero-gif');
    
    if (!gifImg && toggleDiv) {
        toggleDiv.style.display = 'none';
    }
});

// ==========================================
// MODAL FUNCTIONALITY
// ==========================================

let currentCharId = null;

function openGalleryModal(charId) {
    currentCharId = charId;
    
    // Update modal title
    document.getElementById('modal-char-name').textContent = charId.charAt(0).toUpperCase() + charId.slice(1);
    
    // Show modal
    const modal = document.getElementById('galleryModal');
    modal.classList.add('active');
    
    // Prevent body scrolling
    document.body.style.overflow = 'hidden';
    
    // Load artworks for this character
    loadCharacterArts(charId);
}

function closeGalleryModal() {
    const modal = document.getElementById('galleryModal');
    modal.classList.remove('active');
    
    // Restore body scrolling
    document.body.style.overflow = '';
    
    currentCharId = null;
}

// Close modal when clicking outside
document.getElementById('galleryModal').addEventListener('click', function(e) {
    if (e.target === this) {
        closeGalleryModal();
    }
});

// Close modal with Escape key
document.addEventListener('keydown', function(e) {
    if (e.key === 'Escape') {
        closeGalleryModal();
    }
});

async function loadCharacterArts(charId) {
    const grid = document.getElementById('modalArtGrid');
    
    // Show loading state
    grid.innerHTML = `
        <div style="grid-column: 1/-1; text-align: center; padding: 40px; color: #94a3b8;">
            <div class="loader" style="
                display: inline-block;
                width: 40px;
                height: 40px;
                border: 4px solid #ec4899;
                border-top-color: transparent;
                border-right-color: transparent;
                border-radius: 50%;
                animation: spin 1s linear infinite;
            "></div>
            <p style="margin-top: 15px;">Loading {{ charId }}'s fan art...</p>
        </div>
    `;
    
    try {
        // Fetch all artworks from our gallery API
        const response = await fetch('/api/gallery/' + charId);
        const data = await response.json();
        
        if (data.error || data.length === 0) {
            grid.innerHTML = `
                <div style="grid-column: 1/-1; text-align: center; padding: 40px; color: #94a3b8;">
                    <div style="font-size: 3rem;">🖼️</div>
                    <p>No fan art found for this character yet!</p>
                    <br>
                    <a href="/upload" style="color: #ec4899; text-decoration: none;">
                        ✨ Be the first to upload!
                    </a>
                </div>
            `;
            return;
        }
        
        // Render artwork cards
        grid.innerHTML = data.map(art => `
            <div class="modal-art-card" data-filename="${art.filename}" data-title="${art.title}">
                <img src="/uploads/${art.filename}" alt="${art.title}" loading="lazy">
                
                <div class="art-actions-overlay">
                    <button class="action-btn btn-download" onclick="downloadArt('${art.filename}', '${art.title}')">
                        ⬇️ Download
                    </button>
                    <button class="action-btn btn-set-hero" onclick="setAsHero('${art.filename}', '${art.title}', this)">
                        ⭐ Set as Hero
                    </button>
                </div>
            </div>
        `).join('');
        
    } catch (error) {
        console.error('Error loading arts:', error);
        grid.innerHTML = `
            <div style="grid-column: 1/-1; text-align: center; padding: 40px; color: #ef4444;">
                <p>Error loading gallery 😢</p>
            </div>
        `;
    }
}

async function setAsHero(filename, title, buttonElement) {
    if (!confirm(`Set "${title}" as the hero image for ${currentCharId}?`)) {
        return;
    }
    
    try {
        const response = await fetch('/set-custom-hero', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                char_id: currentCharId,
                filename: filename,
                title: title
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            // Visual feedback
            buttonElement.classList.add('is-active');
            buttonElement.innerHTML = '✓ Saved!';
            
            // Show success message
            setTimeout(() => {
                closeGalleryModal();
                location.reload(); // Reload page to show new hero
            }, 1000);
            
        } else {
            alert('Failed to save: ' + result.error);
        }
        
    } catch (error) {
        console.error('Error setting hero:', error);
        alert('Something went wrong!');
    }
}

function downloadArt(filename, title) {
    // Create temporary link and trigger download
    const link = document.createElement('a');
    link.href = `/downloads/${filename}`;
    link.download = `${title}_genshin_fanart`;
    link.click();
}

// ==========================================
// AI LORE TRIVIA (Milestone 4!)
// ==========================================

async function loadTrivia(charId, regenerate = false) {
    const box = document.getElementById('trivia-box');
    const btn = document.getElementById('trivia-btn');

    // 1) Show loading state & disable the button (prevents double-clicks!)
    btn.disabled = true;
    btn.innerHTML = regenerate ? '🎲 Rolling the dice...' : '🔮 Summoning lore...';
    box.innerHTML = '<p class="trivia-loading">The Archons are thinking... ⏳</p>';

    try {
        // 2) GET for normal loads, POST to /regenerate for rerolls
        //    (reading = GET, changing server data = POST - the REST rule!)
        const url = regenerate
            ? '/api/trivia/' + charId + '/regenerate'
            : '/api/trivia/' + charId;

        const response = await fetch(url, { method: regenerate ? 'POST' : 'GET' });
        const data = await response.json();

        // 3) Check the contract: did the backend say success or "resting"?
        if (!data.success) {
            // Both AI providers are out of quota - show the pretty message
            box.innerHTML = `<p class="trivia-resting">😴 ${data.message}</p>`;
            return;
        }

        // 4) Turn the list of facts into <li> items + add the reroll button
        const items = data.trivia.map(fact => `<li>${fact}</li>`).join('');

        box.innerHTML = `
            <ul class="trivia-list">
                ${items}
            </ul>
            <div class="trivia-actions">
                <span class="trivia-note">${data.cached ? '📦 Loaded from cache' : '🤖 Fresh from the AI'}</span>
                <button onclick="loadTrivia('${charId}', true)" class="trivia-reroll-btn">🎲 New facts</button>
            </div>
        `;

    } catch (error) {
        console.error('Trivia error:', error);
        box.innerHTML = '<p class="trivia-resting">😢 Something went wrong - try again!</p>';

    } finally {
        // 5) ALWAYS re-enable the button, even if we failed
        btn.disabled = false;
        btn.innerHTML = '✨ Reveal Lore Trivia';
    }
}

// ==========================================
// 💬 ROLEPLAY CHAT (Milestone 4!)
// ==========================================

// The story so far - lives in the BROWSER (the server is stateless!)
let chatHistory = [];

async function sendChatMessage(charId) {
    const input = document.getElementById('chat-input');
    const btn = document.getElementById('chat-send-btn');
    const message = input.value.trim();

    // Ignore empty sends
    if (!message) return;

    // Remove the welcome hint on first message
    const welcome = document.getElementById('chat-welcome');
    if (welcome) welcome.remove();

    // 1) Show the user's bubble & add the message to the story
    addChatBubble(message, 'user');
    chatHistory.push({ role: 'user', content: message });

    // 2) "Thinking" bubble + lock the inputs (no double-sends!)
    input.value = '';
    input.disabled = true;
    btn.disabled = true;
    const thinking = addChatBubble('...', 'ai thinking');

    try {
        // 3) Ship the new message + the WHOLE story to our route
        const response = await fetch('/api/chat/' + charId, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: message, history: chatHistory })
        });
        const data = await response.json();

        thinking.remove();  // bye bye "..." bubble

        if (!data.success) {
            // Both providers tired - pretty message, and ROLL BACK the story
            addChatBubble('😴 ' + data.message, 'ai resting');
            chatHistory.pop();  // take the unanswered message back out!

        } else {
            // 4) Success: show the reply & grow the story
            addChatBubble(data.reply, 'ai');
            chatHistory.push({ role: 'assistant', content: data.reply });
        }

    } catch (error) {
        console.error('Chat error:', error);
        thinking.remove();
        addChatBubble('😢 Something went wrong - try again!', 'ai');
        chatHistory.pop();  // roll back here too

    } finally {
        // 5) Always unlock and put the cursor back in the box
        input.disabled = false;
        btn.disabled = false;
        input.focus();
    }
}

function addChatBubble(text, who) {
    const box = document.getElementById('chat-box');
    const div = document.createElement('div');

    div.className = 'chat-msg ' + who;
    // textContent (not innerHTML!) = user text can NEVER inject HTML. Safe by default.
    div.textContent = text;

    box.appendChild(div);
    box.scrollTop = box.scrollHeight;  // classic chat auto-scroll

    return div;
}

// ==========================================
// ✨ SCROLL-REVEAL (Glow-up)
// Sections slide up when scrolled into view.
// ==========================================

// 1) Flag the page FIRST - CSS only hides sections when this flag exists
document.body.classList.add('scroll-reveal-on');

// 2) IntersectionObserver = the browser's built-in "is this on screen?" watcher
if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
            if (entry.isIntersecting) {
                entry.target.classList.add('revealed');
                observer.unobserve(entry.target);   // reveal once, then stop watching
            }
        });
    }, { threshold: 0.1 });

    document.querySelectorAll('.info-section').forEach((section) => {
        observer.observe(section);
    });
} else {
    // Ancient browser: just show everything immediately
    document.querySelectorAll('.info-section').forEach((s) => s.classList.add('revealed'));
}