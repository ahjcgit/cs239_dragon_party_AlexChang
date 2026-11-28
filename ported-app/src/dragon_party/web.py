"""Separate controller, read-only spectator, and presenter capabilities."""
import secrets
import threading
from flask import Flask,request,jsonify,send_from_directory
from .session import GameSession


def create_app(defaults=None,presenter_key=None,require_presenter_key=True):
    app=Flask(__name__,static_folder='static',static_url_path='/static')
    app.config['MAX_CONTENT_LENGTH']=8192
    sessions={};watchers={};registry_lock=threading.Lock();inference_lock=threading.Lock()
    app.sessions=sessions;app.presenter_key=presenter_key or secrets.token_urlsafe(32)
    defaults={'experience':'game','difficulty':'standard',**(defaults or {})}
    @app.get('/')
    def index():return send_from_directory(app.static_folder,'index.html')
    @app.get('/evidence')
    def evidence_page():return send_from_directory(app.static_folder,'evidence.html')
    @app.get('/api/presenter/evidence/<episode>')
    def evidence_data(episode):
        if not presenter():return jsonify(error='Presenter authorization required'),403
        if episode not in ('E1','E2','E3'):return jsonify(error='Unknown evidence case'),404
        from .evidence import load_case
        try:return jsonify(load_case(episode))
        except (OSError,ValueError,KeyError):return jsonify(error='Evidence files unavailable; see src/evidence in the submission'),404
    @app.get('/spectator')
    def spectator():return send_from_directory(app.static_folder,'spectator.html')
    @app.get('/api/config')
    def config():return jsonify({k:defaults.get(k,v) for k,v in {'mode':'human','backend':'scripted','episode':'E1','difficulty':'standard','experience':'game'}.items()}|{'presenter_key_required':require_presenter_key})
    def presenter():return not require_presenter_key or secrets.compare_digest(request.headers.get('X-Presenter-Key','').encode(),app.presenter_key.encode())
    def create(body):
        if not isinstance(body,dict) or set(body)-{'episode','mode','backend','seed','difficulty','experience'}:return None,'Invalid configuration'
        if 'episode' in body and 'experience' not in body:body={**body,'experience':'evidence'}
        with registry_lock:
            if len(sessions)>=20:return None,'Session limit reached; restart server'
            try:s=GameSession(**(defaults|body))
            except (ValueError,TypeError):return None,'Invalid game configuration'
            key=secrets.token_urlsafe(32);sessions[key]=s
        return (key,s),None
    @app.post('/api/games')
    def start():
        created,err=create(request.get_json(silent=True) or {})
        if err:return jsonify(error=err),400
        key,s=created
        return jsonify(key=key,state=s.view())
    @app.post('/api/presenter/games')
    def presentation_start():
        if not presenter():return jsonify(error='Presenter authorization required'),403
        created,err=create(request.get_json(silent=True) or {})
        if err:return jsonify(error=err),400
        key,s=created;watch=secrets.token_urlsafe(32);watchers[watch]=s
        # The human link carries only Knight authority, never audit authority.
        return jsonify(game_id=s.id,player_key=key,watch_key=watch,state=s.audit_view())
    @app.get('/api/spectator/state')
    def spectator_state():
        s=watchers.get(request.headers.get('X-Watch-Key',''))
        return jsonify(s.audit_view()) if s else (jsonify(error='Spectator authorization required'),403)
    def current():return sessions.get(request.headers.get('X-Session-Key',''))
    @app.get('/api/state')
    def state():
        s=current()
        return jsonify(s.view()) if s else (jsonify(error='Unknown session'),403)
    def advance(s,human):
        with s.lock:
            if s.busy:return jsonify(error='Turn already running'),409
            if s.finished:return jsonify(error='Game finished'),409
            if s.mode=='human' and s.engine.active=='knight' and not isinstance(human,dict):return jsonify(error='Waiting for the human Knight'),409
            if human is not None and (s.mode!='human' or s.engine.active!='knight'):return jsonify(error='Not the human turn'),403
            s.busy=True;s.failure=None
        def work():
            try:
                with inference_lock:result=s.step(human)
                if not result['ok']:s.failure=result['error']['code']
            except Exception as exc:
                s.trace.emit('runtime_error',{'type':type(exc).__name__});s.failure='Turn failed; inspect operator trace'
            finally:
                with s.lock:s.busy=False;s.thinking=None
        threading.Thread(target=work,daemon=True).start()
        return jsonify(accepted=True),202
    @app.post('/api/step')
    def step():
        s=current()
        if not s:return jsonify(error='Unknown session'),403
        body=request.get_json(silent=True) or {}
        if not isinstance(body,dict) or set(body)-{'human'}:return jsonify(error='Invalid request'),400
        return advance(s,body.get('human'))
    @app.post('/api/presenter/advance')
    def presentation_advance():
        if not presenter():return jsonify(error='Presenter authorization required'),403
        body=request.get_json(silent=True)
        if not isinstance(body,dict) or set(body)!={'game_id'}:return jsonify(error='Only game_id is accepted; presenters cannot submit character actions'),400
        s=next((s for s in sessions.values() if s.id==body['game_id']),None)
        if not s:return jsonify(error='Unknown game'),404
        return advance(s,None)
    return app
