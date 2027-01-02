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

function preview(names, items, lengths){
  return '<div class="media">'+names.map((name,i)=>{
    const data=items[i];
    const ext=name.toLowerCase().split(".").pop();
    let pic="";
    if(data&&ext==="png")pic=`<img src="data:image/png;base64,${data}" alt="${esc(name)}">`;
    if(data&&ext==="wav")pic=`<audio controls preload="none" src="data:audio/wav;base64,${data}"></audio>`;
    return `<div class="thumb ${names.length>1?"multi":""}">${pic}<div class="row">
      <strong>${esc(name)}</strong><small>${size(lengths[i])}</small></div></div>`;
  }).join("")+'</div>';
}
function passphrase(required){
  return `<label class="field">Passphrase${required?"":" · encrypted messages only"}
    <input id="pass" type="password" autocomplete="off" maxlength="256" placeholder="12–256 printable ASCII characters"></label>`;
}
function buildWorkspace(){
  const s=sample(),vault=p.id==="0203",audio=p.id==="0202",stego=p.kind==="stego";
  const reverse=mode==="reverse",seal=p.kind==="seal";
  const many=["batch","diff"].includes(p.kind);
  const ext=audio?".wav":p.kind==="pcap"?".pcap":seal&&reverse?(p.id==="0103"?".trv":".img1"):p.id==="0103"?"":".png";
  const upload=ext===".png"?(many?"Upload PNGs":"Upload PNG"):ext===".wav"?"Upload WAV":ext===".pcap"?"Upload PCAP":"Choose file";
  const inputLabel=reverse?(seal?"Encrypted file":audio?"Encoded audio":"Encoded image"):p.label;
  let importedNote=null;
  let files=[], names=p.names,items=s.media||[],lengths=s.sizes;
  if(reverse){
    if(reportFile){
      names=[reportFile.name];files=[reportFile.data];items=files;lengths=[reportFile.bytes];
    }else if(stego){
      names=["encoded"+ext];items=[s.encoded];lengths=[atob(s.encoded).length];
    }else{
      names=[];items=[];lengths=[];
    }
  }
  const info=ext===".png"?(p.kind==="diff"?"Select two PNGs with matching dimensions.":many?"Select up to 8 PNGs. Results follow selection order.":"Use a static, 8-bit RGB PNG up to 4 MP."):
     audio?"Use a 16-bit PCM WAV with a canonical 44-byte header.":p.kind==="pcap"?"Select a saved Ethernet PCAP file.":"Up to 15 MiB. The original file stays unchanged.";
  let controls="";
  if(vault&&!reverse){
    controls=`<div class="choices">${[
      ["Simple","One bit per RGB channel"],
      ["High capacity","Two bits per RGB channel"],
      ["Encrypted","AES-256-GCM + one bit per channel"]
    ].map(([title,desc],i)=>`<label class="choice">
      <span class="num">0${i+1}</span><span><strong>${title}</strong><small>${desc}</small></span>
      <input type="radio" name="level" value="${i+1}" ${i===0?"checked":""}></label>`).join("")}</div>
      <div id="password" hidden>${passphrase(true)}</div>`;
  }else if(seal)controls=passphrase(true);
  else if(vault)controls=`<p class="muted">The image header identifies the mode automatically. For an encrypted note, enter the original passphrase.</p>${passphrase(false)}`;
  else if(stego)controls=`<div class="result">${esc(reverse?"Use a file encoded with this project.":audio?"The message uses the lowest bit in each audio sample.":"The message uses the lowest bit in each RGB channel.")}</div>`;
  const editor=stego&&!reverse?`<div>
    <div class="row"><label for="message" class="label">Secret message</label>${fileButton("note","Upload TXT",".txt")}</div>
    <textarea id="message" rows="3" spellcheck="false" autocomplete="off" placeholder="Write your message…"></textarea>
    <div class="row"><small>UTF-8 text</small><small id="length"></small></div></div>`:"";
  const capacity=stego&&!reverse?`<div><div class="row"><span class="label">Message capacity</span><small id="capacity"></small></div>
    <div class="track"><i id="fill"></i></div></div>`:"";
  const action=reverse?(seal?"Decrypt file":audio?"Decode audio":"Decode image"):p.action;
  const resultTitle=stego?(reverse?"Recover message":vault?"Encoding method":"Embedding settings"):seal?(reverse?"Recover file":"Protection"):"Results";
  const runner=runButton(action);
  $("panels").innerHTML=`<article class="card stack">
    ${heading(inputLabel,ext===".png"?"media":"text",fileButton("source",upload,ext,many))}
    <div id="preview">${names.length?preview(names,items,lengths):'<div class="fileinfo">Choose a file created by this project.</div>'}</div>
    <p class="sub">${esc(info)}</p>${editor}
    ${!stego&&!seal?runner:""}</article>
    <article class="card stack">${heading(resultTitle,stego||seal?"tune":"chart")}
    ${controls}${capacity}${stego||seal?runner:""}<div id="output" aria-live="polite"></div></article>`;
  const level=()=>document.querySelector('[name="level"]:checked')?.value||"1";
  function update(){
    if(!$("capacity"))return;
    const textBytes=bytes(importedNote??$("message").value);
    $("length").textContent=size(textBytes);
    const image=$("preview").querySelector("img");
    if(image&&!image.complete){image.onload=update;image.onerror=()=>showError("Unable to preview this PNG.");return;}
    const channels=audio?(lengths[0]-44)/2:3*(image?.naturalWidth||0)*(image?.naturalHeight||0);
    const available=vault?Math.floor((channels-128)*(level()==="2"?2:1)/8)-(level()==="3"?44:0):Math.floor(channels/8)-4;
    const maximum=Math.max(0,Math.min(available,2000000));
    $("capacity").textContent=size(textBytes)+" / "+size(maximum);
    if(vault&&live&&!$("error").textContent&&!$("download")){
      $("output").innerHTML='<p class="sub">'+(level()==="3"?
        "Keep this passphrase. You will need it to decode the note.":"Only Encrypted mode protects the message with a passphrase.")+'</p>';
    }
    $("fill").style.width=Math.min(100,Math.max(textBytes?1:0,100*textBytes/(maximum||1)))+"%";
    $("fill").style.background=textBytes>maximum?"#f16a6f":"var(--accent)";
    $("capacity").style.color=textBytes>maximum?"var(--error)":"var(--muted)";
  }
  picker("source",async chosen=>{
    if(many&&chosen.length>8)throw Error("Choose up to 8 PNGs.");
    if(p.kind==="diff"&&chosen.length!==2)throw Error("Choose both PNGs at the same time.");
    if(ext&&chosen.some(f=>!f.name.toLowerCase().endsWith(ext)))throw Error("Select "+ext+" files.");
    const loaded=await Promise.all(chosen.map(base64));
    files=loaded;lengths=chosen.map(x=>x.size);names=chosen.map(x=>x.name);
    reportFile=null;
    $("preview").innerHTML=preview(names,files,lengths);
    edited();update();
  });
  if($("message")){
    $("message").value=s.text;
    $("message").oninput=()=>{importedNote=null;edited();update();};
    picker("note",async ([file])=>{
      if(file.size>2000000)throw Error("Use up to 2 MB of UTF-8 text.");
      importedNote=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(await file.arrayBuffer());
      $("message").value=importedNote;
      edited();update();
    });
    document.querySelectorAll('[name="level"]').forEach(r=>r.onchange=()=>{
      $("password").hidden=level()!=="3";
      $("pass").value="";edited();update();
    });
    update();
  }
  if($("pass"))$("pass").oninput=edited;
  function render(response){
    const output=$("output");
    if(response.data!==undefined){
      if(!reverse)reportFile=response;
      const recovered=stego&&reverse;
      output.innerHTML=`<div class="result"><strong>${recovered?"Recovered text":esc(response.name)+" · "+size(response.bytes)}</strong>
        <pre class="detail">${esc(response.report)}</pre>
        <div class="mini">${download("download","Download "+response.name.split(".").pop().toUpperCase())}
        ${!reverse?button("tryReverse",seal?"Decrypt this file":"Decode this file","run"):""}</div></div>`;
      $("download").onclick=()=>save(response.name,response.data,true);
      if($("tryReverse"))$("tryReverse").onclick=()=>{mode="reverse";workspace();};
      return;
    }
    if(p.kind==="pcap"){
      const values=Array.from(response.report.matchAll(/(\S+) (\d+)/g),x=>[x[1],x[2]]);
      output.innerHTML=recording(response.report,tiles(values));
    }else if(p.kind==="diff"){
      output.innerHTML=tiles(response.report.split("\n").map(line=>[line.slice(0,line.lastIndexOf(" ")),line.split(" ").pop()]));
    }else if(p.kind==="batch"){
      output.innerHTML='<div class="stack">'+response.report.split("\n").map((line,i)=>
        `<div class="barline"><strong>${esc(names[i]||"Image")}</strong><pre class="detail">${esc(line.slice(line.indexOf(" ")+1))}</pre></div>`).join("")+'</div>';
    }else{
      output.innerHTML=`<p class="sub">${esc(response.report.replaceAll("\n","  ·  "))}</p>`;
      return;
    }
    output.insertAdjacentHTML("beforeend",'<div style="margin-top:17px">'+download("export","Save report")+"</div>");
    $("export").onclick=()=>save(p.name+".txt",response.report+"\n");
  }
  if(!reverse){
    if(stego || seal){
      $("output").innerHTML='<p class="sub">'+(vault?
        "Only Encrypted mode protects the message with a passphrase.":seal?
        "Keep your passphrase. It is required to recover the file.":"Keep the encoded file unchanged to preserve your message.")+'</p>';
    }else render(s);
    if(!live&&stego){
      $("output").insertAdjacentHTML("beforeend",download("example","Download example"));
      $("example").onclick=()=>save("encoded"+ext,s.encoded,true);
    }
  }else if(!live&&stego){
    render({report:s.text,bytes:bytes(s.text),data:btoa(String.fromCharCode(...new TextEncoder().encode(s.text))),name:"recovered.txt"});
  }else{
    $("output").innerHTML='<small>Save the recovered file before closing this page.</small>';
  }
  connectRun(()=>({
    files,action:seal?(reverse?"decrypt":"encrypt"):(reverse?"read":"hide"),
    mode:level(),passphrase:$("pass")?.value||"",text:importedNote??$("message")?.value??""
  }),render);
}

start();
