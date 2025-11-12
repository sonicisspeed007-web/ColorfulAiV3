from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json

db = SQLAlchemy()

class Character(db.Model):
    __tablename__ = 'characters'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    bio = db.Column(db.Text, nullable=False)
    personality_nsfw = db.Column(db.Text, nullable=False)
    personality_sfw = db.Column(db.Text, nullable=False)
    avatar_path = db.Column(db.String(200), default='default.png')
    nsfw_default = db.Column(db.Boolean, default=True)
    character_type = db.Column(db.String(50), default='female')
    tags = db.Column(db.String(200), default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_custom = db.Column(db.Boolean, default=False)
    is_nsfw_only = db.Column(db.Boolean, default=False)
    
    memories = db.relationship('Memory', backref='character', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'bio': self.bio,
            'avatar_path': self.avatar_path,
            'character_type': self.character_type,
            'tags': self.tags,
            'nsfw_default': self.nsfw_default
        }

class Memory(db.Model):
    __tablename__ = 'memories'
    
    id = db.Column(db.Integer, primary_key=True)
    character_id = db.Column(db.Integer, db.ForeignKey('characters.id'), nullable=False)
    user_session_id = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    nsfw_mode = db.Column(db.Boolean, default=True)
    
    def to_dict(self):
        return {
            'role': self.role,
            'content': self.content,
            'timestamp': self.timestamp.isoformat()
        }

class Session(db.Model):
    __tablename__ = 'sessions'
    
    id = db.Column(db.Integer, primary_key=True)
    character_id = db.Column(db.Integer, db.ForeignKey('characters.id'), nullable=False)
    user_session_id = db.Column(db.String(100), nullable=False)
    nsfw_enabled = db.Column(db.Boolean, default=True)
    greeting_shown = db.Column(db.Boolean, default=False)
    last_active = db.Column(db.DateTime, default=datetime.utcnow)
    background_path = db.Column(db.String(200), default=None)
    
    def to_dict(self):
        return {
            'id': self.id,
            'character_id': self.character_id,
            'nsfw_enabled': self.nsfw_enabled,
            'greeting_shown': self.greeting_shown,
            'background_path': self.background_path
        }
