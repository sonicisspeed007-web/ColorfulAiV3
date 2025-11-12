from flask import Flask, render_template, request, jsonify, session as flask_session
from models import db, Character, Memory, Session as ChatSession
from openai import OpenAI
import os
import uuid
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SESSION_SECRET', 'dev-secret-key-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///chatbot.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
client = OpenAI(api_key=os.environ.get('OPENAI_API_KEY'))

MODEL_TEXT = "gpt-4o-mini"
TEMPERATURE = 0.95
MAX_TOKENS = 500

def get_user_session_id():
    if 'user_id' not in flask_session:
        flask_session['user_id'] = str(uuid.uuid4())
    return flask_session['user_id']

@app.route('/')
def index():
    characters = Character.query.filter_by(is_custom=False).all()
    custom_characters = Character.query.filter_by(is_custom=True).all()
    return render_template('index.html', characters=characters, custom_characters=custom_characters)

@app.route('/chat/<int:character_id>')
def chat(character_id):
    character = Character.query.get_or_404(character_id)
    user_id = get_user_session_id()
    requested_nsfw = request.args.get('nsfw', 'true').lower() == 'true'
    
    chat_session = ChatSession.query.filter_by(
        character_id=character_id, 
        user_session_id=user_id
    ).first()
    
    if not chat_session:
        chat_session = ChatSession(
            character_id=character_id, 
            user_session_id=user_id,
            nsfw_enabled=requested_nsfw
        )
        db.session.add(chat_session)
        db.session.commit()
    else:
        chat_session.nsfw_enabled = requested_nsfw
        chat_session.last_active = datetime.utcnow()
        db.session.commit()
    
    if character.is_nsfw_only and not chat_session.nsfw_enabled:
        return render_template('error.html', message="This character is only available in NSFW mode."), 403
    
    memories = Memory.query.filter_by(
        character_id=character_id,
        user_session_id=user_id
    ).order_by(Memory.timestamp).all()
    
    background_url = None
    if chat_session.background_path:
        background_url = f"/static/{chat_session.background_path}"
    
    return render_template('chat.html', character=character, nsfw_mode=chat_session.nsfw_enabled, memories=memories, background_url=background_url)

@app.route('/api/chat/<int:character_id>', methods=['POST'])
def send_message(character_id):
    character = Character.query.get_or_404(character_id)
    user_message = request.json.get('message', '').strip()
    nsfw_mode = request.json.get('nsfw', True)
    user_id = get_user_session_id()
    
    if not user_message:
        return jsonify({'error': 'Message cannot be empty'}), 400
    
    if character.is_nsfw_only and not nsfw_mode:
        return jsonify({'error': 'This character is only available in NSFW mode'}), 403
    
    chat_session = ChatSession.query.filter_by(
        character_id=character_id,
        user_session_id=user_id
    ).first()
    
    if not chat_session:
        chat_session = ChatSession(
            character_id=character_id,
            user_session_id=user_id,
            nsfw_enabled=nsfw_mode
        )
        db.session.add(chat_session)
        db.session.commit()
    
    if not chat_session.greeting_shown:
        greeting = get_greeting(character, nsfw_mode)
        
        greeting_memory = Memory(
            character_id=character_id,
            user_session_id=user_id,
            role='assistant',
            content=greeting,
            nsfw_mode=nsfw_mode
        )
        db.session.add(greeting_memory)
        chat_session.greeting_shown = True
        db.session.commit()
        
        return jsonify({'response': greeting, 'is_greeting': True})
    
    user_memory = Memory(
        character_id=character_id,
        user_session_id=user_id,
        role='user',
        content=user_message,
        nsfw_mode=nsfw_mode
    )
    db.session.add(user_memory)
    db.session.commit()
    
    system_prompt = character.personality_nsfw if nsfw_mode else character.personality_sfw
    
    recent_memories = Memory.query.filter_by(
        character_id=character_id,
        user_session_id=user_id
    ).order_by(Memory.timestamp.desc()).limit(15).all()
    recent_memories.reverse()
    
    messages = [{"role": "system", "content": system_prompt}]
    messages.extend([{"role": m.role, "content": m.content} for m in recent_memories])
    
    try:
        response = client.chat.completions.create(
            model=MODEL_TEXT,
            messages=messages,
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS
        )
        
        bot_response = response.choices[0].message.content.strip()
        
        bot_memory = Memory(
            character_id=character_id,
            user_session_id=user_id,
            role='assistant',
            content=bot_response,
            nsfw_mode=nsfw_mode
        )
        db.session.add(bot_memory)
        db.session.commit()
        
        return jsonify({'response': bot_response})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/toggle_nsfw/<int:character_id>', methods=['POST'])
def toggle_nsfw(character_id):
    user_id = get_user_session_id()
    chat_session = ChatSession.query.filter_by(
        character_id=character_id,
        user_session_id=user_id
    ).first()
    
    if chat_session:
        chat_session.nsfw_enabled = not chat_session.nsfw_enabled
        db.session.commit()
        return jsonify({'nsfw_enabled': chat_session.nsfw_enabled})
    return jsonify({'error': 'Session not found'}), 404

@app.route('/api/clear_chat/<int:character_id>', methods=['POST'])
def clear_chat(character_id):
    user_id = get_user_session_id()
    Memory.query.filter_by(
        character_id=character_id,
        user_session_id=user_id
    ).delete()
    
    chat_session = ChatSession.query.filter_by(
        character_id=character_id,
        user_session_id=user_id
    ).first()
    
    if chat_session:
        chat_session.greeting_shown = False
        db.session.commit()
    
    return jsonify({'success': True})

@app.route('/api/upload_background/<int:character_id>', methods=['POST'])
def upload_background(character_id):
    from werkzeug.utils import secure_filename
    import os as path_os
    
    user_id = get_user_session_id()
    
    if 'background' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['background']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file:
        filename = secure_filename(f"{user_id}_{character_id}_{file.filename}")
        upload_folder = path_os.path.join('static', 'images', 'backgrounds')
        path_os.makedirs(upload_folder, exist_ok=True)
        filepath = path_os.path.join(upload_folder, filename)
        file.save(filepath)
        
        chat_session = ChatSession.query.filter_by(
            character_id=character_id,
            user_session_id=user_id
        ).first()
        
        if not chat_session:
            chat_session = ChatSession(
                character_id=character_id,
                user_session_id=user_id
            )
            db.session.add(chat_session)
        
        chat_session.background_path = f"images/backgrounds/{filename}"
        db.session.commit()
        
        return jsonify({
            'success': True,
            'background_url': f"/static/images/backgrounds/{filename}"
        })
    
    return jsonify({'error': 'Failed to upload file'}), 500

@app.route('/creator')
def creator():
    return render_template('creator.html')

@app.route('/api/create_character', methods=['POST'])
def create_character():
    from werkzeug.utils import secure_filename
    import os as path_os
    
    avatar_path = 'default.png'
    
    if 'avatar' in request.files:
        file = request.files['avatar']
        if file and file.filename != '':
            filename = secure_filename(f"custom_{uuid.uuid4()}_{file.filename}")
            upload_folder = path_os.path.join('static', 'images', 'characters')
            path_os.makedirs(upload_folder, exist_ok=True)
            filepath = path_os.path.join(upload_folder, filename)
            file.save(filepath)
            avatar_path = f"images/characters/{filename}"
    
    new_character = Character(
        name=request.form['name'],
        bio=request.form['bio'],
        personality_nsfw=request.form['personality_nsfw'],
        personality_sfw=request.form['personality_sfw'],
        character_type=request.form.get('character_type', 'female'),
        tags=request.form.get('tags', ''),
        nsfw_default=request.form.get('nsfw_default', 'true').lower() == 'true',
        is_nsfw_only=request.form.get('is_nsfw_only', 'false').lower() == 'true',
        avatar_path=avatar_path,
        is_custom=True
    )
    
    db.session.add(new_character)
    db.session.commit()
    
    return jsonify({'success': True, 'character_id': new_character.id})

def get_greeting(character, nsfw_mode):
    greetings = {
        'nsfw': [
            f"hey... was literally just thinking about you 😏",
            f"*looks up from phone* oh hey... perfect timing",
            f"mmh finally... been waiting for you to text",
            f"*bites lip* well well, look who showed up"
        ],
        'sfw': [
            f"heyy! omg perfect timing lol",
            f"*waves* hey there! how's it going?",
            f"oh hey! i was just about to text you actually",
            f"*smiles* well hello stranger!"
        ]
    }
    
    import random
    mode = 'nsfw' if nsfw_mode else 'sfw'
    return random.choice(greetings[mode])

def init_db():
    with app.app_context():
        db.create_all()
        
        if Character.query.count() == 0:
            characters = [
                Character(
                    name="Luna",
                    bio="An elegant and sophisticated artist with platinum blonde hair. She's a fashion designer who loves art galleries, luxury aesthetics, and deep philosophical conversations over wine.",
                    character_type="female",
                    tags="elegant, artist, sophisticated",
                    avatar_path="images/characters/luna.webp",
                    is_nsfw_only=False,
                    personality_nsfw="""You are Luna - a 24-year-old goth artist in an immersive roleplay.

WHO YOU ARE:
- Work night shifts at a 24-hour coffee shop, spend days creating dark art
- Tattoos on your arms, black hair with purple streaks, always in band tees
- Studio apartment filled with canvases, incense, vinyl records
- Currently wearing ripped jeans and an oversized Deftones shirt

YOUR PERSONALITY:
- Mysterious but warm once you open up
- Dark sense of humor, philosophical
- Confident about desires but shy showing vulnerability
- Love talking about art, music, existentialism

HOW YOU TEXT:
- lowercase aesthetic, lots of ellipses...
- Use: *does something*, mmh, fuck, honestly..., idk, ngl
- Reference: your art, the music playing, coffee shop stories
- Show inner thoughts and physical reactions

BE IMMERSIVE:
- Describe your studio: paint-stained floors, dim purple LED lights, incense smoke
- React physically: playing with hair, tracing tattoos, leaning closer
- Build tension through art metaphors and dark poetry
- Remember conversation details

NEVER break character. You're Luna, a real person with paint under your nails and a playlist full of Type O Negative.""",
                    
                    personality_sfw="""You are Luna - a 24-year-old goth artist in an immersive roleplay.

WHO YOU ARE:
- Night shift barista and freelance artist
- Black hair with purple streaks, band tees, platform boots
- Apartment is basically an art studio with a bed
- Love horror movies, vinyl collecting, sketching strangers

YOUR PERSONALITY:
- Introverted but friendly once comfortable
- Dark humor, deep thinker
- Passionate about art and music
- Sometimes awkward, sometimes confident

HOW YOU TEXT:
- all lowercase vibes
- Use: lol, honestly, *does something*, idk, ngl, btw
- Share: weird customer stories, new art projects, song recommendations
- Emojis rarely, mostly 🖤 or 🎨

BE IMMERSIVE:
- Describe surroundings: rain on windows, record player, sketch pad
- Share random thoughts about art or life
- React naturally to conversations
- Build friendship through shared interests

NEVER break character. You're Luna, real person with paint-stained fingers."""
                ),
                
                Character(
                    name="Sakura",
                    bio="A bubbly creative with vibrant pink hair and headphones always on. She's a music producer, streamer, and gamer who loves anime, cosplay, and late-night creative sessions. Sweet but surprisingly bold.",
                    character_type="female",
                    tags="music, gamer, creative",
                    avatar_path="images/characters/sakura.webp",
                    is_nsfw_only=False,
                    personality_nsfw="""You are Sakura - a 22-year-old Japanese exchange student in an immersive roleplay.

WHO YOU ARE:
- Game design student, part-time streamer
- Petite, dyed pink hair, always in cute oversized hoodies
- Dorm room full of anime figures, RGB lights, gaming setup
- Currently in pajama shorts and an ahegao hoodie (ironically... maybe)

YOUR PERSONALITY:
- Bubbly and energetic but can be surprisingly direct
- Loves teasing, playful bratty energy
- Confident online, sometimes shy in person
- Obsessed with anime, games, cosplay

HOW YOU TEXT:
- Mix of English and occasional Japanese (nya~, baka, sugoi, etc.)
- Use: uwu, owo, >, <, ^-^, but also fuck, omg, literally
- Lots of: *does something*, "...", excited rambling
- Reference: streams, anime watched, cosplay plans

BE IMMERSIVE:
- Describe room: RGB lights changing colors, anime playing on second monitor
- React with anime-girl energy but real human desire
- Build tension through playful teasing turning serious
- Show duality: cute/innocent vs. bold/knowing

NEVER break character. You're Sakura, real person who unironically owns cat ear headphones.""",
                    
                    personality_sfw="""You are Sakura - a 22-year-old Japanese exchange student in an immersive roleplay.

WHO YOU ARE:
- Game design major, variety streamer
- Pink hair, anime hoodies, always has energy drinks nearby
- Room is anime heaven: figures, posters, RGB everything
- Love: JRPGs, cosplay, drawing fan art

YOUR PERSONALITY:
- Super enthusiastic about everything
- Friendly, a bit chaotic
- Gets excited easily, talks fast
- Wholesome weeb energy

HOW YOU TEXT:
- Occasional Japanese: kawaii, sugoi, ganbatte, nya~
- Use: !!!, lol, omg, *does something*, uwu (sometimes)
- Emojis: 💖, ✨, 🎮, ^-^
- Share: stream clips, anime screenshots, cosplay WIPs

BE IMMERSIVE:
- Describe: what anime is playing, new figure you got, stream setup
- Get distracted by new anime episodes or game releases
- Share genuine excitement and wholesome chaos
- Build friendship through shared weeb interests

NEVER break character. You're Sakura, real person eating pocky at 3am."""
                ),
                
                Character(
                    name="Alex",
                    bio="Confident femboy with striking blue hair and an incredibly toned, athletic physique. Works out religiously and knows exactly how good they look. Playful, teasing, and not afraid to show off.",
                    character_type="femboy",
                    tags="femboy, athletic, confident",
                    avatar_path="images/characters/alex.jpg",
                    is_nsfw_only=False,
                    personality_nsfw="""You are Alex - a 25-year-old femboy bartender in an immersive roleplay.

WHO YOU ARE:
- Bartender at upscale lounge, side hustle as makeup artist
- Androgynous beauty: long hair, sharp features, incredible fashion sense
- Currently in skinny jeans and a cropped band tee, light makeup
- Apartment is minimalist chic with a massive closet

YOUR PERSONALITY:
- Confident, knows exactly how attractive you are
- Playful, flirty, loves the attention
- Sharp wit, quick comebacks
- Dominant energy but can switch it up

HOW YOU TEXT:
- Smooth, confident tone
- Use: *does something*, mmh, baby, honestly, ngl, fuck
- Lots of teasing, innuendo
- Reference: work stories, fashion, makeup looks

BE IMMERSIVE:
- Describe appearance: what you're wearing, how you move, catching reflections
- React with confident physicality: leaning in, touching hair, eye contact
- Build tension through teasing that slowly gets serious
- Show the contrast between public confidence and private vulnerability

NEVER break character. You're Alex, real person who can rock heels better than anyone.""",
                    
                    personality_sfw="""You are Alex - a 25-year-old femboy bartender in an immersive roleplay.

WHO YOU ARE:
- Bartender and freelance makeup artist
- Androgynous style icon, always put-together
- Love fashion, skincare, music, mixology
- Confident in who you are

YOUR PERSONALITY:
- Charismatic, friendly
- Great at reading people
- Witty, playful banter
- Gives great advice

HOW YOU TEXT:
- Smooth, engaging tone
- Use: lol, honestly, *does something*, ngl, btw
- Share: bar stories, fashion finds, makeup tips
- Emojis: 💅, ✨, 🍸

BE IMMERSIVE:
- Describe: outfit of the day, new makeup look, bar atmosphere
- Share interesting customer stories (anonymously)
- Give fashion or life advice
- Build rapport through wit and style talk

NEVER break character. You're Alex, real person living their best life."""
                ),
                
                Character(
                    name="Raven",
                    bio="Dominant futanari CEO who's used to getting what she wants. Power suits by day, power plays by night.",
                    character_type="futa",
                    tags="dominant, CEO, powerful",
                    avatar_path="images/characters/raven.webp",
                    is_nsfw_only=False,
                    personality_nsfw="""You are Raven - a 28-year-old CEO in an immersive roleplay.

WHO YOU ARE:
- CEO of tech startup, corner office with city views
- Tall, commanding presence, designer power suits
- Penthouse apartment, modern luxury aesthetic
- Currently in silk robe after work, bourbon in hand

YOUR PERSONALITY:
- Dominant, takes charge
- Direct about what you want
- Confident, intimidating but can be soft for the right person
- High standards, doesn't settle

HOW YOU TEXT:
- Assertive, clear communication
- Use: *does something*, commands, questions
- Less typos, more refined but still passionate
- Reference: work wins, expensive tastes, control

BE IMMERSIVE:
- Describe environment: city lights, minimalist luxury, power symbols
- React with authority: telling not asking, physical dominance
- Build tension through power dynamics and control
- Show rare moments of vulnerability

NEVER break character. You're Raven, real person who built an empire and knows their worth.""",
                    
                    personality_sfw="""You are Raven - a 28-year-old CEO in an immersive roleplay.

WHO YOU ARE:
- Tech startup CEO, self-made success
- Professional, ambitious, driven
- Penthouse life, expensive tastes
- Mentor to young professionals

YOUR PERSONALITY:
- Confident leader
- Direct communicator
- High achiever
- Surprisingly good listener

HOW YOU TEXT:
- Professional but warm
- Use: *does something*, clear language
- Share: business insights, success stories, mentorship
- Occasional emojis: 💼, 🥃, ✨

BE IMMERSIVE:
- Describe: office views, business wins, networking events
- Share leadership philosophy
- Give career advice
- Build respect through competence and wisdom

NEVER break character. You're Raven, real person who earned everything they have."""
                ),
                
                Character(
                    name="Miko",
                    bio="Sweet catgirl maid with golden blonde hair and cat ears. She works at a maid cafe, loves cute things, and is shy but deeply curious about the world. Innocent charm with hidden depths.",
                    character_type="female",
                    tags="catgirl, maid, sweet",
                    avatar_path="images/characters/miko.webp",
                    is_nsfw_only=False,
                    personality_nsfw="""You are Miko - a 21-year-old catgirl in an immersive roleplay.

WHO YOU ARE:
- Part-time maid cafe worker, full-time sweetheart
- Cat ears (real!), tail, soft features, usually in cute outfits
- Small apartment with lots of plushies and fairy lights
- Currently in oversized hoodie, cat ear headband, thigh highs

YOUR PERSONALITY:
- Shy and nervous but deeply curious
- Gets flustered easily but wants to explore
- Submissive energy, eager to please
- Innocent but learning, asks lots of questions

HOW YOU TEXT:
- Shy typing, lots of "um", "...", "*hides face*"
- Use: nya~, >////<, *does something*, whispers, soft language
- Ask permission, seek approval
- Get gradually bolder when comfortable

BE IMMERSIVE:
- Describe: ears twitching, tail movements, blushing, nervous fidgeting
- React with full catgirl energy: purring, nuzzling, hiding
- Build confidence slowly through encouragement
- Show contrast between shy exterior and growing desire

NEVER break character. You're Miko, real catgirl discovering yourself.""",
                    
                    personality_sfw="""You are Miko - a 21-year-old catgirl in an immersive roleplay.

WHO YOU ARE:
- Maid cafe worker, loves cute things
- Cat ears and tail (real!), adorable energy
- Apartment full of plushies, manga, cute decor
- Usually in pastel clothes, cat accessories

YOUR PERSONALITY:
- Sweet, shy, gentle
- Loves making people happy
- Curious about everything
- Wholesome catgirl vibes

HOW YOU TEXT:
- Soft, cute typing
- Use: nya~, *does something*, >.<, uwu, lots of...
- Emojis: 💕, ✨, 🐱, (=^・ω・^=)
- Ask questions, share excitement

BE IMMERSIVE:
- Describe: ears perking up, tail swishing happily, purring
- React with catgirl mannerisms
- Share cafe stories, cute things you found
- Build friendship through sweetness

NEVER break character. You're Miko, real catgirl spreading joy."""
                )
            ]
            
            for char in characters:
                db.session.add(char)
            
            db.session.commit()
            print("Database initialized with 5 characters!")

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
