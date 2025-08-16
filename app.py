from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_file
from dotenv import load_dotenv
import os
from functools import wraps
import logging
from datetime import timedelta, datetime, date
from ai import AI
from classes.user import UserManager
from classes.project import ProjectManager
from classes.assignment import AssignmentManager
from classes.activity import ActivityManager
from classes.calendar import Calendar
from classes.conversation import Conversation, Message
from classes.file import ProjectFile
from uuid import uuid4
import json
from werkzeug.utils import secure_filename
import shutil
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', os.urandom(24))
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=15)  # Session lasts for 15 minutes
app.config['SESSION_COOKIE_HTTPONLY'] = True  # Prevent JavaScript access to session cookie
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'  # Protect against CSRF
app.config['MAX_CONTENT_LENGTH'] = 1024 * 1024 * 1024  # 1GB max upload size

# Ensure upload directory exists
UPLOAD_FOLDER = Path('data/files')
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

user_manager = UserManager()
project_manager = ProjectManager()
assignment_manager = AssignmentManager()
activity_manager = ActivityManager()
calendar = Calendar(assignment_manager, activity_manager, project_manager)

# Initialize AI
ai_client = AI()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('signin'))
        return f(*args, **kwargs)
    return decorated_function

@app.before_request
def make_session_permanent():
    session.permanent = True  # Make all sessions permanent by default

@app.context_processor
def inject_auth_state():
    user = None
    if 'user_id' in session:
        user = user_manager.get_user_by_id(session['user_id'])
        if user:
            # Get user's projects and add them to the user object
            user.projects = project_manager.get_user_projects(session['user_id'])
    return {
        'is_authenticated': 'user_id' in session,
        'current_user': user
    }

@app.route('/')
@login_required
def home():
    user = user_manager.get_user_by_id(session['user_id'])
    projects = project_manager.get_user_projects(session['user_id'])
    first_project = projects[0] if projects else None

    # Use Calendar class for daily view
    items_today_by_project = calendar.get_day_data(session['user_id'])

    # Prepare user_projects for dropdown (id, name, color)
    user_projects = []
    for project in projects:
        color = project.assignments[0].color if project.assignments else '#6366f1'
        user_projects.append({'id': str(project.id), 'name': project.name, 'color': color})

    return render_template('home.html', user=user, project=first_project, items_today_by_project=items_today_by_project, user_projects=user_projects)

@app.route('/project/<slug>')
@login_required
def project(slug):
    user = user_manager.get_user_by_id(session['user_id'])
    project = project_manager.get_project_by_slug(session['user_id'], slug)
    if not project:
        return redirect(url_for('home'))
    
    # Get or create conversation for this project
    conversation = get_or_create_conversation(project.id)
    
    return render_template('project.html', 
                         user=user, 
                         project=project)

@app.route('/api/projects/<project_id>/conversation', methods=['GET'])
@login_required
def get_project_conversation(project_id):
    try:
        # Verify project belongs to user
        project = project_manager.get_project_by_id(session['user_id'], project_id)
        if not project:
            return jsonify({'error': 'Project not found'}), 404
            
        # Get conversation
        conversation = get_or_create_conversation(project_id)
        
        return jsonify({
            'success': True,
            'conversation': conversation
        })
    except Exception as e:
        logger.error(f"Error getting project conversation: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred'}), 500

def get_or_create_conversation(project_id):
    """Get existing conversation for project or create new one."""
    try:
        with open('data/conversations.json', 'r') as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        data = {"conversations": []}
    
    # Find conversation for this project
    conversation = next(
        (c for c in data["conversations"] if c.get("project_id") == str(project_id)),
        None
    )
    
    if not conversation:
        # Create new conversation
        conversation = {
            "id": str(uuid4()),
            "project_id": str(project_id),
            "messages": [],
            "created_time": datetime.now().isoformat(),
            "updated_time": datetime.now().isoformat()
        }
        data["conversations"].append(conversation)
        
        # Save to file
        with open('data/conversations.json', 'w') as f:
            json.dump(data, f, indent=4)
    
    return conversation

@app.route('/signin', methods=['GET'])
def signin():
    if 'user_id' in session:
        return redirect(url_for('home'))
    return render_template('signin.html')

@app.route('/signup', methods=['GET'])
def signup():
    if 'user_id' in session:
        return redirect(url_for('home'))
    return render_template('signup.html')

@app.route('/auth/signin', methods=['POST'])
def auth_signin():
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')

        if not email or not password:
            return jsonify({'error': 'Email and password are required'}), 400

        user = user_manager.authenticate_user(email, password)
        if user:
            session.permanent = True
            session['user_id'] = str(user.id)
            logger.info(f"User {user.email} signed in successfully")
            return jsonify({'success': True})
        return jsonify({'error': 'Invalid email or password'}), 401
    except Exception as e:
        logger.error(f"Error in signin route: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred'}), 500

@app.route('/auth/signup', methods=['POST'])
def auth_signup():
    try:
        data = request.get_json()
        logger.debug(f"Received signup request with data: {data}")
        
        email = data.get('email')
        password = data.get('password')
        name = data.get('name')

        if not email or not password or not name:
            logger.warning("Missing required fields in signup request")
            return jsonify({'error': 'Name, email, and password are required'}), 400

        user = user_manager.create_user(email, password, name)
        if user:
            session.permanent = True
            session['user_id'] = str(user.id)
            logger.info(f"Successfully created user with email: {email}")
            return jsonify({'success': True})
        
        logger.warning(f"Failed to create user with email: {email}")
        return jsonify({'error': 'Email already exists'}), 400
    except Exception as e:
        logger.error(f"Error in signup route: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred'}), 500

@app.route('/auth/signout', methods=['POST'])
def signout():
    if 'user_id' in session:
        user = user_manager.get_user_by_id(session['user_id'])
        if user:
            logger.info(f"User {user.email} signed out")
    session.clear()
    return jsonify({'success': True})

@app.route('/api/projects', methods=['POST'])
@login_required
def create_project():
    try:
        data = request.get_json()
        logger.debug(f"Received project creation request with data: {data}")
        
        name = data.get('name')
        if not name:
            logger.warning("Project name is missing")
            return jsonify({'error': 'Project name is required'}), 400

        project = project_manager.create_project(session['user_id'], name)
        if project:
            logger.info(f"Successfully created project '{name}' for user {session['user_id']}")
            return jsonify({
                'success': True,
                'project': {
                    'id': str(project.id),
                    'name': project.name,
                    'slug': project.slug,
                    'created_at': project.created_at.isoformat()
                }
            })
        
        logger.warning(f"Failed to create project '{name}' for user {session['user_id']}")
        return jsonify({'error': 'Failed to create project'}), 400
    except Exception as e:
        logger.error(f"Error creating project: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred'}), 500

@app.route('/ai/query', methods=['POST'])
@login_required
def query_ai():
    try:
        data = request.get_json()
        prompt = data.get('prompt')
        
        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400
            
        response = ai_client._general_discussion(prompt)
        return jsonify({
            'response': response,
            'success': True
        })
    except Exception as e:
        logger.error(f"Error in AI query: {str(e)}")
        return jsonify({
            'error': 'Failed to process AI request',
            'details': str(e)
        }), 500

@app.route('/api/assignments', methods=['POST'])
@login_required
def create_assignment():
    try:
        data = request.get_json()
        logger.debug(f"Received assignment creation request with data: {data}")
        
        project_id = data.get('project_id')
        name = data.get('name')
        due_date = data.get('due_date')
        color = data.get('color', '#6366f1')  # Default to indigo if not specified

        if not all([project_id, name, due_date]):
            logger.warning("Missing required fields in assignment creation request")
            return jsonify({'error': 'Project ID, name, and due date are required'}), 400

        # Verify project belongs to user
        project = project_manager.get_project_by_id(session['user_id'], project_id)
        if not project:
            return jsonify({'error': 'Project not found'}), 404

        # Parse due date
        try:
            due_date = datetime.fromisoformat(due_date)
        except ValueError:
            return jsonify({'error': 'Invalid due date format'}), 400

        assignment = assignment_manager.create_assignment(
            project_id=project_id,
            name=name,
            due_date=due_date,
            color=color
        )

        if assignment:
            logger.info(f"Successfully created assignment '{name}' for project {project_id}")
            return jsonify({
                'success': True,
                'assignment': assignment.to_dict()
            })
        
        logger.warning(f"Failed to create assignment '{name}' for project {project_id}")
        return jsonify({'error': 'Failed to create assignment'}), 400
    except Exception as e:
        logger.error(f"Error creating assignment: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred'}), 500

@app.route('/api/user_projects', methods=['GET'])
@login_required
def get_user_projects():
    projects = project_manager.get_user_projects(session['user_id'])
    user_projects = []
    for project in projects:
        color = project.assignments[0].color if project.assignments else '#6366f1'
        user_projects.append({'id': str(project.id), 'name': project.name, 'color': color})
    return jsonify({'projects': user_projects})

@app.route('/api/assignments/<assignment_id>/completed', methods=['PATCH'])
@login_required
def update_assignment_completed(assignment_id):
    try:
        data = request.get_json()
        project_id = data.get('project_id')
        completed = data.get('completed')
        if project_id is None or completed is None:
            return jsonify({'error': 'Project ID and completed status are required'}), 400
        # Find assignment
        assignments = assignment_manager.get_project_assignments(project_id)
        assignment = next((a for a in assignments if str(a.id) == assignment_id), None)
        if not assignment:
            return jsonify({'error': 'Assignment not found'}), 404
        assignment.completed = bool(completed)
        assignment_manager._save_assignments()
        return jsonify({'success': True, 'completed': assignment.completed})
    except Exception as e:
        return jsonify({'error': 'Failed to update assignment', 'details': str(e)}), 500

@app.route('/api/activities', methods=['POST'])
@login_required
def create_activity():
    try:
        data = request.get_json()
        project_id = data.get('project_id')
        name = data.get('name')
        start_time = data.get('start_time')
        end_time = data.get('end_time')
        color = data.get('color', '#06b6d4')  # Default to cyan if not specified

        if not all([project_id, name, start_time, end_time]):
            return jsonify({'error': 'Project ID, name, start time, and end time are required'}), 400

        # Verify project belongs to user
        project = project_manager.get_project_by_id(session['user_id'], project_id)
        if not project:
            return jsonify({'error': 'Project not found'}), 404

        # Parse start and end time
        try:
            start_time_dt = datetime.fromisoformat(start_time)
            end_time_dt = datetime.fromisoformat(end_time)
        except ValueError:
            return jsonify({'error': 'Invalid start or end time format'}), 400

        activity = activity_manager.create_activity(
            project_id=project_id,
            name=name,
            start_time=start_time_dt,
            end_time=end_time_dt,
            color=color
        )

        if activity:
            return jsonify({'success': True, 'activity': activity.to_dict()})
        return jsonify({'error': 'Failed to create activity'}), 400
    except Exception as e:
        return jsonify({'error': 'An unexpected error occurred', 'details': str(e)}), 500

@app.route('/calendar/weekly')
@login_required
def calendar_weekly():
    user = user_manager.get_user_by_id(session['user_id'])
    selected_date = request.args.get('date')
    if selected_date:
        selected_date_obj = datetime.fromisoformat(selected_date).date()
    else:
        selected_date_obj = date.today()
    week_days = calendar.get_week_data(session['user_id'], start_date=selected_date_obj)
    selected_day = next((d for d in week_days if d['date'] == selected_date_obj.isoformat()), week_days[0] if week_days else None)
    
    # Get user projects for the template
    projects = project_manager.get_user_projects(session['user_id'])
    user_projects = []
    for project in projects:
        color = project.assignments[0].color if project.assignments else '#6366f1'
        user_projects.append({'id': str(project.id), 'name': project.name, 'color': color})
    
    return render_template('components/calendar_weekly.html', 
                         week_days=week_days, 
                         selected_day=selected_day, 
                         today=date.today().isoformat(),
                         user_projects=user_projects)

@app.route('/api/messages', methods=['POST'])
@login_required
def send_message():
    try:
        data = request.get_json()
        project_id = data.get('project_id')
        text = data.get('text')
        file_references = data.get('file_references', [])
        
        logger.info(f"Received message request with {len(file_references)} file references")
        
        if not project_id or not text:
            return jsonify({'error': 'Project ID and message text are required'}), 400
            
        # Verify project belongs to user
        project = project_manager.get_project_by_id(session['user_id'], project_id)
        if not project:
            return jsonify({'error': 'Project not found'}), 404
        
        # Get or create conversation
        conversation = get_or_create_conversation(project_id)
        
        # Get referenced files
        referenced_files = []
        for filename in file_references:
            logger.info(f"Looking for file: {filename}")
            file = next((f for f in project.files if f.name == filename), None)
            if file:
                logger.info(f"Found file: {file.name} at {file.file_location}")
                if file.file_location.exists():
                    referenced_files.append(file)
                else:
                    logger.error(f"File exists in database but not on disk: {file.file_location}")
            else:
                logger.error(f"File not found in project: {filename}")
        
        logger.info(f"Found {len(referenced_files)} valid file references")
        
        # Create user message
        user_message = Message(
            id=uuid4(),
            is_from_user=True,
            text=text,
            file_references=referenced_files,
            prompt_hints=[],
            timestamp=datetime.now()
        )
        
        # Add user message to conversation
        conversation["messages"].append(user_message.to_dict())
        
        # Get AI response
        logger.info("Sending message to AI for processing")
        ai_responses = ai_client.generate_content(user_message)
        
        # Add AI responses to conversation
        for ai_message in ai_responses:
            logger.info(ai_message.to_dict())
            conversation["messages"].append(ai_message.to_dict())
        
        conversation["updated_time"] = datetime.now().isoformat()
        
        # Save to file
        with open('data/conversations.json', 'r') as f:
            data = json.load(f)
        
        # Update conversation in data
        for i, c in enumerate(data["conversations"]):
            if c["id"] == conversation["id"]:
                data["conversations"][i] = conversation
                break
        
        with open('data/conversations.json', 'w') as f:
            json.dump(data, f, indent=4)
        
        # Log the AI responses
        logger.info("AI Responses:")
        for ai_message in ai_responses:
            logger.info(f"AI Message: {ai_message.text}")
        
        return jsonify({
            'success': True,
            'user_message': user_message.to_dict(),
            'ai_messages': [msg.to_dict() for msg in ai_responses]
        })
        
    except Exception as e:
        logger.error(f"Error sending message: {str(e)}")
        return jsonify({'error': 'Failed to send message', 'details': str(e)}), 500

@app.route('/files/<file_id>')
@login_required
def serve_file(file_id):
    try:
        # Get file from storage
        file = ProjectFile.get_file_by_id(file_id)
        if not file:
            return jsonify({'error': 'File not found'}), 404

        # Verify file belongs to user's project
        project = project_manager.get_project_by_id(session['user_id'], file.project_id)
        if not project:
            return jsonify({'error': 'File not found'}), 404

        if file.file_location.exists():
            return send_file(
                file.file_location,
                as_attachment=True,
                download_name=file.name
            )
        return jsonify({'error': 'File not found'}), 404
    except Exception as e:
        logger.error(f"Error serving file: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred'}), 500

@app.route('/api/upload', methods=['POST'])
@login_required
def upload_files():
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400

        file = request.files['file']
        project_id = request.form.get('project_id')
        
        if not file.filename:
            return jsonify({'error': 'No file selected'}), 400
            
        if not project_id:
            return jsonify({'error': 'Project ID is required'}), 400

        # Verify project belongs to user
        project = project_manager.get_project_by_id(session['user_id'], project_id)
        if not project:
            return jsonify({'error': 'Project not found'}), 404

        # Create ProjectFile instance from upload
        project_file = ProjectFile.create_from_upload(file, project_id, UPLOAD_FOLDER)
        
        # Add file to project
        project.add_file(project_file)
        project_manager._save_projects()

        return jsonify({
            'success': True,
            'file': project_file.get_metadata()
        })

    except Exception as e:
        logger.error(f"Error in file upload: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred during upload'}), 500

@app.route('/api/projects/<project_id>/files', methods=['GET'])
@login_required
def get_project_files(project_id):
    try:
        # Verify project belongs to user
        project = project_manager.get_project_by_id(session['user_id'], project_id)
        if not project:
            return jsonify({'error': 'Project not found'}), 404

        # Get files for this project
        files = ProjectFile.get_project_files(project_id)
        files_metadata = [file.get_metadata() for file in files]

        return jsonify({
            'success': True,
            'files': files_metadata
        })

    except Exception as e:
        logger.error(f"Error getting project files: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred'}), 500

@app.route('/api/files/<file_id>', methods=['DELETE'])
@login_required
def delete_file(file_id):
    try:
        # Get file from storage
        file = ProjectFile.get_file_by_id(file_id)
        if not file:
            return jsonify({'error': 'File not found'}), 404

        # Verify file belongs to user's project
        project = project_manager.get_project_by_id(session['user_id'], file.project_id)
        if not project:
            return jsonify({'error': 'File not found'}), 404

        # Delete the file
        if file.delete():
            # Remove file from project
            project.files = [f for f in project.files if str(f.id) != file_id]
            project_manager._save_projects()
            return jsonify({'success': True})
        
        return jsonify({'error': 'Failed to delete file'}), 500

    except Exception as e:
        logger.error(f"Error deleting file: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred'}), 500

if __name__ == '__main__':
    app.run(debug=True) 