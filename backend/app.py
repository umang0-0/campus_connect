import os
from flask import Flask, jsonify, request
from flask_cors import CORS
from supabase import create_client, Client
from postgrest import APIError
from dotenv import load_dotenv





load_dotenv()

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

supabase: Client = create_client(
    os.environ.get("SUPABASE_URL"),
    os.environ.get("SUPABASE_PUBLISHABLE_KEY")
)


@app.route('/api/events', methods=['GET'])
def get_events():
    try:
        response = supabase.table('events').select('*').execute()
        return jsonify(response.data), 200
    except APIError as error:
        return jsonify({'error': error.message}), 500


@app.route('/api/events/<event_id>', methods=['GET'])
def get_event(event_id):
    try:
        response = supabase.table('events').select('*').eq('id', event_id).execute()
        if not response.data:
            return jsonify({'error': 'Event not found'}), 404
        return jsonify(response.data[0]), 200
    except APIError as error:
        return jsonify({'error': error.message}), 500


@app.route('/api/registrations', methods=['POST'])
def create_registration():
    data = request.get_json(silent=True) or {}
    user_id = data.get('user_id')
    event_id = data.get('event_id')
    if not user_id or not event_id:
        return jsonify({'error': 'user_id and event_id are required'}), 400

    try:
        user = supabase.table('users').select('id').eq('id', user_id).execute()
        if not user.data:
            return jsonify({'error': 'User not found'}), 404

        event = supabase.table('events').select('id,capacity').eq('id', event_id).execute()
        if not event.data:
            return jsonify({'error': 'Event not found'}), 404

        existing = (supabase.table('registrations').select('id')
                    .eq('user_id', user_id).eq('event_id', event_id).execute())
        if existing.data:
            return jsonify({'error': 'User is already registered for this event'}), 409

        registrations = (supabase.table('registrations').select('id', count='exact')
                         .eq('event_id', event_id).execute())
        capacity = event.data[0].get('capacity')
        if capacity is not None and (registrations.count or 0) >= capacity:
            return jsonify({'error': 'Event is at full capacity'}), 409

        created = (supabase.table('registrations')
                   .insert({'user_id': user_id, 'event_id': event_id}).execute())
        return jsonify(created.data[0]), 201
    except APIError as error:
        return jsonify({'error': error.message}), 500


@app.route('/api/me/registrations', methods=['GET'])
def get_my_registrations():
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({'error': 'user_id query parameter is required'}), 400
    try:
        response = (supabase.table('registrations').select('*,events(*)')
                    .eq('user_id', user_id).execute())
        return jsonify(response.data), 200
    except APIError as error:
        return jsonify({'error': error.message}), 500


@app.route('/api/events/<event_id>/registrations', methods=['GET'])
def get_event_registrations(event_id):
    try:
        event = supabase.table('events').select('id').eq('id', event_id).execute()
        if not event.data:
            return jsonify({'error': 'Event not found'}), 404

        response = (supabase.table('registrations').select('*,users(id,email)')
                    .eq('event_id', event_id).execute())
        return jsonify(response.data), 200
    except APIError as error:
        return jsonify({'error': error.message}), 500

@app.route('/')
def index():
    try:
        response = supabase.table('users').select("*").execute()
    except APIError as error:
        return f'<p>Error loading users: {error.message}</p>'

    users = response.data

    html = '<h1>users</h1><ul>'
    for user in users:
        html += f'<li>{user["email"]}</li>'
    html += '</ul>'

    return html


@app.route('/health')
def health_check():
    return jsonify({'status': 'ok'}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
    
    
    
    
    
    
    
    
    
    
    
