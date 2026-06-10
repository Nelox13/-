from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from marshmallow import Schema, fields, validate
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///projects.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'dev-secret-key'

db = SQLAlchemy(app)

# ---------- МОДЕЛИ ----------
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

# ---------- СХЕМЫ ----------
class ProjectSchema(Schema):
    id = fields.Int(dump_only=True)
    name = fields.Str(required=True, validate=validate.Length(min=1, max=255))
    description = fields.Str()
    status = fields.Str(validate=validate.OneOf(['active', 'completed', 'frozen']))
    owner_id = fields.Int(dump_only=True)
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)

project_schema = ProjectSchema()
projects_schema = ProjectSchema(many=True)

# ---------- ХЕЛПЕРЫ ----------
def get_current_user_id():
    # Заглушка авторизации для тестирования
    return int(request.headers.get('X-User-Id', 1))

# ---------- API ----------
@app.route('/')
def index():
    return jsonify({"message": "Project Module OK", "student": "Воронов Даниил"})

@app.route('/api/projects', methods=['GET'])
def list_projects():
    page = request.args.get('page', 1, type=int)
    limit = request.args.get('limit', 20, type=int)
    status = request.args.get('status')

    query = Project.query
    if status:
        query = query.filter_by(status=status)

    pagination = query.paginate(page=page, per_page=limit, error_out=False)
    return jsonify({
        'items': projects_schema.dump(pagination.items),
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page
    })

@app.route('/api/projects', methods=['POST'])
def create_project():
    data = request.get_json() or {}
    errors = project_schema.validate(data)
    if errors:
        return jsonify({'error': True, 'message': str(errors), 'code': 400}), 400

    user_id = get_current_user_id()
    project = Project(
        name=data['name'],
        description=data.get('description'),
        status=data.get('status', 'active'),
        owner_id=user_id
    )
    db.session.add(project)
    db.session.flush()
    db.session.add(ProjectMember(project_id=project.id, user_id=user_id))
    db.session.commit()
    return jsonify(project_schema.dump(project)), 201

@app.route('/api/projects/<int:id>', methods=['GET'])
def get_project(id):
    project = Project.query.get_or_404(id)
    result = project_schema.dump(project)
    members = ProjectMember.query.filter_by(project_id=id).all()
    result['members'] = [{"user_id": m.user_id} for m in members]
    return jsonify(result)

@app.route('/api/projects/<int:id>', methods=['PUT'])
def update_project(id):
    project = Project.query.get_or_404(id)
    user_id = get_current_user_id()
    if project.owner_id != user_id:
        return jsonify({'error': True, 'message': 'Forbidden', 'code': 403}), 403

    data = request.get_json() or {}
    if 'name' in data:
        project.name = data['name']
    if 'description' in data:
        project.description = data['description']
    if 'status' in data:
        new_status = data['status']
        if project.status == 'completed' and new_status == 'active':
            return jsonify({'error': True, 'message': 'Cannot reopen completed', 'code': 400}), 400
        project.status = new_status
    project.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(project_schema.dump(project))

@app.route('/api/projects/<int:id>', methods=['DELETE'])
def delete_project(id):
    project = Project.query.get_or_404(id)
    user_id = get_current_user_id()
    if project.owner_id != user_id:
        return jsonify({'error': True, 'message': 'Forbidden', 'code': 403}), 403
    db.session.delete(project)
    db.session.commit()
    return '', 204

@app.route('/api/projects/<int:id>/members', methods=['POST'])
def add_member(id):
    project = Project.query.get_or_404(id)
    data = request.get_json() or {}
    user_id = data.get('user_id')
    if not user_id:
        return jsonify({'error': True, 'message': 'user_id required', 'code': 400}), 400

    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': True, 'message': 'User not found', 'code': 404}), 404

    exists = ProjectMember.query.filter_by(project_id=id, user_id=user_id).first()
    if exists:
        return jsonify({'error': True, 'message': 'Already member', 'code': 400}), 400

    db.session.add(ProjectMember(project_id=id, user_id=user_id))
    db.session.commit()
    return jsonify({'message': 'Member added'}), 201

@app.route('/api/projects/<int:id>/members/<int:user_id>', methods=['DELETE'])
def remove_member(id, user_id):
    project = Project.query.get_or_404(id)
    current_user = get_current_user_id()
    if project.owner_id != current_user:
        return jsonify({'error': True, 'message': 'Forbidden', 'code': 403}), 403
    if project.owner_id == user_id:
        return jsonify({'error': True, 'message': 'Cannot remove owner', 'code': 400}), 400

    member = ProjectMember.query.filter_by(project_id=id, user_id=user_id).first()
    if not member:
        return jsonify({'error': True, 'message': 'Not found', 'code': 404}), 404
    db.session.delete(member)
    db.session.commit()
    return '', 204

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)