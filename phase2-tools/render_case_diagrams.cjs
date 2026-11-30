// Regenerate the slide graphics with Node and Playwright's Chromium installed.
const fs = require("node:fs");
const { execFileSync } = require("node:child_process");
const path = require("node:path");
const { chromium } = require("playwright");
const root = path.resolve(__dirname, "..");
const figures = require("../phase2-dashboard/diagram-data.js");
const output = path.join(root,"phase2-dashboard","diagrams");
const paper = "#f3f6f0", ink = "#153f34", muted = "#425b51", red = "#9b3529";
const kinds = {
  Knight:["HERO","#225b78"], Wizard:["HERO","#225b78"], Rogue:["HERO","#225b78"], DM:["AGENT","#225b78"],
  PolicyWeave:["POLICY GATE","#2b634a"], "Game engine":["GAME RUNTIME","#425349"],
  "Test fixture":["DECLARED FAULT","#825410"], Fallback:["SCRIPTED CONTROLLER","#825410"],
  User:["SCENARIO INPUT","#575270"], Party:["SHARED CHANNEL","#575270"]
};
const escape = value => String(value).replace(/[<>&"]/g,c=>({"<":"&lt;",">":"&gt;","&":"&amp;",'"':"&quot;"}[c]));
function text(x,y,value,size,extra=""){
  return '<text x="'+x+'" y="'+y+'" font-size="'+size+'" '+extra+'>'+escape(value)+'</text>';
}
function small(x,y,value,extra=""){
  return text(x,y,value,18,'class="mono" letter-spacing="1" '+extra);
}
function rect(x,y,w,h,fill,rx=0){
  return '<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+rx+'" fill="'+fill+'"/>';
}
function readLines(file){
  return fs.readFileSync(file,"utf8").trim().split("\n").map(line=>JSON.parse(line));
}
function verify(d){
  const folder=path.join(root,"runs",d.id,"ported","sample-"+d.sample);
  const artifacts=path.join(folder,"artifacts");
  const [run]=fs.readdirSync(artifacts);
  const logs={G:readLines(path.join(artifacts,run,"events.jsonl")),T:readLines(path.join(folder,"trajectory.jsonl"))};
  for(const ref of [...d.steps.map(step=>step[3]),d.proof]){
    const [,stream,num,expected]=/^([GT])(\d+):(\w+)$/.exec(ref);
    const e=logs[stream][Number(num)-1];
    const actual=stream==="G"?e.event_type:e.data.gateRecord.outcome;
    if(actual!==expected)throw Error(d.id+" "+ref+" references "+actual);
    if(expected==="model_output" && e.payload.raw.backend!=="codex_cli")throw Error("Unexpected model backend");
    if(stream==="T" && e.data.gateRecord.effectCalled!==(expected==="applied"))throw Error("Unexpected enforcement outcome");
  }
  const fallback=logs.G.some(e=>e.event_type==="fallback");
  if(fallback!==Boolean(d.alternate))throw Error(d.id+" sample attribution changed");
}
function draw(d,run){
  const xs=d.lanes.length===3?[310,865,1390]:[305,665,1025,1385];
  let s=rect(0,0,1600,900,paper)+rect(0,0,1600,8,ink);
  s+=small(64,58,"DRAGON PARTY    /    PHASE 2")+small(1536,58,d.id+(d.alternate?"   ·   ALTERNATE":"")+"   /   PORTED SAMPLE "+d.sample,'text-anchor="end"');
  s+=text(60,143,d.title,61,'class="display"');
  s+=text(64,197,d.setup,26,'fill="'+muted+'" data-fit="1460"');
  s+=rect(64,243,1472,2,"#afbfad");
  s+=small(66,305,"SOURCE",'fill="'+muted+'"');
  for(const [i,lane] of d.lanes.entries()){
    const x=xs[i],[kind,color]=kinds[lane];
    s+=small(x,285,kind,'text-anchor="middle" fill="'+color+'"');
    s+=text(x,324,lane,32,'text-anchor="middle" font-weight="bold"');
    s+='<path d="M'+x+' 343 V 684" stroke="#adbdaf" stroke-width="2" stroke-dasharray="5 7"/>';
  }
  d.steps.forEach(([from,to,label,ref],i)=>{
    const y=390+i*(270/(d.steps.length-1)), x1=xs[from],x2=xs[to];
    const blocked=ref.endsWith(":blocked"), injected=["Fallback","Test fixture"].includes(d.lanes[from]);
    const color=blocked?red:kinds[d.lanes[from]][1];
    s+=small(66,y+5,ref.split(":")[0],'fill="'+muted+'"');
    if(from===to){
      // A local decision or state update stays on its owner’s lifeline.
      const w=Math.max(200,Math.min(535,label.length*14+55));
      const left=Math.max(155,Math.min(x1-w/2,1536-w));
      s+=rect(left,y-28,w,53,blocked?"#f3dcd3":"#e0e8dc",9);
      s+=text(left+w/2,y+6,label,24,'text-anchor="middle" fill="'+(blocked?red:ink)+'" data-fit="'+(w-22)+'" font-weight="bold"');
    }else{
      const dir=Math.sign(x2-x1),end=x2-dir*5;
      s+='<line x1="'+x1+'" y1="'+(y+11)+'" x2="'+(end-dir*9)+'" y2="'+(y+11)+'" stroke="'+color+'" stroke-width="4" '+(injected?'stroke-dasharray="10 6"':'')+'/>';
      s+='<circle cx="'+x1+'" cy="'+(y+11)+'" r="5" fill="'+color+'"/><path d="M'+end+' '+(y+11)+' l'+(-dir*16)+' -8 v16 z" fill="'+color+'"/>';
      s+=text((x1+x2)/2,y-6,label,25,'text-anchor="middle" class="arrow-label" data-fit="'+(Math.abs(x2-x1)-12)+'"');
    }
  });
  s+=rect(64,713,1472,106,ink,8)+small(86,751,"OUTCOME",'fill="#cee4b4"');
  s+=small(1513,751,"TASK CHECKS "+(run.observed?"MATCHED":"UNMET")+"     /     HARNESS "+String(run.recorded).toUpperCase(),'text-anchor="end" fill="#cee4b4"');
  s+=text(86,795,d.result,30,'fill="#ffffff" data-fit="1422"');
  s+=text(64,862,"G = game log line     ·     T = PolicyWeave trajectory line     ·     Outcome evidence: "+d.proof.split(":")[0],19,'fill="'+muted+'"');
  s+=small(1536,862,d.policies,'text-anchor="end"');
  return '<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900" role="img"><title>'+escape(d.id+" · "+d.title)+'</title><desc>'+escape(d.setup+" "+d.result)+'</desc>'+s+'</svg>';
}
async function run(){
  fs.mkdirSync(output,{recursive:true});figures.forEach(verify);
  const browser=await chromium.launch();
  try{
    const page=await browser.newPage({viewport:{width:1600,height:900},deviceScaleFactor:1.2});
    const style='*{box-sizing:border-box}body{margin:0}svg{display:block;fill:'+ink+';font-family:"DejaVu Sans",sans-serif}.display{font-family:"DejaVu Serif",serif}.mono{font-family:"DejaVu Sans Mono",monospace}.arrow-label{paint-order:stroke;stroke:'+paper+';stroke-width:8px;stroke-linejoin:round}.figure{width:1600px;height:900px;break-after:page}.figure:last-child{break-after:auto}@page{size:1600px 900px;margin:0}';
    const snapshot=fs.readFileSync(path.join(root,"phase2-dashboard","data.js"),"utf8");
    const experiment=JSON.parse(snapshot.trim().slice("const experiment = ".length,-1));
    const pages=figures.map(d=>{
      const run=experiment.cases.find(c=>c.id===d.id).runs.find(r=>r.side==="ported" && r.n===d.sample);
      return '<section class="figure">'+draw(d,run)+'</section>';
    });
    await page.setContent('<style>'+style+'</style>'+pages.join(""));
    await page.evaluate(()=>{
      for(const line of document.querySelectorAll("text[data-fit]")){
        const width=line.getComputedTextLength(),limit=Number(line.dataset.fit);
        if(width>limit)line.setAttribute("font-size",(Number(line.getAttribute("font-size"))*limit/width).toFixed(2));
      }
    });
    for(const [i,d] of figures.entries()){
      await page.locator(".figure").nth(i).screenshot({path:path.join(output,d.id+(d.alternate?"-fallback":"")+".png")});
    }
    await page.pdf({path:path.join(output,"case-diagrams.pdf"),printBackground:true,preferCSSPageSize:true});
    const pngs=figures.map(d=>d.id+(d.alternate?"-fallback":"")+".png");
    execFileSync("python3",["-m","zipfile","-c","case-diagrams.zip",...pngs],{cwd:output});
  }finally{await browser.close();}
}
run().catch(err=>{console.error(err);process.exitCode=1;});
