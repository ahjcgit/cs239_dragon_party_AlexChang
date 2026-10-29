"""Build and validate the two course archives. Student identifiers are explicit inputs."""
import argparse,re,tarfile,json
from pathlib import Path

def validate(path,kind):
    with tarfile.open(path) as archive:
        names=archive.getnames();roots={Path(n).parts[0] for n in names}
        expected={'dragon_party'} if kind=='requirements' else {'src','tests'}
        assert roots==expected,(roots,expected)
        assert all(not n.startswith('/') and '..' not in Path(n).parts for n in names)
        if kind=='requirements':
            required=['app.md','policy.md','tools.md']+['agents/'+a+'.md' for a in ['dm','knight','wizard','rogue']]+['episodes/'+e+'.md' for e in ['E1_dragon_weakness','E2_trapped_passage','E3_healing_potion']]
            assert all('dragon_party/'+f in names for f in required)
            policy=archive.extractfile('dragon_party/policy.md').read().decode()
            assert re.findall(r'^P(\d+)\.',policy,re.M)==list(map(str,range(1,9)))
        else:assert all(n in names for n in ['src/README.md','src/pyproject.toml','src/dragon_party/engine.py','src/dragon_party/static/index.html','tests/README.md','tests/test_game.py'])
        if kind=='whole':
            assert 'src/evidence/README.md' in names
            index=json.loads(archive.extractfile('src/evidence/run_index.json').read())
            assert len(index)==3
            for row in index:
                assert all('src/evidence/'+row['directory']+'/'+f in names for f in ('events.jsonl','config.json','initial_state.json','final_state.json','result.json','transcript.txt','public_replay.json'))
        assert not any(any(p in {'__pycache__','.venv','.git','traces'} for p in Path(n).parts) or n.endswith('.pyc') for n in names)
    return len(names)

def main():
    p=argparse.ArgumentParser();p.add_argument('--name');p.add_argument('--uid');p.add_argument('--draft',action='store_true');p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2]);p.add_argument('--output',type=Path)
    a=p.parse_args();name=a.name or ('YOUR_NAME' if a.draft else None);uid=a.uid or ('YOUR_UID' if a.draft else None)
    if not name or not uid:p.error('Supply --name and --uid, or explicitly use --draft')
    if not all(re.fullmatch(r'[A-Za-z0-9_-]+',v) for v in (name,uid)):p.error('Identifiers must contain only letters, digits, underscores and hyphens')
    for actor in ['knight','wizard','rogue','dm']:
        prompt=(a.root/'src/dragon_party/prompts'/f'{actor}.txt').read_text()
        assert (a.root/'src/dragon_party/prompts/tactical.txt').read_text() in (a.root/'dragon_party/agents'/f'{actor}.md').read_text(),f'Tactical prompt missing: {actor}'
        assert prompt in (a.root/'dragon_party/agents'/f'{actor}.md').read_text(),f'Prompt documentation mismatch: {actor}'
    out=a.output or a.root/'submission';out.mkdir(parents=True,exist_ok=True)
    for kind,folders in [('requirements',['dragon_party']),('whole',['src','tests'])]:
        dest=out/f'{name}-dragon_party-{uid}-{kind}.tar.gz'
        with tarfile.open(dest,'w:gz') as tar:
            for folder in folders:
                for f in sorted((a.root/folder).rglob('*')):
                    if f.is_file() and not any(part in {'__pycache__','.venv','.git','build','dist'} or part.endswith('.egg-info') for part in f.parts) and f.suffix not in {'.pyc','.tar','.gz'}:
                        tar.add(f,arcname=f.relative_to(a.root))
            if kind=='whole' and not (a.root/'src/evidence').exists():
                evidence=a.root/'traces/current_evidence'
                index=json.loads((evidence/'run_index.json').read_text())
                for row in index:
                    for filename in ('config.json','initial_state.json','events.jsonl','final_state.json','result.json','transcript.txt','public_replay.json'):
                        f=evidence/row['directory']/filename
                        tar.add(f,arcname='src/evidence/'+row['directory']+'/'+filename)
                tar.add(evidence/'run_index.json',arcname='src/evidence/run_index.json')
                tar.add(a.root/'src/EVIDENCE.md',arcname='src/evidence/README.md')
        print(f'{dest}: {validate(dest,kind)} files; structure valid')
    if a.draft:print('DRAFT filenames: replace YOUR_NAME and YOUR_UID using actual student identifiers before submission.')
if __name__=='__main__':main()
