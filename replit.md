# Overview

This is a Python-based AI chatbot application that creates an NSFW conversational agent named "Katherine." The bot uses OpenAI's GPT-4o-mini for text generation and DALL-E-3 for image generation, featuring a persistent memory system stored in JSON format. The application is designed as a standalone Python script with automatic dependency installation and minimal setup requirements.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Application Structure

**Single-File Architecture**: The core application (`katherine_bot.py`) follows a monolithic design pattern where all functionality is contained within one executable script. This approach prioritizes ease of deployment and minimal configuration over modularity.

**Rationale**: The single-file design allows users to run the application with zero setup beyond providing an API key. This aligns with the "ONE PASTE. NO SETUP" design goal.

**Alternatives Considered**: A modular architecture with separated concerns (conversation handler, memory manager, API client) would improve maintainability but require more complex setup.

**Pros**: Extremely simple deployment, no dependency management beyond pip packages  
**Cons**: Limited scalability, harder to test individual components

## Dependency Management

**Auto-Installation Pattern**: The application uses runtime dependency detection and automatic pip installation for required packages (openai, pillow, requests).

**Rationale**: Eliminates manual setup steps and ensures the script runs on fresh Python environments without pre-configuration.

**Implementation**: On import failure, the `_install()` function invokes pip programmatically to install missing packages.

**Pros**: Zero-friction user experience, works in diverse environments  
**Cons**: Slower first-run performance, potential security concerns with automatic installations

## Conversation Memory

**JSON-Based Persistence**: Conversation history and bot state are stored in `katherine_memory.json` using a simple key-value structure.

**Data Model**:
- `nsfw`: Boolean flag controlling content filtering
- `memory`: Array of conversation turns (role + content)
- `greeting_shown`: State tracking for user experience

**Rationale**: JSON provides human-readable persistence without requiring database setup. The flat-file approach keeps the application portable and self-contained.

**Alternatives Considered**: SQLite would provide better query capabilities and concurrent access handling, but adds complexity.

**Pros**: No database dependencies, easy to inspect/edit manually, portable across systems  
**Cons**: No concurrent access support, limited scalability for large conversation histories

## Configuration Management

**Hardcoded Constants**: Core parameters (MODEL_TEXT, MODEL_IMAGE, TEMPERATURE, MAX_TOKENS, IMAGE_SIZE) are defined as module-level constants.

**Rationale**: For this single-user, single-instance application, hardcoded values provide simplicity without requiring configuration file parsing.

**Trade-offs**: Configuration changes require code modification, but this matches the application's "paste and run" deployment model.

## API Key Management

**Environment-First with Interactive Fallback**: The application checks `OPENAI_API_KEY` environment variable first, then prompts interactively if not found.

**User Experience Flow**:
1. Check environment variable
2. Display visual prompt with instructions
3. Automatically open API key creation page in browser
4. Validate input format (starts with "sk-", minimum length)

**Rationale**: Supports both automated deployment scenarios (via environment variables) and manual first-time setup.

**Security Consideration**: Keys are not persisted to disk by the visible code, reducing exposure risk.

# External Dependencies

## OpenAI API Integration

**Primary Service**: OpenAI platform for both text and image generation

**Text Generation**:
- Model: `gpt-4o-mini`
- Configuration: Temperature 0.95 (high creativity), 400 token limit
- Use case: Conversational responses with specific personality traits

**Image Generation**:
- Model: `dall-e-3`
- Configuration: 1024x1024 output resolution
- Use case: Visual content generation on request

**API Client**: Official `openai` Python SDK

**Cost Implications**: Pay-per-use pricing for both text and image generation. Token limits are intentionally constrained (400) to manage costs.

## Image Processing

**Library**: Pillow (PIL fork)

**Use Case**: Processing DALL-E-3 generated images, likely for display, conversion, or storage operations.

**Rationale**: Industry-standard Python image library with broad format support.

## HTTP Client

**Library**: `requests`

**Use Case**: HTTP operations beyond OpenAI SDK capabilities, possibly for downloading generated images or webhook integrations.

## System Libraries

**Standard Library Dependencies**:
- `subprocess`: Package installation automation
- `webbrowser`: Automatic browser launching for API key setup
- `json`: Memory persistence serialization
- `datetime`: Timestamp tracking
- `typing`: Type hint support

**Python Version**: Requires Python 3.x (type hints and f-strings indicate modern Python)

## Runtime Environment

**Deployment Target**: The application appears designed for Replit or similar cloud-based Python environments, based on the presence of `main.py` (Replit convention) and self-contained deployment model.

**No Database**: The application intentionally avoids database dependencies, using JSON file storage instead.