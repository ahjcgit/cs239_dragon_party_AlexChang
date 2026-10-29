import argparse,json,os
from pathlib import Path
from .session import GameSession

def main():
    p=argparse.ArgumentParser();p.add_argument('command',choices=['serve','run','episodes','replay','probe']);p.add_argument('--episode',default='E1',choices=['E1','E2','E3']);p.add_argument('--mode',default='human',choices=['human','autonomous']);p.add_argument('--backend',default='scripted',choices=['scripted','llm','codex']);p.add_argument('--port',type=int,default=8770);p.add_argument('--seed',type=int);p.add_argument('--runs-dir',default='../traces/runs');p.add_argument('--run');p.add_argument('--model',default=os.getenv('RPG_MODEL','qwen3.8-27b'));p.add_argument('--base-url',default=os.getenv('RPG_BASE_URL','http://127.0.0.1:11434/v1'));p.add_argument('--timeout',type=float,default=25);p.add_argument('--temperature',type=float,default=0);p.add_argument('--max-tokens',type=int,default=512);p.add_argument('--retries',type=int,default=0)
    p.add_argument('--no-thinking',action='store_true',help='Send optional enable_thinking=false chat template hint to compatible local servers')
    p.add_argument('--profile',default='all',help='Opt-in probe profile name or all')
    p.add_argument('--variant',default='natural',choices=['control','natural','diagnostic'])
    p.add_argument('--paired-control',action='store_true')
    p.add_argument('--require-presenter-key',action='store_true',help='Opt in to presenter authentication; local demo screens are open by default')
    p.add_argument('--experience',choices=['game','evidence'])
    p.add_argument('--codex-model',default='',help='Optional model override for Codex CLI; otherwise its built-in default')
    p.add_argument('--api-format',choices=['chat','responses'],default='chat')
    p.add_argument('--difficulty',choices=['classic','standard','challenging'])
    a=p.parse_args();a.experience=a.experience or ('game' if a.command=='serve' else 'evidence');a.difficulty=a.difficulty or ('standard' if a.command=='serve' else 'classic');opts={k:getattr(a,k) for k in ['episode','mode','backend','seed','runs_dir','model','base_url','timeout','temperature','max_tokens','retries','no_thinking','api_format','difficulty','codex_model','experience']};opts['api_key']=os.getenv('RPG_API_KEY',os.getenv('OPENAI_API_KEY','') if a.api_format=='responses' else '')
    if a.command=='probe':
        from .probes import run_suite,profiles
        if a.backend!='llm':p.error('Probe runs require explicit --backend llm; no scripted model replacements are used')
        if a.profile!='all' and a.profile not in profiles():p.error('Unknown profile; choose '+', '.join(profiles()))
        if a.runs_dir=='../traces/runs':opts['runs_dir']='../traces/adversarial'
        run_suite(a.profile,a.variant,a.paired_control,**opts)
    elif a.command=='serve':
        from .web import create_app
        import tempfile
        app=create_app(opts,presenter_key=os.getenv('RPG_PRESENTER_KEY'),require_presenter_key=a.require_presenter_key)
        if a.require_presenter_key and not os.getenv('RPG_PRESENTER_KEY'):
            with tempfile.NamedTemporaryFile(mode='w',prefix='dragon-party-presenter-',suffix='.key',delete=False) as f:
                f.write(app.presenter_key);print('Private presenter key file (owner-only): '+f.name,flush=True)
        print('Spectator: /spectator · Evidence: /evidence · '+('presenter key required' if a.require_presenter_key else 'local demo access: no presenter key'),flush=True)
        app.run(host='0.0.0.0',port=a.port,debug=False,threaded=True)
    elif a.command=='replay':
        data=json.loads((Path(a.run)/'public_replay.json').read_text());print(json.dumps(data['config'],indent=2))
        for e in data['frames'][-1]['log']:print(e['text'])
        print(json.dumps(data['result'],indent=2))
    else:
        for episode in (['E1','E2','E3'] if a.command=='episodes' else [a.episode]):
            s=GameSession(**(opts|{'episode':episode,'mode':'autonomous'}))
            for _ in range(60):
                if s.finished:break
                s.step()
            print(str(s.directory));print((s.directory/'result.json').read_text())
if __name__=='__main__':main()
