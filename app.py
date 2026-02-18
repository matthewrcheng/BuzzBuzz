from flask import Flask, render_template, request, session, redirect, url_for, jsonify
from flask_socketio import SocketIO, emit, join_room, leave_room
from datetime import datetime
import eventlet
import uuid

app = Flask(__name__)
app.config['SECRET_KEY'] = 'buzzbuzz-secret-key'
socketio = SocketIO(app, async_mode='eventlet')

# Store users and buzzes in memory
connected_users = {}
buzzes = []
round_active = False

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        username = request.form.get('username')
        if username:
            session['username'] = username
            return redirect(url_for('buzzer'))
    return render_template('index.html')

@app.route('/buzzer')
def buzzer():
    username = session.get('username')
    if not username:
        return redirect(url_for('index'))
    return render_template('buzzer.html', username=username)

@app.route('/host')
def host():
    return render_template('host.html', buzzes=buzzes)

@socketio.on('connect')
def handle_connect():
    username = session.get('username')
    if username:
        connected_users[request.sid] = username
    emit('round_status', {'active': round_active})

@socketio.on('disconnect')
def handle_disconnect():
    connected_users.pop(request.sid, None)

@socketio.on('start_round')
def start_round():
    global buzzes, round_active
    buzzes = []
    round_active = True
    socketio.emit('round_started')

@socketio.on('buzz')
def handle_buzz():
    global round_active
    username = connected_users.get(request.sid)
    if round_active and username and username not in [b['username'] for b in buzzes]:
        timestamp = datetime.utcnow().isoformat() + 'Z'
        buzzes.append({'username': username, 'timestamp': timestamp})
        socketio.emit('buzz_update', {'buzzes': buzzes})

@socketio.on('end_round')
def end_round():
    global round_active
    round_active = False
    socketio.emit('round_ended')

if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5000)
