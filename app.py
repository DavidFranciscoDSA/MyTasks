import os
from flask import Flask, render_template, request, redirect, url_for, flash
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, Professor, Turma, Material

app = Flask(__name__)

# --- CONFIGURAÇÕES DE PRODUÇÃO ---
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'chave-padrao-segura-2026')
app.config['UPLOAD_FOLDER'] = 'static/uploads'

# Correção automática de 'postgres://' para 'postgresql://' (exigência do SQLAlchemy)
uri = os.getenv('DATABASE_URL')
if uri and uri.startswith("postgres://"):
    uri = uri.replace("postgres://", "postgresql://", 1)
app.config['SQLALCHEMY_DATABASE_URI'] = uri
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Inicialização do Banco e Login
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# --- CRIAÇÃO DAS TABELAS (ESSENCIAL PARA O RENDER) ---
# Isso garante que as tabelas sejam criadas mesmo usando Gunicorn
with app.app_context():
    db.create_all()

@login_manager.user_loader
def load_user(user_id):
    return Professor.query.get(int(user_id))

# --- HELPER PARA ÍCONES ---
def get_icon_class(filename):
    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
    icons = {
        'pdf': 'fa-file-pdf text-danger',
        'doc': 'fa-file-word text-primary', 'docx': 'fa-file-word text-primary',
        'xls': 'fa-file-excel text-success', 'xlsx': 'fa-file-excel text-success',
        'ppt': 'fa-file-powerpoint text-warning', 'pptx': 'fa-file-powerpoint text-warning',
        'jpg': 'fa-file-image text-info', 'jpeg': 'fa-file-image text-info', 'png': 'fa-file-image text-info',
        'zip': 'fa-file-archive text-secondary', 'rar': 'fa-file-archive text-secondary'
    }
    return icons.get(ext, 'fa-file text-muted')

app.jinja_env.globals.update(get_icon_class=get_icon_class)

# --- ROTAS PRINCIPAIS ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/acesso-aluno', methods=['POST'])
def acesso_aluno():
    token_input = request.form.get('token')
    turma = Turma.query.filter_by(token=token_input).first()
    if turma:
        return render_template('materiais_aluno.html', turma=turma)
    flash('Token inválido ou turma não encontrada.')
    return redirect(url_for('index'))

@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    if request.method == 'POST':
        email = request.form.get('email')
        if Professor.query.filter_by(email=email).first():
            flash('Este email já está registrado.')
            return redirect(url_for('cadastro'))
        
        novo_prof = Professor(
            nome=request.form.get('nome'),
            email=email,
            senha_hash=generate_password_hash(request.form.get('senha'))
        )
        db.session.add(novo_prof)
        db.session.commit()
        flash('Conta criada! Faça o login.')
        return redirect(url_for('login'))
    return render_template('cadastro.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        prof = Professor.query.filter_by(email=request.form.get('email')).first()
        if prof and check_password_hash(prof.senha_hash, request.form.get('senha')):
            login_user(prof)
            return redirect(url_for('dashboard'))
        flash('Email ou senha incorretos.')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    turmas = Turma.query.filter_by(professor_id=current_user.id).all()
    return render_template('dashboard.html', turmas=turmas)

@app.route('/criar-turma', methods=['POST'])
@login_required
def criar_turma():
    nome = request.form.get('nome_turma')
    if nome:
        nova_turma = Turma(nome=nome, professor_id=current_user.id)
        db.session.add(nova_turma)
        db.session.commit()
    return redirect(url_for('dashboard'))

@app.route('/upload/<int:turma_id>', methods=['POST'])
@login_required
def upload_arquivo(turma_id):
    turma = Turma.query.get_or_404(turma_id)
    if turma.professor_id != current_user.id:
        return redirect(url_for('dashboard'))

    file = request.files.get('arquivo')
    if file and file.filename != '':
        filename = secure_filename(file.filename)
        path = os.path.join(app.root_path, app.config['UPLOAD_FOLDER'])
        os.makedirs(path, exist_ok=True)
        file.save(os.path.join(path, filename))
        
        novo_material = Material(titulo=filename, arquivo_url=filename, turma_id=turma_id)
        db.session.add(novo_material)
        db.session.commit()
    return redirect(url_for('dashboard'))

@app.route('/excluir-material/<int:material_id>')
@login_required
def excluir_material(material_id):
    mat = Material.query.get_or_404(material_id)
    if mat.turma.professor_id == current_user.id:
        file_path = os.path.join(app.root_path, app.config['UPLOAD_FOLDER'], mat.arquivo_url)
        if os.path.exists(file_path):
            os.remove(file_path)
        db.session.delete(mat)
        db.session.commit()
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    # O Gunicorn ignora este bloco, por isso a criação de tabelas foi movida para cima
    app.run(host='0.0.0.0', port=5000)
