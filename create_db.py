from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///projects.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'dev-secret-key'

db = SQLAlchemy(app)

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    name = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Project(db.Model):
    __tablename__ = 'projects'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default='active')
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ProjectMember(db.Model):
    __tablename__ = 'project_members'
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    __table_args__ = (db.UniqueConstraint('project_id', 'user_id'),)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        print("[OK] База данных и таблицы созданы!")

        # Проверим, есть ли уже данные
        if User.query.count() == 0:
            admin = User(email='admin@edu.ru', name='Администратор')
            ivan = User(email='ivan@edu.ru', name='Иванов Иван')
            maria = User(email='maria@edu.ru', name='Петрова Мария')
            db.session.add_all([admin, ivan, maria])
            db.session.commit()
            print("[OK] Пользователи добавлены")

        if Project.query.count() == 0:
            proj1 = Project(name='Курсовая работа 1', description='Разработка CRM', status='active', owner_id=1)
            proj2 = Project(name='Дипломный проект', description='Интеграция API', status='active', owner_id=2)
            proj3 = Project(name='Лабораторная', description='Тестирование БД', status='frozen', owner_id=1)
            db.session.add_all([proj1, proj2, proj3])
            db.session.commit()
            print("[OK] Проекты добавлены")

        if ProjectMember.query.count() == 0:
            db.session.add_all([
                ProjectMember(project_id=1, user_id=1),
                ProjectMember(project_id=1, user_id=2),
                ProjectMember(project_id=2, user_id=2),
                ProjectMember(project_id=3, user_id=1),
                ProjectMember(project_id=3, user_id=3),
            ])
            db.session.commit()
            print("[OK] Участники добавлены")

        print("\n--- Данные в БД ---")
        print(f"Пользователей: {User.query.count()}")
        print(f"Проектов: {Project.query.count()}")
        print(f"Участников: {ProjectMember.query.count()}")
        print("\nГотово! Файл базы: projects.db")