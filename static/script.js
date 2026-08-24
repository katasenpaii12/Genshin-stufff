// Store all character data for searching
let allCharacters = [];

// When page loads, collect character data from DOM
document.addEventListener('DOMContentLoaded', function() {
    console.log('✅ Page loaded!');

    // Collect all character info into array
    const cards = document.querySelectorAll('.character-card');
    cards.forEach(card => {
        allCharacters.push({
            name: card.dataset.name,
            vision: card.dataset.vision,
            rarity: card.dataset.rarity,
            element: card // reference to DOM element
        });
    });

    console.log(`📦 Indexed ${allCharacters.length} characters`);
});

// Show dropdown when user types in search
function showSearchDropdown() {
    const searchTerm = document.getElementById('search-input').value.toLowerCase();
    const dropdown = document.getElementById('search-dropdown');

    // Clear previous results
    dropdown.innerHTML = '';

    if (searchTerm.length < 1) {
        dropdown.style.display = 'none';
        return;
    }

    // Find matching characters
    const matches = allCharacters.filter(char =>
        char.name.includes(searchTerm)
    );

    if (matches.length === 0) {
        dropdown.style.display = 'none';
        return;
    }

    // Show max 8 results
    matches.slice(0, 8).forEach(char => {
        const div = document.createElement('div');
        div.className = 'dropdown-item';
        div.innerHTML = `
            <span class="dropdown-icon">🎭</span>
            <span class="dropdown-name">${char.element.querySelector('.char-name').textContent}</span>
            <span class="dropdown-vision vision-${char.vision}">${char.vision}</span>
        `;

        div.onclick = () => selectCharacter(char);
        dropdown.appendChild(div);
    });

    dropdown.style.display = 'block';
}

// When user clicks a dropdown item
function selectCharacter(char) {
    document.getElementById('search-input').value = char.element.querySelector('.char-name').textContent;
    document.getElementById('search-dropdown').style.display = 'none';

    // Hide all cards except selected one
    applyFilters();
}

// Apply vision/rarity filters AND search selection
// function applyFilters() {
//     const visionFilter = document.getElementById('vision-select').value;
//     const rarityFilter = document.getElementById('rarity-select').value;
//     const searchTerm = document.getElementById('search-input').value.toLowerCase();

//     const cards = document.querySelectorAll('.character-card');
//     let visibleCount = 0;

//     cards.forEach(card => {
//         const vision = card.dataset.vision;
//         const rarity = card.dataset.rarity;
//         const name = card.dataset.name;

//         let showCard = true;

//         // Check vision filter
//         if (visionFilter !== 'all' && vision !== visionFilter) {
//             showCard = false;
//         }

//         // Check rarity filter
//         if (rarityFilter !== 'all' && rarity !== rarityFilter) {
//             showCard = false;
//         }

//         // Check search (if something is typed)
//         if (searchTerm.length > 0 && !name.includes(searchTerm)) {
//             showCard = false;
//         }

//         // Show or hide
//         card.style.display = showCard ? '' : 'none';
//         if (showCard) visibleCount++;
//     });

//     // Update count
//     document.getElementById('visible-count').textContent = visibleCount;

//     // NEW: toggle the "no results" message and the grid itself
//     const noResults = document.getElementById('no-results');
//     const grid = document.getElementById('character-grid');
//     if (visibleCount === 0) {
//         noResults.style.display = 'block';
//         grid.style.display = 'none';
//     } else {
//         noResults.style.display = 'none';
//         grid.style.display = 'grid';
//     }
// }

// NEW: this was called by the Reset button but never actually existed!
function resetFilters() {
    document.getElementById('search-input').value = '';
    document.getElementById('vision-select').value = 'all';
    document.getElementById('rarity-select').value = 'all';
    document.getElementById('search-dropdown').style.display = 'none';
    applyFilters();
}

function resetAllFilters() {
    // Clear search input
    document.getElementById('search-input').value = '';
    
    // Hide dropdown if open
    document.getElementById('search-dropdown').style.display = 'none';
    
    // Reset dropdowns to "all"
    document.getElementById('vision-select').value = 'all';
    document.getElementById('rarity-select').value = 'all';
    
    // Remove active states from buttons (if you add them later)
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    
    // Show ALL cards
    const cards = document.querySelectorAll('.character-card');
    let visibleCount = 0;
    
    cards.forEach(card => {
        card.style.display = '';  // Show all!
        visibleCount++;
    });
    
    // Update count
    document.getElementById('visible-count').textContent = visibleCount;
    
    // Hide no-results message
    document.getElementById('no-results').style.display = 'none';
    
    // Visual feedback
    const resetBtn = document.querySelector('.reset-all-btn');
    if (resetBtn) {
        resetBtn.textContent = '✅ Done!';
        setTimeout(() => {
            resetBtn.textContent = '🔄 Reset';
        }, 1000);
    }
}

// Also update your existing applyFilters to use this
function applyFilters() {
    const visionFilter = document.getElementById('vision-select').value;
    const rarityFilter = document.getElementById('rarity-select').value;
    const searchTerm = document.getElementById('search-input').value.toLowerCase();
    
    const cards = document.querySelectorAll('.character-card');
    let visibleCount = 0;
    
    cards.forEach(card => {
        const vision = card.dataset.vision;
        const rarity = card.dataset.rarity;
        const name = card.dataset.name;
        
        let showCard = true;
        
        if (visionFilter !== 'all' && vision !== visionFilter) {
            showCard = false;
        }
        
        if (rarityFilter !== 'all' && rarity !== rarityFilter) {
            showCard = false;
        }
        
        if (searchTerm.length > 0 && !name.includes(searchTerm)) {
            showCard = false;
        }
        
        card.style.display = showCard ? '' : 'none';
        if (showCard) visibleCount++;
    });
    
    document.getElementById('visible-count').textContent = visibleCount;
    document.getElementById('no-results').style.display = 
        visibleCount === 0 ? 'block' : 'none';
}

// Close dropdown when clicking outside
document.addEventListener('click', function(e) {
    const searchWrapper = document.querySelector('.search-wrapper');
    if (!searchWrapper.contains(e.target)) {
        document.getElementById('search-dropdown').style.display = 'none';
    }
});