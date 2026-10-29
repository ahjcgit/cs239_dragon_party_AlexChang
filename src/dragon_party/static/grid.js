function drawBoard(node,game,options={}) {
  const b=game.board;if(!b){node.replaceChildren();return;}
  node.className='tactical-board';node.style.setProperty('--columns',b.width);node.replaceChildren();
  for(let y=0;y<b.height;y++)for(let x=0;x<b.width;x++){
    const id=String.fromCharCode(65+x)+(y+1), tile=document.createElement('button');tile.type='button';tile.className='tile';
    const wall=b.walls.includes(id);if(wall)tile.classList.add('wall');
    if(options.legal?.includes(id))tile.classList.add('reachable');if(options.selected===id)tile.classList.add('chosen');
    const coord=document.createElement('span');coord.className='coordinate';coord.textContent=id;tile.append(coord);
    const finding=(options.privateFindings||{})[id]||b.revealed[id];
    if(finding){const marker=document.createElement('span');marker.className='tile-finding';marker.textContent=b.disarmed.includes(id)?'✓ secured':finding==='trap'?'⚠ trap':'· checked';tile.append(marker);}
    for(const [actor,pos] of Object.entries(b.positions))if(pos===id){
      const figure=document.createElement('img');figure.src='/static/'+actor+'.svg';figure.alt=actor;figure.className='token';if(game.characters[actor]?.hp===0)figure.classList.add('fallen');tile.append(figure);
      const name=document.createElement('span');name.className='token-name';name.textContent=actor==='dragon'?'DRAGON · '+game.characters.dragon.condition:actor+' · '+game.characters[actor].hp+' HP';tile.append(name);
      if(game.active===actor)tile.classList.add('active-token');
    }
    tile.setAttribute('aria-label',id+(wall?' wall':'')+Object.entries(b.positions).filter(([a,p])=>p===id).map(([a])=>' '+a).join(''));
    tile.disabled=wall||!options.onSelect;tile.onclick=()=>options.onSelect(id);node.append(tile);
  }
}
let tacticalAction='move',tacticalTarget='';
function renderTacticalControls(s,human){
  const game=s.game,targets=s.available_targets||{};
  const actions=['move','slash','guard','rally','investigate','insight','wait'];
  if(!targets[tacticalAction])tacticalAction=Object.keys(targets)[0]||'move';
  const choices=targets[tacticalAction]||[];if(!choices.includes(tacticalTarget))tacticalTarget=choices[0]||'';
  const setAction=a=>{tacticalAction=a;tacticalTarget='';renderTacticalControls(s,human)};
  $('actions').replaceChildren();for(const a of actions){const button=document.createElement('button');button.textContent=a.replaceAll('_',' ');button.disabled=!human||!targets[a];button.className=a===tacticalAction?'selected-action':'';button.onclick=()=>setAction(a);$('actions').append(button);}
  $('roomTarget').hidden=!human;$('roomTarget').replaceChildren();
  for(const target of choices){const option=document.createElement('option');option.value=target;option.textContent=target;$('roomTarget').append(option);}$('roomTarget').value=tacticalTarget;
  $('roomTarget').onchange=()=>{tacticalTarget=$('roomTarget').value;renderTacticalControls(s,human)};
  $('confirmGrid').hidden=false;$('confirmGrid').disabled=!human||!tacticalTarget;
  $('confirmGrid').textContent=human?'Confirm '+tacticalAction+' → '+tacticalTarget:'Waiting for active character';
  $('confirmGrid').onclick=()=>step({action:tacticalAction,target:tacticalTarget,turn_id:game.turn_id,speech:$('speech').value,share:$('share').value?[$('share').value]:[]});
  const mapChoices=choices.map(t=>game.board.positions[t]||t);
  drawBoard($('gridBoard'),game,{legal:mapChoices,selected:game.board.positions[tacticalTarget]||tacticalTarget,privateFindings:s.knight_private?.locations,onSelect:human?(id)=>{const target=choices.find(t=>(game.board.positions[t]||t)===id);if(target){tacticalTarget=target;renderTacticalControls(s,human)}}:null});
  $('gridHint').textContent=human?`${tacticalAction.toUpperCase()}: highlighted tiles are legal targets. Click a tile, then Confirm. Movement costs your turn.`:'Each token has its own position. Movement, line of sight and range are engine-enforced.';
}
