# Genshin Impact Character Vault - Web App!
# Version: ULTRA SIMPLE (One request does it all!) ⚡

from flask import Flask, render_template, redirect, request, url_for, send_from_directory, jsonify
import requests
import json
import os
from datetime import datetime
import random
from werkzeug.utils import secure_filename
from ai_helper import ask_llm, LLMBusyError

# Configuration for file uploads
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB max

app = Flask(__name__)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

GIPHY_API_KEY = 'ixBKFBXAQNtlaeVu2BVeYPv7kT9PSEL3'
GIF_CACHE_FILE = 'gif_cache.json'

VIEW_COUNTS_FILE = 'view_counts.json'

def load_view_counts():
    """Load view count data from file"""
    if os.path.exists(VIEW_COUNTS_FILE):
        try:
            with open(VIEW_COUNTS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_view_counts(counts):
    """Save view count data to file"""
    with open(VIEW_COUNTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(counts, f, indent=2)

def increment_view_count(char_id):
    """
    Increment view count for a character.
    Returns the new total count.
    """
    counts = load_view_counts()
    
    # Initialize if first visit
    if char_id not in counts:
        counts[char_id] = 0
    
    # Increment!
    counts[char_id] += 1
    
    # Save immediately
    save_view_counts(counts)
    
    return counts[char_id]

@app.route('/delete/<filename>', methods=['POST'])
def delete_artwork(filename):
    """Delete an artwork and its metadata"""
    
    # Security: sanitize filename to prevent path traversal
    safe_filename = os.path.basename(filename)
    
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], safe_filename)
    meta_path = file_path + '.json'
    
    # Check if file exists before deleting
    if os.path.exists(file_path):
        os.remove(file_path)
        print(f"🗑️ Deleted image: {safe_filename}")
    
    if os.path.exists(meta_path):
        os.remove(meta_path)
        print(f"🗑️ Deleted metadata: {safe_filename}.json")
    
    return redirect('/gallery')

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    """Serve uploaded files securely"""
    uploads_dir = os.path.abspath(app.config['UPLOAD_FOLDER'])
    
    # Security: prevent path traversal attacks
    safe_path = os.path.join(uploads_dir, os.path.basename(filename))
    
    if not os.path.exists(safe_path):
        return "File not found", 404
    
    return send_from_directory(uploads_dir, filename)

@app.route('/upload', methods=['GET', 'POST'])
def upload_artwork():
    """Handle fan art uploads"""
    
    # Get all characters for dropdown
    try:
        response = requests.get('https://genshin.jmp.blue/characters/all', timeout=10)
        all_chars = response.json()
        characters = []
        for char in all_chars:
            if 'name' in char and 'vision' in char:
                characters.append({
                    'id': char.get('id', ''),
                    'name': char['name'],
                    'vision': char['vision']
                })
    except:
        characters = []
    
    message = None
    preview_url = None
    
    if request.method == 'POST':
        # Check if file was submitted
        if 'artwork' not in request.files:
            return render_template('upload.html', 
                               characters=characters, 
                               error='No file selected!')
        
        file = request.files['artwork']
        
        # If user doesn't select file
        if file.filename == '':
            return render_template('upload.html', 
                               characters=characters, 
                               error='No file selected!')
        
        if file and allowed_file(file.filename):
            # Generate unique filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = secure_filename(f"{timestamp}_{file.filename}")
            
            # Save file
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            # Get form data
            title = request.form.get('title', 'Untitled')
            character_id = request.form.get('character', 'unknown')
            description = request.form.get('description', '')
            artist = request.form.get('artist', 'Anonymous')
            
            # Save metadata (we'll use JSON for simplicity)
            metadata = {
                'filename': filename,
                'original_name': file.filename,
                'title': title,
                'character_id': character_id,
                'description': description,
                'artist': artist,
                'upload_time': datetime.now().isoformat(),
                'size_bytes': os.path.getsize(filepath)
            }
            
            # Save metadata alongside image
            meta_path = filepath + '.json'
            with open(meta_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
            
            print(f"✅ Uploaded: {filename} by {artist}")
            
            message = f"'{title}' uploaded successfully!"
            preview_url = url_for('static', filename=f'../uploads/{filename}')
            
            return render_template('upload.html', 
                               characters=characters, 
                               message=message,
                               preview_url=preview_url)
        else:
            return render_template('upload.html', 
                               characters=characters, 
                               error='Invalid file type!')
    
    return render_template('upload.html', characters=characters)


def allowed_file(filename):
    """Check if file has allowed extension"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/gallery')
def gallery():
    """Display all uploaded fan art"""
    
    artworks = []
    uploads_dir = app.config['UPLOAD_FOLDER']
    
    if os.path.exists(uploads_dir):
        # Find all JSON metadata files
        for filename in os.listdir(uploads_dir):
            if filename.endswith('.json'):
                meta_path = os.path.join(uploads_dir, filename)
                try:
                    with open(meta_path, 'r', encoding='utf-8') as f:
                        metadata = json.load(f)
                        artworks.append(metadata)
                except:
                    continue
    
    # Sort by upload time (newest first)
    artworks.sort(key=lambda x: x.get('upload_time', ''), reverse=True)
    
    return render_template('gallery.html', artworks=artworks, total=len(artworks))

@app.route('/random')
def random_character():
    """Redirect to a random character page!"""
    
    try:
        # Fetch all character IDs
        response = requests.get('https://genshin.jmp.blue/characters/all', timeout=10)
        response.raise_for_status()
        all_chars = response.json()
        
        # Pick one random character!
        lucky_char = random.choice(all_chars)
        char_id = lucky_char.get('id', lucky_char)
        
        print(f"🎲 Random character selected: {char_id}")
        
        return redirect(f'/character/{char_id}')
        
    except Exception as e:
        print(f"❌ Random error: {e}")
        return redirect('/')  # Fallback to home if error


def load_gif_cache():
    """Load cached GIF URLs from file"""
    if os.path.exists(GIF_CACHE_FILE):
        try:
            with open(GIF_CACHE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_gif_cache(cache):
    """Save GIF cache to file"""
    with open(GIF_CACHE_FILE, 'w', encoding='utf-8') as f:
        json.dump(cache, f, indent=2, ensure_ascii=False)

def get_safe_gif(char_name, char_id):
    """
    Get a GIF for character with smart searching and caching.
    Returns URL string or None.
    """
    cache = load_gif_cache()
    
    # Check cache first (don't waste API calls!)
    if char_id in cache:
        print(f"📦 Using cached GIF for {char_name}")
        return cache[char_id]
    
    # Try multiple search queries in order of specificity
    search_queries = [
        f"genshin impact {char_name} idle animation",
        f"genshin impact {char_name} official",
        f"genshin {char_name} gameplay",
        f"{char_name} genshin",  # Last resort
    ]
    
    for query in search_queries:
        try:
            print(f"🔍 Searching: '{query}'")
            
            url = f"http://api.giphy.com/v1/gifs/search?api_key={GIPHY_API_KEY}&q={query}&limit=10&rating=g"
            response = requests.get(url, timeout=5)
            response.raise_for_status()
            data = response.json()
            
            if data.get('data'):
                # Find first result that looks "safe" (basic check)
                for gif in data['data']:
                    gif_url = gif['images']['original']['url']
                    title = gif.get('title', '').lower()
                    
                    # Basic content filter - skip if title has suspicious words
                    skip_words = ['nsfw', 'ship', 'yaoi', 'bl', 'r18', 'lemon','mitya']
                    if any(word in title for word in skip_words):
                        continue
                    
                    # Save to cache immediately
                    cache[char_id] = gif_url
                    save_gif_cache(cache)
                    
                    print(f"✅ Cached GIF for {char_name}: {gif_url[:50]}...")
                    return gif_url
                    
        except Exception as e:
            print(f"⚠️ Query failed: {e}")
            continue
    
    # No good GIF found
    print(f"❌ No suitable GIF found for {char_name}")
    return None


@app.route('/')
def home():
    """Homepage: Shows ALL Genshin characters from one API call!"""
    
    print("\n" + "="*50)
    print("🎮 LOADING CHARACTERS...")
    print("="*50)
    
    try:
        # ONE request gets EVERYTHING - no loops needed!
        print("⏳ Fetching from API...")
        response = requests.get('https://genshin.jmp.blue/characters/all', timeout=30)
        response.raise_for_status()
        
        # This is already a list of full character dictionaries!
        all_data = response.json()
        print(f"✅ Got data for {len(all_data)} characters!")
        
        # Extract just what we need for display
        characters = []
        for char in all_data:
            # Each 'char' is already a dict with name, vision, rarity, etc.
            if 'name' in char and 'vision' in char:
                char_id = char.get('id', '')  # Get ID for image URL
                
                characters.append({
                    'id': char_id,
                    'name': char['name'],
                    'vision': char['vision'],
                    'rarity': char.get('rarity', 0),
                    'weapon': char.get('weapon', 'Unknown'),
                    'image': f'https://genshin.jmp.blue/characters/{char_id}/icon' if char_id else '',
                })
        
        print(f"✅ Ready to display {len(characters)} characters!")
        print("="*50 + "\n")
        
        # Get unique visions for filter dropdown
        visions = sorted(list(set(c['vision'] for c in characters)))
        
        return render_template(
            'index.html',
            characters=characters,
            total_chars=len(characters),
            visions=visions
        )
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return f"<h1>❌ Error</h1><pre>{e}</pre>", 500
      

@app.route('/character/<char_id>')
def character_detail(char_id):
    """Individual character page with full details!"""
    
    print(f"\n🎮 Loading character: {char_id}")
    
    try:
        # Fetch this character's FULL data
        url = f'https://genshin.jmp.blue/characters/{char_id}'
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        char_data = response.json()
        
        if 'name' not in char_data:
            return render_template('404.html'), 404
        
        print(f"✅ Loaded {char_data['name']}!")
        
        char_gif = get_safe_gif(char_data['name'], char_id)
        
        # Track how many times this character has been viewed!
        view_count = increment_view_count(char_id)
        print(f"👁️ This character has been viewed {view_count} times!")
        
        custom_heroes_file = 'custom_heroos.json'
        custom_hero = None

        if os.path.exists(custom_heroes_file):
            with open(custom_heroes_file, 'r', encoding='utf-8') as f:
                heroes = json.load(f)
                custom_hero = heroes.get(char_id, {}).get('filename')
        
        # Prepare data for template
        character = {
            'id': char_id,
            'name': char_data.get('name', 'Unknown'),
            'vision': char_data.get('vision', 'Unknown'),
            'rarity': char_data.get('rarity', 0),
            'weapon': char_data.get('weapon', 'Unknown'),
            'description': char_data.get('description', 'No description available.'),
            'title': char_data.get('title', ''),
            'birthday': char_data.get('birthday', 'Unknown'),
            'affiliation': char_data.get('affiliation', ''),
            
            # Images (BIG ones for detail page!)
            'splash': f'https://genshin.jmp.blue/characters/{char_id}/splash',
            'portrait': f'https://genshin.jmp.blue/characters/{char_id}/portrait',
            'icon': f'https://genshin.jmp.blue/characters/{char_id}/icon',
            'gif': char_gif or None,
            
            # Skills/Talents
            'skills': char_data.get('skillTalents', [])[:3],  # First 3 skills
            
            # Constellations
            'constellations': char_data.get('constellations', [])[:6],
            
            # NEW: View count!
            'views': view_count,
            
            'custom_hero': custom_hero,
        }
        
        return render_template(
            'character.html',
            char=character
        )
        
    except Exception as e:
        print(f"❌ Error loading {char_id}: {e}")
        # Bad character IDs also land here (the API answers 404) - pretty void page!
        return render_template('404.html'), 404
    
@app.route('/admin/cache')
def view_cache():
    """View all cached GIFs and manage them"""
    cache = load_gif_cache()
    
    # Get all character names for reference
    response = requests.get('https://genshin.jmp.blue/characters/all')
    all_chars = response.json()
    
    return render_template('cache_admin.html', 
                         cache=cache, 
                         characters=all_chars)

@app.route('/admin/cache/<char_id>/delete', methods=['POST'])
def delete_cached_gif(char_id):
    """Remove a bad GIF from cache"""
    cache = load_gif_cache()
    
    if char_id in cache:
        del cache[char_id]
        save_gif_cache(cache)
        print(f"🗑️ Deleted GIF for {char_id}")
    
    return redirect('/admin/cache')

@app.route('/admin/cache/<char_id>/refresh', methods=['POST'])
def refresh_cached_gif(char_id):
    """Force refresh a specific character's GIF"""
    cache = load_gif_cache()
    
    # Remove from cache so it re-searches
    if char_id in cache:
        del cache[char_id]
        save_gif_cache(cache)
    
    # Find character name
    response = requests.get('https://genshin.jmp.blue/characters/all')
    all_chars = response.json()
    
    char_data = None
    char_name = char_id  # fallback
    for char in all_chars:
        if char.get('id') == char_id:
            char_data = char
            char_name = char.get('name', char_id)
            break
    
    if char_data:
        new_gif = get_safe_gif(char_name, char_id)
        if new_gif:
            print(f"🔄 Refreshed GIF for {char_name}")
    
    # REDIRECT TO CHARACTER PAGE so user sees new GIF immediately!
    return redirect(f'/character/{char_id}')

@app.route('/api/gallery/<char_id>')
def get_character_gallery_api(char_id):
    """API endpoint: Get all artworks for a specific character"""
    
    uploads_dir = app.config['UPLOAD_FOLDER']
    matching_arts = []
    
    if os.path.exists(uploads_dir):
        for filename in os.listdir(uploads_dir):
            if filename.endswith('.json'):
                meta_path = os.path.join(uploads_dir, filename)
                try:
                    with open(meta_path, 'r', encoding='utf-8') as f:
                        metadata = json.load(f)
                        
                        # Check if this art belongs to requested character
                        if metadata.get('character_id') == char_id:
                            matching_arts.append(metadata)
                except:
                    continue
    
    return jsonify(matching_arts)

@app.route('/set-custom-hero', methods=['POST'])
def set_custom_hero():
    """Save user's choice of hero image for a character"""
    
    try:
        data = request.get_json()
        char_id = data.get('char_id')
        filename = data.get('filename')
        title = data.get('title', '')
        
        # Load existing custom heroes or create new dict
        custom_heroes_file = 'custom_heroos.json'
        custom_heroes = {}
        
        if os.path.exists(custom_heroes_file):
            with open(custom_heroes_file, 'r', encoding='utf-8') as f:
                custom_heroes = json.load(f)
        
        # Save this choice
        custom_heroes[char_id] = {
            'filename': filename,
            'title': title,
            'set_at': datetime.now().isoformat()
        }
        
        with open(custom_heroes_file, 'w', encoding='utf-8') as f:
            json.dump(custom_heroes, f, indent=2)
        
        print(f"⭐ Custom hero set for {char_id}: {filename}")
        
        return jsonify({'success': True})
        
    except Exception as e:
        print(f"❌ Error setting custom hero: {e}")
        return jsonify({'success': False, 'error': str(e)}, 500)

@app.route('/remove-custom-hero/<char_id>', methods=['POST'])
def remove_custom_hero(char_id):
    """Remove custom hero, revert to default"""
    
    custom_heroes_file = 'custom_heroos.json'
    
    if os.path.exists(custom_heroes_file):
        with open(custom_heroes_file, 'r', encoding='utf-8') as f:
            custom_heroes = json.load(f)
        
        if char_id in custom_heroes:
            del custom_heroes[char_id]
            
            with open(custom_heroes_file, 'w', encoding='utf-8') as f:
                json.dump(custom_heroes, f, indent=2)
            
            print(f"↩️ Removed custom hero for {char_id}")
    
    return redirect(f'/character/{char_id}')

@app.route('/downloads/<filename>')
def download_file(filename):
    """Serve files for user download"""
    
    # Clean the filename - remove any weird characters
    safe_filename = os.path.basename(filename)
    
    # Remove any trailing semicolons or HTML extensions
    safe_filename = safe_filename.replace(';', '')
    
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], safe_filename)
    
    print(f"📥 Download requested: {safe_filename}")
    
    if not os.path.exists(file_path):
        return "File not found", 404
    
    ext = os.path.splitext(safe_filename)[1]
    
    return send_from_directory(
        app.config['UPLOAD_FOLDER'],
        safe_filename,
        as_attachment=True,
        download_name=f"{os.path.splitext(safe_filename)[0]}_genshin_fanart{ext}",
        mimetype='application/octet-stream'
    )

# ==========================================
# 🤖 AI LORE TRIVIA (Milestone 4 - Step 2!)
# ==========================================

TRIVIA_CACHE_FILE = 'trivia_cache.json'

def load_trivia_cache():
    """Load cached trivia answers from file"""
    if os.path.exists(TRIVIA_CACHE_FILE):
        try:
            with open(TRIVIA_CACHE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_trivia_cache(cache):
    """Save trivia cache to file"""
    with open(TRIVIA_CACHE_FILE, 'w', encoding='utf-8') as f:
        json.dump(cache, f, indent=2, ensure_ascii=False)

@app.route('/api/trivia/<char_id>')
def get_trivia(char_id):
    """
    AI trivia endpoint! Checks the cache first, generates only on a miss.
    """
    cache = load_trivia_cache()

    # CACHE HIT - free answer, zero API calls!
    if char_id in cache:
        print(f"📦 Using cached trivia for {char_id}")
        return jsonify({'success': True, 'trivia': cache[char_id], 'cached': True})

    # CACHE MISS - generate fresh and return
    return jsonify(generate_trivia(char_id))


def generate_trivia(char_id):
    """
    Ask the AI for fresh trivia, cache it, return a JSON-ready dict.
    Used by BOTH /api/trivia (on cache miss) and the 🎲 regenerate button.
    (One function = one source of truth = no copy-paste bugs!)
    """
    # 1) Fetch the character's real name (makes the prompt smarter)
    try:
        response = requests.get(f'https://genshin.jmp.blue/characters/{char_id}', timeout=10)
        char_name = response.json().get('name', char_id)
    except:
        char_name = char_id  # if the API fails, the id ("raiden") still works fine

    # 2) The prompt is a CONTRACT: ask for EXACTLY the format we will parse
    prompt = (
        f"Give exactly 3 short fun lore facts about {char_name} from Genshin Impact. "
        f"Put each fact on its own line. Do not number them. No other text."
    )

    # 3) Ask our AI messenger (Gemini -> Groq -> pretty error)
    try:
        trivia_text = ask_llm(prompt)
    except LLMBusyError as e:
        return {'success': False, 'message': str(e)}

    # 4) Chop the big text answer into a clean list of facts
    facts = []
    for line in trivia_text.strip().split('\n'):
        line = line.strip()
        # Remove leading numbers if the AI added them anyway ("1. blah" -> "blah")
        line = line.lstrip('0123456789.).- ')
        if line:
            facts.append(line)

    # 5) Save to cache so this character is free forever after
    cache = load_trivia_cache()
    cache[char_id] = facts
    save_trivia_cache(cache)
    print(f"✅ Trivia generated & cached for {char_name} ({len(facts)} facts)")

    return {'success': True, 'trivia': facts, 'cached': False}


@app.route('/api/trivia/<char_id>/regenerate', methods=['POST'])
def regenerate_trivia(char_id):
    """
    🎲 The reroll button! Throw away the cached facts and ask again.
    Same trick as your GIF refresh in /admin/cache.
    """
    cache = load_trivia_cache()

    if char_id in cache:
        del cache[char_id]
        save_trivia_cache(cache)
        print(f"🎲 Threw away old trivia for {char_id}")

    return jsonify(generate_trivia(char_id))


# ==========================================
# 💬 ROLEPLAY CHAT (Milestone 4 - Step 3!)
# ==========================================

@app.route('/api/chat/<char_id>', methods=['POST'])
def chat_with_character(char_id):
    """
    Roleplay chat endpoint! The AI answers AS the character.
    Receives JSON: { "message": "hi!", "history": [{"role": "user", "content": "..."}, ...] }
    Returns JSON:  { "success": true, "reply": "greetings, traveler..." }
    """
    data = request.get_json()

    user_message = (data.get('message') or '').strip()
    history = data.get('history', [])

    # No empty messages allowed!
    if not user_message:
        return jsonify({'success': False, 'message': 'Empty message!'})

    # 1) Fetch the character's real data - this becomes their SOUL
    try:
        response = requests.get(f'https://genshin.jmp.blue/characters/{char_id}', timeout=10)
        char_data = response.json()
        char_name = char_data.get('name', char_id)
        title = char_data.get('title', '')
        vision = char_data.get('vision', '')
        description = char_data.get('description', '')
    except:
        char_name, title, vision, description = char_id, '', '', ''

    # 2) The system prompt: hidden instructions the user never sees
    system_prompt = (
        f"You are {char_name} from Genshin Impact. "
        f"Your title: {title}. Your element: {vision}. "
        f"Your background: {description} "
        "Stay fully in character at all times. Reply in 1-3 short sentences "
        "with your own speech style and personality. "
        "Never mention being an AI, a model, or an assistant. "
        "Keep everything family-friendly."
    )

    # 3) Keep only the last 12 messages - smaller requests = faster + cheaper
    recent_history = history[-12:]

    # 4) Ask the messenger, passing the soul AND the story so far
    try:
        reply = ask_llm(user_message, system=system_prompt, history=recent_history)
    except LLMBusyError as e:
        return jsonify({'success': False, 'message': str(e)})

    print(f"💬 {char_name} replied to: '{user_message[:40]}'")

    return jsonify({'success': True, 'reply': reply})


# ==========================================
# 🌌 PRETTY 404 PAGE (Glow-up!)
# ==========================================

@app.errorhandler(404)
def page_not_found(e):
    """Any unknown URL gets the pretty void page instead of an ugly error"""
    return render_template('404.html'), 404


if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
    print(f"📁 Created {UPLOAD_FOLDER} folder")

if __name__ == '__main__':
    print("""
╔═══════════════════════════════════════╗
║   🎮 GENSHIN VAULT SERVER             ║
║   Open: http://127.0.0.1:5000       ║
╚═══════════════════════════════════════╝
    """)
    
    app.run(debug=True, port=5000)