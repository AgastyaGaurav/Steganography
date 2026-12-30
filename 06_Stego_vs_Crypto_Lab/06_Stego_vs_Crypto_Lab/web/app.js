"use strict";
const p = PROJECT;
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, ch => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[ch]));
const pretty = s => s.replaceAll("_"," ");
const size = n => Number(n).toLocaleString("en-US") + " B";
const bytes = str => new TextEncoder().encode(str).length;
const live = location.protocol === "http:" && location.hostname === "127.0.0.1";
const icons = {
  upload:"M12 16V3 M7 8l5-5 5 5 M4 15v5h16v-5",
  down:"M12 3v13 M7 11l5 5 5-5 M4 16v5h16v-5",
  run:"M4 12h16m-6-6 6 6-6 6",
  edit:"M4 4h16v16H4zM4 10h16M4 15h16M10 4v16",
  media:"M3 4h18v16H3zM3 17l6-6 4 4 3-3 5 5M15 8h1",
  code:"M8 6l-6 6 6 6m8-12 6 6-6 6m-3-15-2 18",
  tune:"M4 7h6m4 0h6M4 17h10m4 0h2M10 4v6h4V4zM14 14v6h4v-6z",
  refresh:"M4 9a8.5 8.5 0 1 1 0 7M4 3v6h6",
  moon:"M20 14A9 9 0 0 1 10 3a9 9 0 1 0 10 11",
  sun:"M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0",
  chart:"M4 20V9h3v11zM11 20V4h3v16zM18 20v-7h3v7z",
  lock:"M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3m-4 4v3",
  plus:"M4 12h16M12 4v16",
  cross:"M6 6l12 12M6 18 18 6",
  check:"M4 12l6 6L20 6",
  book:"M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
  text:"M6 3h9l4 4v14H6zM9 12h7m-7 4h5"
};
const icon = id => `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${icons[id]}"/></svg>`;
const button = (id, text, glyph="", cls="") => `<button type="button" class="${cls}" id="${id}">${glyph ? icon(glyph):""}${esc(text)}</button>`;
const heading = (name,glyph,action="") => `<div class="heading"><div class="row"><h2>${icon(glyph)}${esc(name)}</h2>${action}</div></div>`;
const tiles = pairs => '<div class="tiles">'+pairs.map(([label,value]) =>
  `<div class="tile"><div class="meta">${esc(label)}</div><span class="value">${esc(value)}</span></div>`).join("")+'</div>';
const runButton = label => `<div><button id="run" class="primary">${esc(label)} ${icon("run")}</button><p role="alert" id="error" class="error" hidden></p></div>`;
const download = (id,title) => button(id,title,"down");
const fileButton = (id,label,accept="",multiple=false) =>
  `<input type="file" id="${id}" accept="${accept}" ${multiple?"multiple":""}>${button(id+"Pick",label,"upload")}`;
function picker(id, callback) {
  $(id+"Pick").onclick=()=>$(id).click();
  $(id).onchange=async e=>{
    const selected=Array.from(e.target.files);
    e.target.value="";
    if(!selected.length)return;
    try{
      if(selected.reduce((n,item)=>n+item.size,0)>15*1024*1024)throw Error("Select files totaling 15 MiB or less.");
      await callback(selected);
    }catch(err){showError(err.message);}
  };
}
function base64(item) {
  return new Promise((resolve,reject)=>{
    const reader=new FileReader();
    reader.onerror=()=>reject(Error("Cannot read the selected file."));
    reader.onload=()=>resolve(reader.result.split(",")[1]);
    reader.readAsDataURL(item);
  });
}
function save(name,content,encoded=false){
  const data = encoded ? Uint8Array.from(atob(content), c=>c.charCodeAt(0)) : content;
  const link=document.createElement("a");
  link.href=URL.createObjectURL(new Blob([data],{type:"application/octet-stream"}));
  link.download=name;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(()=>URL.revokeObjectURL(link.href),30000);
}
function showError(message=""){
  $("error").textContent=message;
  $("error").hidden=!message;
}
function recording(report,extra=""){
  return `<div class="stack">${extra}<pre class="terminal">${esc(report)}</pre></div>`;
}
let demoIndex=0, mode="forward", revision=0, reportFile=null;
const sample=()=>p.demos[demoIndex];
function edited(){
  revision++;
  showError();
  if(mode==="forward")reportFile=null;
  if($("output")){
    $("output").innerHTML='<p class="sub">Input changed. Run again to refresh the result.</p>';
  }
}
function connectRun(build, render) {
  const run=$("run");
  run.onclick=async ()=>{
    if(!live){
      $("notice").hidden=false;
      $("notice").scrollIntoView({block:"center"});
      return;
    }
    const stamp=revision;
    const label=run.innerHTML;
    run.disabled=true;
    run.textContent="Working…";
    showError();
    try{
      const request=await build();
      const body=JSON.stringify({dataset:demoIndex?"practice":"example",...request});
      const response=await fetch("/api/run",{method:"POST",headers:{"Content-Type":"application/json"},body});
      const data=await response.json();
      if(stamp!==revision)return;
      if(!response.ok)throw Error(data.error||"Run failed");
      render(data);
      if($("pass"))$("pass").value="";
      if(innerWidth<760)$("output").scrollIntoView({block:"center",behavior:"smooth"});
    }catch(err){
      if(stamp===revision){
        $("output").innerHTML="";
        showError(err.message==="Load failed"?"Restart the local server with python studio.py.":err.message);
      }
    }finally{
      run.innerHTML=label;
      run.disabled=false;
    }
  };
}
function workspace(){
  revision++;
  const toggle=["stego","seal"].includes(p.kind);
  const choices=p.kind==="seal"?["Encrypt","Decrypt"]:["Encode","Decode"];
  const switcher=toggle ? choices.map((label,i)=>button("switch"+i,label,i?"down":"upload",i===Number(mode==="reverse")?"active":"")).join("") :
    ["Example","Practice data"].map((label,i)=>button("switch"+i,label,"",i===demoIndex?"active":"")).join("");
  $("work").innerHTML=`<div class="toolbar">
    <div class="strip">${switcher}</div>
    <div class="mini"><span class="status">${live?"Local engine":"Sample preview"}</span>
      ${toggle?button("dataset",demoIndex?"Use example":"Practice data","edit"):""}
      ${button("reset","Reset","refresh")}</div></div><div class="grid" id="panels"></div>`;
  $("reset").onclick=()=>{reportFile=null;workspace();};
  if(toggle)$("dataset").onclick=()=>{demoIndex=1-demoIndex;reportFile=null;workspace();};
  [0,1].forEach(i=>$("switch"+i).onclick=()=>{
    if(toggle)mode=i?"reverse":"forward";else demoIndex=i;
    workspace();
  });
  buildWorkspace();
  if(!live){
    $("run").innerHTML='Enable local runs '+icon("run");
  }
}
function navigate(page){
  for(const [key,id] of Object.entries({workspace:"work",practice:"lesson",guide:"manual"})){
    $(id).hidden=page!==key;
    $(key).classList.toggle("active",page===key);
    $(key).setAttribute("aria-pressed",String(page===key));
  }
  $("notice").hidden=live||page!=="workspace";
}
function learn(){
  $("lesson").innerHTML=`<div class="grid"><article class="card stack">
    ${heading("Practice challenge","book",'<span class="tag">02 / 02</span>')}
    <h2>${esc(p.question)}</h2>
    <label class="field">Your prediction<input id="answer" autocomplete="off" placeholder="Type a short answer"></label>
    <div class="mini">${button("check","Check answer","check","active")}${button("reveal","Show solution")}</div>
    <div class="result" id="feedback" role="status" hidden></div>
    <h3>Try a variation</h3><p class="muted">${esc(p.extend)}</p></article>
    <article class="card stack">${heading("Practice run","chart")}
      <p class="sub">Recorded output from the second dataset in the assets folder.</p>
      ${recording(p.demos[1].report)}
      ${button("loadPractice","Open practice data","run")}</article></div>`;
  function show(answer){
    $("feedback").hidden=false;
    $("feedback").textContent=answer;
  }
  $("check").onclick=()=>show($("answer").value.trim().toLowerCase()===p.answer.toLowerCase()?
      "Correct. "+p.reason:"Try again. Use the values in the practice run.");
  $("answer").onkeydown=e=>{if(e.key==="Enter")$("check").click();};
  $("reveal").onclick=()=>show("Answer — "+p.answer+". "+p.reason);
  $("loadPractice").onclick=()=>{demoIndex=1;mode="forward";reportFile=null;workspace();navigate("workspace");};
  $("manual").innerHTML=`<div class="grid prose"><article class="card stack">
    ${heading("How it works","book")}<p>${esc(p.description)}</p>
    <h3>Inputs and limits</h3><p>${esc(p.guide).replaceAll(String.fromCharCode(96),"")}</p>
    <h3>Files in this example</h3><pre>${p.names.map((name,i)=>esc(name)+"    "+size(p.demos[0].sizes[i])).join("\n")}</pre></article>
    <article class="card stack">${heading("Local setup","code")}
    <p>Open a terminal in this project. Follow README.md for prerequisites. ${p.language==="Python"?"Use a Python 3.10+ virtual environment.":"Use Linux or WSL with Python 3.10+, Make and a C++17 compiler."}</p>
    <pre class="terminal">${p.language==="Python"?"python -m pip install -r requirements.txt":"make"}\npython studio.py</pre>
    <h3>Reproduce the checks</h3><pre>python main.py\npython practice.py --explain\npython -m unittest discover -s tests -v</pre>
    <p>Use trusted, non-sensitive inputs. The dashboard processes temporary copies locally. Save results before resetting or closing this page.</p></article></div>`;
}
function start(){
  $("category").textContent=p.category+"  /  "+p.id;
  $("pitch").textContent=p.pitch;
  $("language").textContent=p.language;
  $("foot").textContent=p.name+"   /   "+p.language;
  $("notice").innerHTML="Viewing saved examples. To process your own files, install the dependencies listed in README.md and run <code>python studio.py</code> from this folder.";
  ["workspace","practice","guide"].forEach(key=>$(key).onclick=()=>navigate(key));
  $("theme").innerHTML=icon("moon");
  $("theme").onclick=()=>{
    const dark=document.documentElement.classList.toggle("dark");
    $("theme").innerHTML=icon(dark?"sun":"moon");
  };
  drawArt($("art"),p.seed,p.color);
  learn();
  workspace();
  navigate("workspace");
}


// A parametric wire mesh. Each project has its own winding and viewing angle.
function drawArt(canvas, seed, color){
  const ctx=canvas.getContext("2d"), tau=Math.PI*2;
  const {sin,cos}=Math;
  const add=(a,b)=>a.map((v,i)=>v+b[i]);
  const scale=(a,k)=>a.map(v=>v*k);
  const unit=a=>scale(a,1/Math.hypot(...a));
  const cross=([x,y,z],[u,v,w])=>[y*w-z*v,z*u-x*w,x*v-y*u];
  const rotate=([x,y,z])=>{
    const a=(seed%7-3)*.12;
    const b=.3+(seed%5)*.09;
    const h=y*cos(b)-z*sin(b);
    return [1.28*(x*cos(a)-h*sin(a)),x*sin(a)+h*cos(a),z*cos(b)+y*sin(b)];
  };
  const lobes=seed%3+3;
  const knot=seed%4===0 || seed%4===1;
  function axis(t){
    let radius=1+.36*cos(lobes*t);
    const angle=(knot?2:1)*t;
    if(knot && lobes===4)radius=1+.45*cos(3*t);
    return rotate([radius*cos(angle),radius*sin(angle),.63*sin((knot&&lobes===4?3:lobes)*t)]);
  }
  const sides=18, length=knot?148:112, mesh=[],faces=[];
  for(let i=0;i<=length;i++){
    const t=i*tau/length;
    const a=axis(t);
    const tangent=unit(add(axis(t+.001),scale(a,-1)));
    const u=unit(cross(tangent,[0,0,1])),v=cross(tangent,u);
    const ring=[];
    for(let j=0;j<=sides;j++){
      const phase=tau*j/sides;
      const radial=add(scale(u,cos(phase)),scale(v,sin(phase)));
      const [x,y,z]=add(a,scale(radial,.365+.045*cos(t*3)));
      ring.push([x*128+420,y*94+205,z,radial[2]*.72-radial[0]*.25-radial[1]*.38]);
    }
    mesh.push(ring);
    if(i)for(let j=0;j<sides;j++){
      const pts=[mesh[i-1][j],ring[j],ring[j+1],mesh[i-1][j+1]];
      faces.push({pts,z:pts.reduce((z,p)=>z+p[2],0)/4});
    }
  }
  ctx.strokeStyle="#191932";ctx.lineWidth=1.4;
  const colorArray=color.match(/[\da-f]{2}/gi).map(x=>parseInt(x,16));
  for(const {pts} of faces.sort((a,b)=>a.z-b.z)){
    const light=Math.min(1,Math.max(0,pts[0][3]+.18));
    const rgb=colorArray.map(c=>Math.round(24+(c-24)*light+(255-c)*light**4));
    ctx.fillStyle="rgb("+rgb.join(",")+")";
    ctx.beginPath();
    pts.forEach(([x,y])=>ctx.lineTo(x,y));
    ctx.closePath();
    ctx.fill();ctx.stroke();
  }
  ctx.fillStyle="#191932";
  for(const [x,y,s] of [[90,108,28],[735,263,37],[701,322,13],[138,288,16]]){
    ctx.beginPath();ctx.moveTo(x,y-s);
    ctx.quadraticCurveTo(x,y,x+s,y);ctx.quadraticCurveTo(x,y,x,y+s);
    ctx.quadraticCurveTo(x,y,x-s,y);ctx.quadraticCurveTo(x,y,x,y-s);
    ctx.fill();
  }
}

function buildWorkspace(){
  const s=sample();
  let files=[];
  $("panels").innerHTML=`<article class="card stack">
    ${heading(p.label,"text",fileButton("source","Upload file"))}
    <label class="field" for="message">Enter text or select a local file</label>
    <textarea class="tall" id="message" spellcheck="false" autocomplete="off"></textarea>
    <div class="row"><small id="filename">UTF-8 text</small><small id="length"></small></div>
    ${p.id==="0901"?'<label class="field">Expected SHA-256 <small>· optional</small><input id="digest" maxlength="64" placeholder="Paste a trusted digest"></label>':""}
    ${p.id==="0102"?'<p class="sub">Use a fictional example. Never enter a real password.</p>':""}
    ${p.id==="0104"?'<p class="sub">This RSA-OAEP example accepts up to 190 bytes.</p>':""}
    ${runButton(p.action)}</article>
    <article class="card stack">${heading("Results","chart")}<div id="output" class="stack" aria-live="polite"></div></article>`;
  $("message").value=s.text;
  $("length").textContent=size(bytes(s.text));
  $("message").oninput=()=>{
    files=[];
    $("filename").textContent="UTF-8 text";
    $("length").textContent=size(bytes($("message").value));
    edited();
  };
  if($("digest"))$("digest").oninput=edited;
  picker("source",async ([file])=>{
    files=[await base64(file)];
    $("filename").textContent=file.name;
    $("length").textContent=size(file.size);
    $("message").value="";
    $("message").placeholder="Using the selected file. Type here to switch back to text.";
    edited();
  });
  function render(data){
    const report=data.report;
    const count=data.bytes??s.sizes[0];
    const values=report.match(/\d+/g)||[];
    const lines=report.split("\n");
    const blocks=[];
    if(p.id==="0106"){
      for(const line of lines){
        const [name,_,digest]=line.split(/\s+/);
        blocks.push(`<div><div class="row"><strong>${esc(name)}</strong><small>${digest.length*4} bits</small></div>
          <div class="track"><i style="width:${digest.length*100/128}%"></i></div><pre class="detail">${esc(digest)}</pre></div>`);
      }
    }else{
      let pairs=[["Input",size(count)]];
      if(["0101","0104","0105"].includes(p.id))pairs.push([p.id==="0101"?"Token":"Sealed",size(values.at(-1))]);
      if(p.id==="0105")pairs.push(["Overhead",size(values.at(-1)-count)]);
      if(["0102","0107"].includes(p.id))pairs=lines.map(line=>line.split(" "));
      if(p.id==="0108")pairs=report.split("|").map(part=>part.trim().split(" "));
      if(p.id==="0109"){
        const hex=report.split(" ").at(-1);
        if(hex.length<=12000){
          const text=new TextDecoder().decode(Uint8Array.from(hex.match(/../g)||[],b=>parseInt(b,16)));
          blocks.push(`<div><div class="meta">Transformed preview · first 32 bytes</div><pre>${esc(text)}</pre></div>`);
        }
      }
      if(p.id==="0206")pairs=lines.map(line=>[line.slice(0,line.lastIndexOf(" ")),line.split(" ").pop()]);
      if(p.id==="0901")pairs.push(["Fingerprint","SHA-256"]);
      blocks.unshift(tiles(pairs));
      blocks.push(`<pre class="terminal">${esc(report)}</pre>`);
    }
    $("output").innerHTML=blocks.join("")+download("export","Download report");
    $("export").onclick=()=>save(p.name+".txt",report+"\n");
  }
  render(s);
  connectRun(()=>({text:$("message").value,files,digest:$("digest")?.value.trim()||""}),render);
}

start();
