# models.py
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
import uuid
from datetime import datetime

db = SQLAlchemy()

class Professor(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    senha_hash = db.Column(db.String(256), nullable=False)
    turmas = db.relationship('Turma', backref='professor', lazy=True)

class Turma(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    token = db.Column(db.String(12), unique=True, default=lambda: uuid.uuid4().hex[:8]) # Token único
    professor_id = db.Column(db.Integer, db.ForeignKey('professor.id'), nullable=False)
    materiais = db.relationship('Material', backref='turma', lazy=True)

class Material(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(200), nullable=False)
    tipo = db.Column(db.String(50)) # PDF, Imagem, Link
    arquivo_url = db.Column(db.String(300))
    turma_id = db.Column(db.Integer, db.ForeignKey('turma.id'), nullable=False)
    data_upload = db.Column(db.DateTime, default=datetime.utcnow)