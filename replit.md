# Overview

This is a Flask-based AI character chatbot web application featuring multiple customizable characters with immersive roleplay personalities. Users can chat with pre-made characters or create their own custom characters. The application uses OpenAI's GPT-4o-mini for conversational AI and features a dark-mode interface inspired by Character.AI and PolyBuzz.

# User Preferences

Preferred communication style: Simple, everyday language.

# Recent Changes (November 12, 2025)

## Major Upgrade: Command-Line to Web Application
- Transformed single-character command-line bot into full web application
- Added multi-character support with database persistence
- Created modern dark-mode UI with Character.AI/PolyBuzz aesthetic
- Implemented public character sharing with private conversations
- Added character creator for users to make custom characters

## Key Features Implemented
1. **Character Selection Page** - Browse and select from featured or custom characters
2. **NSFW/SFW Toggle** - Global toggle before character selection
3. **Chat Interface** - Real-time messaging with character memory
4. **Character Creator** - Users can create custom characters with full personality definitions
5. **Privacy Model** - Characters are public, conversations are private

# System Architecture

## Application Structure

**Web Application Framework**: Flask-based monolithic application with SQLite database for character and conversation persistence.

**Rationale**: Flask provides simplicity for deployment while offering enough flexibility for future scaling. The application separates concerns between routes (app.py), data models (models.py), and presentation (templates/).

**Components**:
- `app.py`: Main Flask application with routes and business logic
- `models.py`: SQLAlchemy database models
- `templates/`: HTML templates for UI
- `static/`: CSS stylesheets and future assets
- `chatbot.db`: SQLite database (created on first run)

## Database Schema

**SQLite with SQLAlchemy ORM**: Three main tables manage the application state.

**Tables**:
1. **Character**: Stores character profiles
   - Core fields: name, bio, personality_nsfw, personality_sfw
   - Metadata: character_type, tags, avatar_path, is_custom
   
2. **Memory**: Stores conversation messages
   - Links to character_id
   - Contains role (user/assistant), content, timestamp
   - Scoped per character for isolated conversations

3. **Session**: Tracks chat session state
   - Manages nsfw_enabled, greeting_shown flags
   - One session per character per user

**Rationale**: SQLite requires zero configuration and is perfect for single-instance deployments. Character memories are per-character, not per-user, allowing each character to "remember" across sessions.

## Character System

**Public Characters, Private Conversations**: Users can create characters that everyone can chat with, but individual conversations remain private to each user.

**Pre-made Characters** (5 featured):
1. **Luna** - Goth artist, mysterious, dark aesthetic
2. **Sakura** - Japanese exchange student, gamer, anime enthusiast
3. **Alex** - Confident femboy bartender, sharp style
4. **Raven** - Dominant futa CEO, powerful presence
5. **Miko** - Shy catgirl maid, curious and sweet

**Custom Characters**: Users can create unlimited characters with:
- All gender options: Female, Futa, Femboy, Male, Non-Binary, Multiple Characters
- Separate NSFW and SFW personality prompts
- Custom tags and biographies
- Public availability for all users

## Conversation Memory

**Per-Character Message History**: Each character maintains conversation history in the Memory table, limited to last 15 messages for context.

**Data Model**:
- Messages stored with role (user/assistant) and content
- Timestamp tracking for conversation chronology
- NSFW mode flag to track context of messages

**Rationale**: Keeping 15 recent messages balances context quality with API token costs. Character-scoped memory ensures consistent personality across conversations.

## User Interface

**Dark Mode Theme**: Inspired by Character.AI and PolyBuzz with purple/pink gradient accents.

**Pages**:
1. **Index** - Character selection with NSFW toggle
2. **Chat** - Conversation interface with character
3. **Creator** - Form to create custom characters

**Design Principles**:
- Mobile-responsive grid layouts
- Smooth animations and transitions
- Clear visual hierarchy
- Privacy notices for user transparency

# External Dependencies

## OpenAI API Integration

**Primary Service**: OpenAI platform for text generation (no image generation in web version)

**Text Generation**:
- Model: `gpt-4o-mini`
- Configuration: Temperature 0.95 (high creativity), 500 token limit
- Use case: Character-driven conversational responses

**Cost Management**: 
- Text conversations are extremely affordable (~$0.00015 per message)
- No image generation to control costs
- Token limits prevent runaway expenses

## Python Web Stack

**Flask**: Lightweight WSGI web framework
**SQLAlchemy**: ORM for database operations
**OpenAI Python SDK**: Official client library

**Standard Library**:
- `datetime`: Timestamp management
- `json`: API request/response handling
- `os`: Environment variable access

## Runtime Environment

**Deployment Target**: Replit web hosting with Flask development server (upgrade to production WSGI server for publishing)

**Port Configuration**: Runs on 0.0.0.0:5000 for Replit webview preview

**Database**: SQLite file-based database (chatbot.db)

# Privacy & Security

**Character Sharing**: Characters created by users are PUBLIC - visible and usable by all users

**Conversation Privacy**: Individual chat conversations are PRIVATE - only the user who sent messages can see them

**API Key Management**: OpenAI API key stored in Replit Secrets (OPENAI_API_KEY)

**Session Security**: Flask session secret key stored in environment (SESSION_SECRET)

# Future Enhancements

**Potential Additions**:
- User accounts and authentication
- Character avatar image uploads
- Like/favorite system for characters
- Character search and filtering
- Export/import conversation history
- Multi-language support
- Voice integration
- Mobile app version
