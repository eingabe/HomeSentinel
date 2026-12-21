const categories=["unknown","own","known","watch","suspicious","ignored"];
function add(parent,tag,text=""){
  const n=document.createElement(tag); n.textContent=text;parent.append(n);return n;
}
function choices(el,items){
  const before=el.value;
  el.replaceChildren(...items.map(([value,label])=>new Option(label,value)));
  if(items.some(([k])=>k===before)) el.value=before;
}
class HomeSentinel extends HTMLElement{
  set hass(v){this.ha=v;if(this.isConnected&&!this.timer)this.connectedCallback()}
  connectedCallback(){
    if(!this.ha||this.timer)return;
    if(!this.shadowRoot)this.init();
    this.resize??=new ResizeObserver(()=>this.style.setProperty("--head",this.q("#top").offsetHeight+"px"));
    this.resize.observe(this.q("#top"));
    this.timer=setInterval(()=>this.refresh(),5000); this.refresh();
  }
  disconnectedCallback(){this.resize?.disconnect();clearInterval(this.play);clearInterval(this.timer);this.timer=null}
  init(){
    const t=this.t=(de,en)=>this.ha.language.startsWith("de")?de:en;
    this.labels=categories.map((k,i)=>[k,t(["Unbekannt","Eigen","Bekannt","Beobachtet","Verdächtig","Ignoriert"][i],["Unknown","Own","Known","Watched","Suspicious","Ignored"][i])]);
    const root=this.attachShadow({mode:"open"});
    this.q=s=>root.querySelector(s);
    root.innerHTML=`<style>
    :host{display:block;color:var(--primary-text-color);height:100%;overflow:auto;background:var(--primary-background-color)}
    *{box-sizing:border-box}main{max-width:1130px;margin:auto;padding:clamp(12px,3vw,34px)}
    header,nav,article,footer{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
    header{font-size:21px;font-weight:650}header img{width:42px}
    header a{margin-left:auto;font-size:14px;color:var(--primary-color)}
    h1{font-size:26px;margin:26px 0 16px;font-weight:550}
    section{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
    section div,article,dialog{background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:16px;padding:16px}
    strong{display:block;font-size:28px;color:var(--primary-color);margin-top:5px}
    small,summary,p{color:var(--secondary-text-color)}summary{cursor:pointer}details{margin:18px 0;line-height:1.7}
    input,button,select,textarea{padding:10px 12px;color:inherit;background:var(--card-background-color);font:inherit;font-size:14px;border:1px solid var(--divider-color);border-radius:10px;max-width:100%}
    button,select{cursor:pointer}button:hover{border-color:var(--primary-color)}
    nav>*{flex:1}nav input{min-width:170px;flex:2}
    article{margin:8px 0;justify-content:space-between}
    span{display:grid;gap:5px;overflow-wrap:anywhere;min-width:145px;flex:1}
    b{font-weight:550}em{color:var(--success-color,#21966e);font-style:normal}
    dialog{width:min(440px,94%);color:inherit}dialog::backdrop{background:#07183099}
    label{display:grid;gap:6px;margin:14px 0}textarea{resize:vertical;min-height:84px}
    footer{justify-content:end}footer button:last-child{background:var(--primary-color);color:var(--text-primary-color,white)}
    output{color:var(--error-color)}@media(max-width:540px){section div{padding:9px;font-size:12px}nav>*{min-width:42%}article span{min-width:100%}header a{font-size:12px}}
    [hidden]{display:none!important}.tools{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:14px 0}
    button[aria-pressed=true]{background:var(--primary-color);color:var(--text-primary-color,white)}
    #tabs{border-bottom:1px solid var(--divider-color);padding:10px 0;gap:5px}
    #tabs button{border:0;font-weight:550}
    .danger{color:var(--error-color)}#extra{overflow-wrap:anywhere}
    .receiver{display:block}
    .receiver.changed{border-color:var(--primary-color)}
    .receiverHead,.receiverGrid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;align-items:center}
    .receiverHead{grid-template-columns:1.6fr 1fr 1.2fr auto}
    .receiverHead span,.receiverGrid input{min-width:0}
    .receiverHead label{display:flex;align-items:center;cursor:pointer}
    .receiverHead input{width:20px;height:20px;accent-color:var(--primary-color)}
    .receiver details{margin:8px 0 0}.receiver summary{color:var(--primary-color)}
    .receiverGrid label{margin:6px 0;font-size:14px;line-height:1.3}
    .primary{background:var(--primary-color);color:var(--text-primary-color,white)}
    button:disabled{opacity:.55;cursor:default}
    @container panel (max-width:720px){
      .receiverHead,.receiverGrid{grid-template-columns:repeat(2,minmax(0,1fr))}
      .receiverHead label{grid-column:2;grid-row:1;justify-self:end}
    }
    .chart{display:flex;align-items:end;gap:3px;height:118px;margin:12px 0}
    .chart div{background:var(--primary-color);flex:1;border-radius:4px 4px 0 0}
    .viewport{overflow:auto;max-height:65vh;background:#132636;border-radius:14px}
    canvas{display:block;width:100%}#extra input[type=range]{flex:1;min-width:120px}
    .notice{font-size:13px;line-height:1.55;padding:12px;border-left:3px solid var(--primary-color)}
    main{padding-top:0}
    #top,.pinned{position:sticky;background:var(--primary-background-color,#14191e);display:flow-root;z-index:5;box-shadow:0 1px var(--divider-color)}
    #top{top:0;z-index:6;padding:10px 0 6px}
    #top .tools{margin:5px 0}
    #top #tabs{flex-wrap:nowrap;overflow-x:auto;padding:5px 0;scrollbar-width:thin}
    #tabs button{flex:none}
    .pinned{top:var(--head,0px);padding:7px 0;margin:0}
    .tools.pinned{display:flex;flex-wrap:nowrap;overflow-x:auto;scrollbar-width:thin}
    .tools.pinned>*{flex-shrink:0}
    .pinned p,.pinned label{margin:5px 0}
    .protected{border:1px solid var(--divider-color);border-radius:20px;padding:7px 12px;white-space:nowrap}
    .pinned input[type=search]{flex:1;min-width:110px}
    #home details[open] div{max-height:24vh;overflow:auto}
    @container panel (max-width:760px){
      .pinned nav,.tools.pinned{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:thin}
      .pinned nav>*,.tools.pinned>*{flex:none;min-width:0}
      .pinned nav input[type=search],.tools.pinned input[type=search]{width:165px;flex:none}
      #top header img{width:30px}
      #top button,#top select,.pinned input,.pinned select{padding:7px}
      #top header{font-size:17px}
      #top #tabs{margin:2px 0}
    }
    :host{container-type:inline-size;container-name:panel;max-height:100dvh;scroll-padding-top:calc(var(--head,0px) + 115px)}
    @media(max-height:550px){
      #top{padding:0}#top header,#top #build:not(.danger){display:none}
      #top .tools{margin:0}#top #tabs{padding:2px 0}
      .pinned{padding:3px 0}
    }
    </style>
    <main><div id="top"><header><button aria-label="Menu">☰</button><img alt="" src="/homesentinel-assets/icon.png">HomeSentinel<a href="/config/integrations/integration/homesentinel">${t("Einstellungen","Settings")}</a></header>
    <small id="build"></small><div id="tabs" class="tools"></div><div class="tools"><select id="mode" aria-label="Mode"></select><small id="phase"></small><output id="message"></output></div></div><div id="home"><h1>${t("Bluetooth im Überblick","Bluetooth overview")}</h1>
    <section></section><details><summary>${t("Scanner und IDs","Scanners and IDs")}</summary><div></div></details>
    <div class="pinned"><label style="display:block"><input id="unique" type="checkbox" checked> ${t("Nur letzter Besuch pro Gerät","Latest visit per device")}</label><nav><input type="search" placeholder="${t("Name, Adresse, Notiz …","Name, address, notes …")}"><select id="state"></select><select id="cat"></select><select id="scanner"></select><select id="sort"></select></nav>
    <p></p><output></output></div><div id="rows"></div></div><div id="extra"></div></main>
    <dialog><form><h2>${t("Gerät bearbeiten","Edit device")}</h2><small></small>
    <label>${t("Eigener Name","Custom name")}<input name="alias" maxlength="80"></label>
    <label>${t("Beschreibung","Description")}<textarea name="description" maxlength="500"></textarea></label>
    <label>${t("Kategorie","Category")}<select name="category"></select></label>
    <output></output><footer><button type="button">${t("Abbrechen","Cancel")}</button><button type="submit">${t("Speichern","Save")}</button></footer></form></dialog>`;
    const q=this.q;
    this.setupViews();
    if(this.embedded){
      q("#tabs").hidden=true;
      q("#mode").parentElement.hidden=true;
      q("header button").hidden=true;
      q("header a").href="/homesentinel";q("header a").textContent="HomeSentinel ↗";
    }
    q("header button").onclick=()=>this.dispatchEvent(new CustomEvent("hass-toggle-menu",{bubbles:true,composed:true}));
    choices(q("#state"),[["",t("Alle Zustände","All states")],["on","Online"],["off",t("Inaktiv","Inactive")]]);
    choices(q("#cat"),[["",t("Alle Kategorien","All categories")],...this.labels]);
    choices(q("#sort"),[["last",t("Neueste zuerst","Newest first")],["first",t("Älteste zuerst","Oldest first")],["name","Name A–Z"],["rssi",t("Stärkstes Signal","Strongest signal")],["duration",t("Längste Dauer","Longest duration")]]);
    choices(q("form select"),this.labels);
    q("#unique").onchange=()=>this.render();
    const type=add(q("nav"),"select");type.id="addrType";
    choices(type,[["",t("Alle Adresstypen","All address types")],["public",t("Öffentlich","Public")],["random",t("Zufällig / statisch privat","Random / static random")],["unknown",t("Typ unbekannt","Unknown type")]]);
    q("nav").oninput=()=>this.render();
    q("footer button").onclick=()=>q("dialog").close();
    q("form").onsubmit=async e=>{
      e.preventDefault();
      const btn=q("button[type=submit]");btn.disabled=true;
      try{
        const fields=q("form").elements;
        const payload={address:this.address,
          alias:fields.namedItem("alias").value.trim(),
          description:fields.namedItem("description").value.trim(),
          category:fields.namedItem("category").value};
        await this.ha.callService("homesentinel","save_profile",payload);
        q("dialog").close();
        for(const row of this.data.rows) if(row.address===payload.address){
          Object.assign(row,{alias:payload.alias,description:payload.description,category:payload.category});
        }
        this.data.profiles[payload.address]=payload;
        this.updateView(true);
      }catch(err){
        const detail=[err?.code,err?.message||String(err)].filter(Boolean).join(" / ");
        q("form output").textContent=t("Speichern fehlgeschlagen","Save failed")+" · "+detail;
      }
      finally{btn.disabled=false}
    };
  }
  edit(r){
    const q=this.q;
    this.address=r.address;
    q("form small").textContent=[r.address,r.name].filter(Boolean).join(" · ");
    q("form output").textContent="";
    for(const k of ["alias","description","category"])q("form").elements[k].value=r[k]||(k==="category"?"unknown":"");
    q("dialog").showModal();
  }
  async refresh(){
    if(this.busy)return;
    this.busy=true;
    const q=this.q,t=this.t;
    try{
      this.data=await this.ha.callWS({type:"homesentinel/status"});
      const {scanners,live,rows}=this.data;
      const compatible=this.data.backend_version==="0.12.1";
      q("#build").className=compatible?"":"danger";
      q("#build").textContent=compatible?"HomeSentinel 0.12.1":t("Oberfläche 0.12.1 · Backend ","UI 0.12.1 · Backend ")+(this.data.backend_version||t("älter als 0.12.1","older than 0.12.1"))+t(" · Integrationsordner vollständig ersetzen und Home Assistant neu starten."," · Replace the entire integration folder and restart Home Assistant.");
      q("#home output").textContent="";
      q("section").replaceChildren();
      for(const [label,n] of [["Scanner",Object.keys(scanners).length],[t("Aktive Adressen","Active addresses"),Object.keys(live).length],[t("Letzte Besuche","Recent visits"),rows.length]])add(add(q("section"),"div",label),"strong",n);
      q("details div").replaceChildren();
      for(const [id,name] of Object.entries(scanners))add(q("details div"),"div",name+" · "+id+(this.data.cutoffs?.[id]?" · "+this.data.cutoffs[id].join(" / ")+" dBm":""));
      choices(q("#scanner"),[["",t("Alle Scanner","All scanners")],...Object.entries(scanners).map(([id,name])=>[id,name||id])]);
      this.updateView();
    }catch{q("#home output").textContent=t("Aktualisierung fehlgeschlagen","Update failed")}
    finally{this.busy=false}
  }
  render(){
    if(!this.data)return;
    if(this.view!=="home"){this.updateView();return;}
    const q=this.q,t=this.t,{rows,scanners,live}=this.data;
    const search=q("nav input").value.trim().toLowerCase(),state=q("#state").value,cat=q("#cat").value,src=q("#scanner").value;
    const seen=new Set(),list=[];
    for(const r of rows){
      if(this.view==="home" && this.q("#unique").checked && seen.has(r.address))continue;
      const signals=seen.has(r.address)?[]:[...(live[r.address]||[])].sort((a,b)=>b.rssi-a.rssi);
      const present=!seen.has(r.address)&&!!this.data.presence[r.address];seen.add(r.address);
      const receivers=signals.length?signals:[r],category=r.category||"unknown";
      if(q("#addrType").value&&q("#addrType").value!==(r.kind||"unknown"))continue;
      if(state&&state!==(present?"on":"off")||cat&&cat!==category||src&&!receivers.some(s=>s.source===src))continue;
      if(![r.alias,r.name,r.address,r.description,r.company,...receivers.map(s=>scanners[s.source])].join(" ").toLowerCase().includes(search))continue;
      list.push({...r,category,receivers,online:present,title:r.alias||r.name||t("Unbenannt","Unnamed")});
    }
    list.sort(({last:(a,b)=>b.last-a.last,first:(a,b)=>a.last-b.last,name:(a,b)=>a.title.localeCompare(b.title),rssi:(a,b)=>b.receivers[0].rssi-a.receivers[0].rssi,duration:(a,b)=>(b.last-b.start)-(a.last-a.start)})[q("#sort").value]);
    const date=n=>new Date(n*1000).toLocaleString(this.ha.language);
    q("p").textContent=t("Besuche","Visits")+" · "+list.length+" / "+rows.length+" · "+t("letzte 500","latest 500");
    const box=q("#rows");box.replaceChildren();
    for(const r of list){
      const a=add(box,"article"),left=add(a,"span"),mid=add(a,"span"),right=add(a,"span");
      add(left,"b",r.title);add(left,"small",r.address+" · "+Object.fromEntries(this.labels)[r.category]);
      if(r.description)add(left,"small",r.description);
      add(mid,"b",date(r.start));add(mid,"small","→ "+date(r.last));
      add(right,r.online?"em":"small",r.online?"● Online":t("Zuletzt empfangen","Last received"));
      for(const s of r.receivers)add(right,"b",(scanners[s.source]||s.source)+" · "+s.rssi+" dBm"+(s.distance!=null?" · ≈ "+s.distance+" m":""));
      if(r.company||r.kind)add(left,"small",[r.company,r.kind].filter(Boolean).join(" · "));
      if(this.data.unknown.includes(r.address))add(right,"small",t("Empfang ausgefallen","Scanner unavailable"));
      if(!this.embedded)add(a,"button",t("Details","Details")).onclick=()=>this.go("device",r.address);
      add(a,"button",t("Bearbeiten","Edit")).onclick=()=>this.edit(r);
    }
    if(!list.length)add(box,"p",rows.length?t("Keine Treffer","No matches"):t("Warte auf BLE-Signale …","Waiting for BLE signals …"));
  }
}


function download(name,data){
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));
  a.download=name+".json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
}
function duration(n){return Math.floor(n/3600)+" h "+Math.floor(n/60%60)+" min "+Math.floor(n%60)+" s"}
function tools(box){const n=add(box,"div");n.className="tools";return n}
function notice(box,text){add(box,"p",text).className="notice"}
function entry(box,...parts){
  const a=add(box,"article");
  for(const part of parts){const s=add(a,"span");for(const [i,v] of [].concat(part).entries())add(s,i?"small":"b",v??"—")}
  return a
}
Object.assign(HomeSentinel.prototype,{
  setupViews(){
    const t=this.t,q=this.q;
    this.view=this.embedded||"home";
    this.tabs={home:t("Übersicht","Overview"),devices:t("Geräte","Devices"),scanners:t("Scanner","Scanners"),sensors:t("HA-Sensoren","HA sensors"),events:t("Ereignisse","Events"),stats:t("Statistik","Statistics"),learning:t("Lernphase","Learning"),map:t("Karten","Maps"),storage:t("Daten","Data")};
    for(const [key,label] of Object.entries(this.tabs)){
      const btn=add(q("#tabs"),"button",label);btn.dataset.key=key;btn.onclick=()=>this.go(key)
    }
    const modes=["normal","away","night","learning","maintenance","disabled"];
    choices(q("#mode"),modes.map((k,i)=>[k,t(["Normal","Abwesend","Nacht","Lernphase","Wartung","Deaktiviert"][i],["Normal","Away","Night","Learning","Maintenance","Disabled"][i])]));
    q("#mode").onchange=()=>this.run(()=>this.control("mode",q("#mode").value));
    this.date=n=>n?new Date(n*1000).toLocaleString(this.ha.language):"—";
  },
  async run(fn){
    const out=this.q("#message");out.textContent="";
    try{await fn()}catch(e){out.textContent=e.message||String(e);this.q("#mode").value=this.data.mode}
  },
  btn(box,label,fn){const b=add(box,"button",label);b.onclick=()=>this.run(fn);return b},
  read(kind,args={}){return this.ha.callWS({type:"homesentinel/read",kind,...args})},
  async control(action,value){
    await this.ha.callService("homesentinel","control",{action,value});
    if(action!=="track")await this.refresh()
  },
  go(key,address){
    if(this.scannerDirty&&!confirm(this.t("Ungespeicherte Scanneränderungen verwerfen?","Discard unsaved scanner changes?")))return;
    this.scannerDirty=false;
    if(this.mapDirty&&!confirm(this.t("Ungespeicherte Kartenänderungen verwerfen?","Discard unsaved map edits?")))return;
    this.mapDirty=false;clearInterval(this.play);this.play=null;
    this.scrollTop=0;this.view=key;this.addr=address;this.drawMap=null;
    this.q("#extra").replaceChildren();this.q("#message").textContent="";
    this.updateView(true)
  },
  updateView(force=false){
    if(!this.data)return;
    const d=this.data,q=this.q,t=this.t,key=this.view;let x=q("#extra");
    q("#home").hidden=key!=="home";
    for(const b of q("#tabs").children)b.setAttribute("aria-pressed",b.dataset.key===(key==="device"?"devices":key));
    q("#mode").value=d.mode;
    q("#phase").textContent=d.paused?t("Lernphase pausiert","Learning paused"):d.catchup_until?t("Nachmessung bis spätestens ","Catching up until at most ")+this.date(d.catchup_until):d.mode==="learning"?t("Läuft bis ","Until ")+this.date(d.until):d.mode==="disabled"?t("Erfassung pausiert","Collection paused"):d.mode==="maintenance"?t("Meldungen pausiert","Alerts paused"):"";
    if(key==="home"){this.render();return}
    if(key==="scanners"&&!force&&x.children.length)return this.refreshScanners?.();
    if(key==="learning"&&x.children.length&&this.refreshLessons)return this.refreshLessons();
    if(key==="map"&&!force&&x.children.length){this.drawMap?.();return}
    if(!force&&x.children.length&&["device","storage"].includes(key))return;
    if(!force&&x.children.length&&["devices","events"].includes(key)){this.filterView?.();return}
    if(key==="stats"&&x.querySelector(".liveStats")){
      x=x.querySelector(".liveStats");x.replaceChildren()
    }else{
      x.replaceChildren();add(x,"h1",this.tabs[key]||t("Gerätedetails","Device details"));
      if(key==="stats"){
        this.periodView(add(x,"div"));
        x=add(x,"div");x.className="liveStats";
      }
    }
    if(key==="map")return this.run(()=>this.mapView(x));
    if(key==="device")return this.run(()=>this.deviceView(x));
    if(key==="storage")return this.storageView(x);
    if(key==="scanners")return this.scannerView(x);
    if(key==="sensors"){
      notice(x,t("Nur selbst hinzugefügte Gerätesensoren können gelöscht werden. Profil und Besuche bleiben erhalten. Verweise in Automatisierungen und Dashboards bleiben unverändert.","Only manually added device sensors can be deleted. Profiles, visits and references in automations and dashboards are retained."));
      const names={online:"Online",unknown:t("Unbekannt","Unknown"),database:"SQLite",scanners:t("Scannerzahl","Scanner count")};
      const entities=d.entities||{};
      const keys=new Set([...Object.keys(names),...Object.keys(d.scanners).map(s=>"scanner_"+s),...d.tracked.map(a=>"device_"+a),...Object.keys(entities)]);
      for(const k of keys){
        const address=k.slice(7),scanner=k.slice(8),device=k.startsWith("device_");
        const label=names[k]||(device?d.profiles[address]?.alias||address:d.scanners[scanner]||scanner);
        const exists=!!entities[k]||!device||d.tracked.includes(address);
        const a=entry(x,[label,entities[k]|| (exists?t("Keine registrierte Entität","No registered entity"):t("Entfernt","Removed"))],device?address:names[k]?t("Allgemein","General"):scanner);
        if(device)this.sensorButton(a,k,exists);
        else add(a,"small",t("Standard · geschützt","Default · protected")).className="protected";
      }
      return
    }
    if(key==="events"||key==="devices"){
      const bar=tools(x),filter=add(bar,"input"),list=add(x,"div");
      bar.classList.add("pinned");filter.type="search";filter.placeholder=t("Durchsuchen …","Search …");
      const kind=add(bar,"select");
      if(key==="events")choices(kind,[["",t("Alle Ereignisse","All events")],...[...new Set(d.events.map(e=>e.event))].map(k=>[k,this.eventName(k)])]);
      else choices(kind,[["",t("Alle Kategorien","All categories")],...this.labels]);
      let selection=[],older=[],cursor=d.events.at(-1)?.seq;
      if(key==="events"&&cursor&&d.events.length===500){
        const more=this.btn(bar,t("Ältere laden","Load older"),async()=>{
          const chunk=await this.read("events",{start:cursor});older.push(...chunk);cursor=chunk.at(-1)?.seq;more.disabled=chunk.length<500;this.filterView()
        })
      }
      this.btn(bar,"JSON ↓",()=>download(key,selection));
      const prev=this.btn(bar,"←",()=>{page=Math.max(0,page-1);this.filterView()});
      const next=this.btn(bar,"→",()=>{page++;this.filterView()});let page=0;
      this.filterView=()=>{
        list.replaceChildren();const data=this.data;
        const rows=key==="events"?[...data.events,...older]:[...new Set([...Object.keys(data.stats),...Object.keys(data.profiles)])].map(address=>this.device(address)).sort((a,b)=>(b.last||0)-(a.last||0));
        selection=rows.filter(r=>(!kind.value||kind.value===(r.event||r.category))&&[r.address,r.alias,r.description,r.name,r.company,r.event,r.source,data.scanners[r.source],data.profiles[r.address]?.alias,r.event&&this.eventName(r.event)].join(" ").toLowerCase().includes(filter.value.toLowerCase()));
        add(list,"small",selection.length+" / "+rows.length);
        page=Math.min(page,Math.max(0,Math.ceil(selection.length/100)-1));
        prev.disabled=!page;next.disabled=(page+1)*100>=selection.length;
        add(list,"small"," · "+(page+1)+" / "+Math.max(1,Math.ceil(selection.length/100)));
        for(const r of selection.slice(page*100,(page+1)*100)){
          const id=r.address,profile=data.profiles[id],name=profile?.alias||r.name||id;
          const a=key==="events"?entry(list,[this.eventName(r.event),this.date(r.ts)],[name,id],[data.scanners[r.source]||r.source,r.rssi!=null?r.rssi+" dBm":r.mode]):entry(list,[name,id,r.description],[Object.fromEntries(this.labels)[r.category],this.date(r.last)],(r.visits||0)+t(" Besuche"," visits"));
          if(id&&!this.embedded)this.btn(a,"Details",()=>this.go("device",id))
        }
      };
      filter.oninput=kind.onchange=()=>{page=0;this.filterView()};this.filterView();return;
    }
    if(key==="learning")return this.learningView(x);
    add(x,"h3",t("Gesamte gespeicherte Historie","All retained history"));
    const stats=Object.values(d.stats),hours=Array(24).fill(0);
    entry(x,[stats.length,t("Adressen","Addresses")],[stats.reduce((n,r)=>n+r.visits,0),t("Besuche","Visits")],[stats.reduce((n,r)=>n+r.samples,0),t("Sichtungen","Samples")]);
    if(d.hours)hours.splice(0,24,...d.hours);
    add(x,"h3",t("Besuchsbeginn · alle gespeicherten Besuche in HA-Ortszeit","Visit starts · all saved visits in HA local time"));
    const chart=add(x,"div");chart.className="chart";
    hours.forEach((v,i)=>{const n=add(chart,"div");n.style.height=Math.max(2,v*100/Math.max(1,...hours))+"%";n.title=i+":00 · "+v});
    add(x,"small","00:00　 ·　 06:00　 ·　 12:00　 ·　 18:00　 ·　 23:00");
    add(x,"h3","Scanner");
    add(x,"small",t("Erfassungsgrenze / Meldeschwelle","Minimum RSSI / alert threshold"));
    for(const [src,name] of Object.entries(d.scanners)){
      const signals=Object.values(d.live).flat().filter(s=>s.source===src);
      entry(x,[name,src,d.cutoffs?.[src]?.join(" / ")+" dBm"],d.active[src]?"Online":d.offline.includes(src)?"Offline":"…",[signals.length,t("Adressen","Addresses")],signals.length?Math.max(...signals.map(s=>s.rssi))+" dBm":"—")
    }
    add(x,"h3",t("Tägliche Empfangsmeldungen · UTC","Daily signals · UTC"));
    for(const day of (d.daily||[]).slice(0,14))entry(x,new Date(day.day*86400000).toISOString().slice(0,10),day.n);
    this.btn(x,"JSON ↓",()=>download("statistics",{stats:d.stats,daily:d.daily}))
  },
  device(address){
    const d=this.data;
    return {address,...d.rows.find(r=>r.address===address),...d.stats[address],...d.profiles[address],category:d.profiles[address]?.category||"unknown"}
  },
  sensorButton(box,key,exists){
    const t=this.t;
    const label=exists?t("HA-Sensor löschen","Delete HA sensor"):t("HA-Sensor aktivieren","Enable HA sensor");
    const b=this.btn(box,label,async()=>{
      const name=this.data.entities?.[key]||key;
      if(exists&&!confirm(name+"\n\n"+t("Nur diesen HA-Sensor löschen? Profil und Historie bleiben erhalten. Automatisierungen und Karten können dadurch ihre Entität verlieren.","Delete only this HA sensor? Profile and history are kept. Automations and cards may lose their entity.")))return;
      b.disabled=true;
      try{
        await this.ha.callService("homesentinel","set_sensor",{key,enabled:!exists});
        this.q("#message").textContent=t("Sensoränderung übernommen. Ansicht wird aktualisiert …","Sensor change accepted. Refreshing …");
        if(this.view==="device")this.go("sensors");
        setTimeout(async()=>{if(this.isConnected){await this.refresh();this.q("#message").textContent=""}},1800);
      }finally{b.disabled=false}
    });
    if(exists)b.className="danger";
    b.disabled=this.data.backend_version!=="0.12.1";
  },
  eventName(e){
    return this.t(({arrived:"Ankunft",departed:"Abwesenheit",unknown_device:"Unbekanntes Gerät",new_device:"Erstsichtung",returned:"Wiederkehr",dwell:"Mindestdauer erreicht",adapter_enter:"Scanner betreten",adapter_leave:"Scanner verlassen",scanner_changed:"Scannerwechsel",signal_high:"Signal hoch",signal_low:"Signal niedrig",scanner_online:"Scanner verfügbar",scanner_offline:"Scanner ausgefallen",mode_changed:"Moduswechsel",learning_finished:"Lernphase beendet"})[e]||e,e.replaceAll("_"," "))
  },
  async deviceView(x){
    const id=this.addr,r=this.device(id),d=this.data,t=this.t,p=d.presence[id],bar=tools(x);
    if(p)add(x,"em","● Online");else add(x,"small",d.unknown.includes(id)||d.mode==="disabled"?t("Status unbekannt","State unknown"):"Offline");
    this.btn(bar,t("Bearbeiten","Edit"),()=>this.edit(r));
    this.sensorButton(bar,"device_"+id,!!d.entities?.["device_"+id]||d.tracked.includes(id));
    this.btn(bar,t("Gerät und Historie löschen","Delete device and history"),async()=>{if(confirm(t("Profil und Historie löschen? Bei erneutem Empfang wird die Adresse wieder erfasst.","Delete profile and history? Future signals can recreate this address."))){await this.control("delete",id);this.go("devices")}}).className="danger";
    entry(x,[r.alias||r.name||id,id,r.description],[r.company||"—",r.kind||t("Adresstyp unbekannt","Address type unknown")],Object.fromEntries(this.labels)[r.category]);
    entry(x,[t("Erstmals","First"),this.date(r.first)],[t("Vorheriger Besuch","Previous visit"),this.date(r.previous)],[t("Zuletzt","Last"),this.date(r.last)]);
    entry(x,[r.visits||0,t("Besuche","Visits")],[duration(r.duration||0),t("Gesamt","Total")],[p?duration(p.last-p.start):"—",t("Aktuell","Current")]);
    if(p)entry(x,[t("Stärkster Scanner","Strongest scanner"),d.scanners[p.best]],[t("Zuvor","Previous"),d.scanners[p.previous]]);
    for(const s of d.live[id]||[]) entry(x,d.scanners[s.source],s.rssi+" dBm","≈ "+s.distance+" m");
    notice(x,t("Entfernungen sind Schätzungen. Herstellerangaben bezeichnen den Anbieter der BLE-Nutzdaten. Eine Adresse ist keine verlässliche Personenkennung.","Distances are estimates. Company IDs identify BLE payload providers. An address does not identify a person."));
    const changes=await this.read("switches",{address:id});
    if(this.view!=="device"||id!==this.addr)return;
    if(changes.length){add(x,"h3",t("Letzte Scannerwechsel","Recent scanner switches"));for(const e of changes.slice(0,100))entry(x,this.date(e.ts),(d.scanners[e.previous]||e.previous)+" → "+(d.scanners[e.source]||e.source))}
    const rows=await this.read("history",{address:id});
    if(this.view!=="device"||id!==this.addr)return;
    add(x,"h3",t("Besuche","Visits"));
    const actions=tools(x);
    this.btn(actions,"JSON ↓",()=>download("visits",rows));
    const display=chunk=>{for(const v of chunk)entry(x,[this.date(v.start),this.date(v.last)],duration(v.last-v.start),[d.scanners[v.source]||v.source,v.peak+" dBm · "+v.samples])};
    if(rows.length===1000){
      const more=this.btn(actions,t("Ältere laden","Load older"),async()=>{
        const chunk=await this.read("history",{address:id,start:rows.at(-1).id});
        if(this.view!=="device"||id!==this.addr)return;
        rows.push(...chunk);display(chunk);more.disabled=chunk.length<1000
      })
    }
    display(rows)
  },
  storageView(x){
    const t=this.t,d=this.data;
    entry(x,["SQLite",(d.size/1048576).toFixed(2)+" MiB"],[Object.keys(d.profiles).length,t("Profile","Profiles")]);
    notice(x,t("Der Export enthält private Geräteprofile, Scanneroptionen und Karten. Für eine vollständige Sicherung mit Historie das Home-Assistant-Backup verwenden.","Export includes private profiles, options and maps. Use Home Assistant backup for history."));
    const bar=tools(x);
    this.btn(bar,t("Sicherung herunterladen","Download backup"),async()=>download("HomeSentinel",await this.read("backup")));
    this.btn(bar,t("Datenbank komprimieren","Compact database"),()=>this.control("compact",true));
    const input=add(x,"input");input.type="file";input.accept=".json";
    this.btn(x,t("Importieren","Import"),async()=>{
      if(!input.files.length)return;
      const data=JSON.parse(await input.files[0].text());
      if(data.options&&!confirm(t("Auch Einstellungen übernehmen? Abbrechen importiert nur Profile und Karten.","Include settings? Cancel to import only profiles and maps.")))delete data.options;
      if(confirm(data.options?t("Profile zusammenführen, Karten und Einstellungen einschließlich Fristen ersetzen? Kürzere Fristen löschen ältere Daten.","Merge profiles and replace maps and settings? Shorter retention deletes older data."):t("Profile zusammenführen und Karten ersetzen?","Merge profiles and replace maps?"))){
        await this.control("restore",data);this.go("home")
      }
    });
    add(x,"hr");
    this.btn(x,t("Lokale Daten löschen","Erase local data"),async()=>{
      if(prompt(t("Alle Besuche, Profile und Karten löschen und Erfassung pausieren? Zur Bestätigung DELETE eingeben.","Erase visits, profiles and maps and pause collection? Type DELETE."))==="DELETE"){
        await this.control("clear","DELETE");this.go("home")
      }
    }).className="danger"
  }
});

// Input in metres. Only simultaneous readings from calibrated scanners are eligible.
function estimateBLE(points,width,height) {
  if(points.length<2)return [];
  if(points.length===2){
    const [a,b]=points,dx=b.x-a.x,dy=b.y-a.y,d=Math.hypot(dx,dy);
    if(!d||d>a.r+b.r||d<Math.abs(a.r-b.r))return [];
    const u=(a.r*a.r-b.r*b.r+d*d)/(2*d),v=Math.sqrt(Math.max(0,a.r*a.r-u*u));
    return (v?[1,-1]:[1]).map(sign=>({x:a.x+(dx*u-sign*dy*v)/d,y:a.y+(dy*u+sign*dx*v)/d,ambiguous:true}))
      .filter(p=>p.x>=0&&p.x<=width&&p.y>=0&&p.y<=height);
  }
  const mean=k=>points.reduce((s,p)=>s+p[k],0)/points.length;
  const mx=mean("x"),my=mean("y");
  let xx=0,yy=0,xy=0,xb=0,yb=0;
  for(const p of points){
    const x=p.x-mx,y=p.y-my,b=(x*x+y*y-p.r*p.r)/2;
    xx+=x*x;yy+=y*y;xy+=x*y;xb+=x*b;yb+=y*b;
  }
  const det=xx*yy-xy*xy;
  if(det<=0.01*(xx+yy)**2)return [];
  let x=mx+(xb*yy-yb*xy)/det,y=my+(yb*xx-xb*xy)/det;
  for(let i=0;i<10;i++){
    let a=.01,b=0,c=.01,u=0,v=0;
    for(const p of points){
      const dx=x-p.x,dy=y-p.y,d=Math.max(.001,Math.hypot(dx,dy)),w=1/Math.max(1,p.r);
      a+=w*(dx/d)**2;b+=w*dx*dy/(d*d);c+=w*(dy/d)**2;
      u+=w*dx/d*(p.r-d);v+=w*dy/d*(p.r-d);
    }
    const den=a*c-b*b;
    x+=(c*u-b*v)/den;y+=(a*v-b*u)/den;
  }
  if(!(x>=0&&y>=0&&x<=width&&y<=height))return [];
  const rms=Math.sqrt(points.reduce((s,p)=>s+(Math.hypot(x-p.x,y-p.y)-p.r)**2,0)/points.length);
  if(rms>Math.max(.7,mean("r")*.4))return [];
  return [{x,y,error:Math.max(.6,rms*2,mean("r")*.3)}];
}

HomeSentinel.prototype.mapView=async function(x){
  const t=this.t;
  let maps=await this.read("maps")||[];
  if(this.view!=="map")return;
  const bar=tools(x),choose=add(bar,"select");
  let current,img,drag,measure=null,idx=0,history=[],loaded=false;
  const upload=add(bar,"input");upload.type="file";upload.accept="image/png,image/jpeg,image/svg+xml,image/webp";
  const image=async url=>{const im=new Image();im.src=url;await im.decode();return im};
  const save=this.btn(bar,t("Speichern","Save"),async()=>{
    await this.control("maps",maps);this.mapDirty=false;save.textContent=t("Gespeichert","Saved")
  });
  const dirty=()=>{this.mapDirty=true;save.textContent=t("Speichern *","Save *")};
  this.btn(bar,t("Umbenennen","Rename"),()=>{if(current){const name=prompt(t("Name","Name"),current.name);if(name){current.name=name;choose.selectedOptions[0].textContent=name;dirty()}}});
  this.btn(bar,t("Karte entfernen","Remove map"),()=>{
    if(current&&confirm(t("Karte aus Entwurf entfernen?","Remove this map from draft?"))){
      maps.splice(idx,1);dirty();return selectMap(0)
    }
  });
  notice(x,t("Grundriss hochladen, Scanner auswählen und auf die Karte tippen. Vorhandene Punkte lassen sich im Bearbeitungsmodus verschieben. Danach speichern.","Upload a plan, select a scanner and tap the map. Drag points while editing. Save when finished."));
  const controls=tools(x),edit=add(controls,"input");edit.type="checkbox";
  add(controls,"small",t("Bearbeiten","Edit"));
  const source=add(controls,"select"),device=add(controls,"select");
  controls.classList.add("pinned");
  const opts=tools(x),flags={},palette={own:"#40db93",known:"#51baff",unknown:"#e4e9ef",watch:"#ffb23f",suspicious:"#ff6977",ignored:"#a29aac"};
  const toggle=(key,label,on=true)=>{
    const l=add(opts,"label");l.style="display:flex;align-items:center;margin:0;font-size:13px";
    const input=add(l,"input");input.type="checkbox";input.checked=on;input.dataset.layer=key;
    if(palette[key]){const dot=add(l,"b","●");dot.style.color=palette[key]}
    l.append(label);flags[key]=input;input.onchange=()=>draw();
  };
  for(const [k,name] of this.labels)toggle(k,name,k!=="ignored");
  toggle("scanner","Scanner");toggle("names",t("Namen","Names"));toggle("rssi","dBm",false);
  toggle("rings",t("Ringe bei Auswahl","Rings on selection"));toggle("past",t("Letzte Sichtungen","Last sightings"),false);
  toggle("locate",t("Eigene Geräte schätzen","Estimate own devices"),false);
  notice(x,t("Farbige Etiketten gehören zum stärksten platzierten Scanner. Sie zeigen keine genaue Position. Für eigene Geräte mit kalibrierten Scannern kannst du die Schätzung einschalten. Zwei Empfänger liefern mögliche Schnittpunkte, drei oder mehr eine Näherung. Bei unklaren Messungen bleibt das Etikett am Scanner.","Tags indicate the strongest mapped receiver, not an exact location. Enable estimates for your own devices with calibrated scanners. Two receivers give possible intersections, three or more give an estimate. Inconclusive readings stay attached to the receiver."));
  let hits=[],signature="",scope="";
  const updateSelectors=()=>{
    const d=this.data;
    const ids=[...new Set([...Object.keys(d.live),...Object.keys(d.stats),...Object.keys(d.profiles)])];
    const names=new Map(d.rows.slice().reverse().map(r=>[r.address,r.name]));
    const items=ids.map(a=>[a,((d.profiles[a]?.alias||names.get(a))?((d.profiles[a]?.alias||names.get(a))+" · "):"")+a]);
    const next=JSON.stringify([items,d.scanners]);
    if(next===signature)return;
    signature=next;choices(source,Object.entries(d.scanners));
    choices(device,[["",t("Alle Geräte","All devices")],...items]);
  };
  updateSelectors();
  const selectDevice=a=>{
    if(scope&&scope!==a){history=[];loaded=false;scope=""}
    device.value=a;draw()
  };
  this.btn(controls,t("Auswahl aufheben","Clear selection"),()=>selectDevice("")); 
  const view=add(controls,"select");
  choices(view,[["live","Live"],["status",t("Status","Status")],["history",t("Wiedergabe","Replay")],["heat","Heatmap"]]);
  const scale=add(controls,"small");
  this.btn(controls,t("Maßstab","Calibrate"),()=>{if(current){edit.checked=true;edit.onchange();measure=[];scale.textContent=t("Zwei Punkte anklicken","Tap two points")}});
  this.btn(controls,t("Punkt lösen","Unpin"),()=>{if(current){delete current.points[source.value];dirty();draw()}});
  const zoom=add(controls,"input");zoom.type="range";zoom.min=100;zoom.max=400;zoom.value=100;
  const vp=add(x,"div");vp.className="viewport";
  const canvas=add(vp,"canvas"),ctx=canvas.getContext("2d");
  zoom.oninput=()=>canvas.style.width=zoom.value+"%";
  const line=add(x,"p"),legend=tools(x);legend.id="deviceLegend";legend.style.maxHeight="170px";legend.style.overflow="auto";
  const timeline=tools(x),start=add(timeline,"input"),end=add(timeline,"input");
  function local(date){return new Date(+date-date.getTimezoneOffset()*60000).toISOString().slice(0,16)}
  start.type=end.type="datetime-local";start.value=local(new Date(Date.now()-3600000));end.value=local(new Date(Date.now()+60000));
  const stop=()=>{clearInterval(this.play);this.play=null};
  this.btn(timeline,t("Zeitraum laden","Load interval"),async()=>{
    stop();
    const a=Date.parse(start.value)/1000,b=Date.parse(end.value)/1000;
    if(!(a<b))throw Error(t("Zeitraum prüfen","Check interval"));
    const data=await this.read("signals",{start:a,end:b,address:device.value});
    if(data.length>20000)throw Error(t("Bitte kürzeren Zeitraum oder einzelnes Gerät wählen.","Choose a shorter interval or one device."));
    scope=device.value;history=data;loaded=true;slider.min=a;slider.max=b;slider.value=data[0]?.ts||a;
    if(view.value!=="heat")view.value="history";draw()
  });
  const slider=add(timeline,"input");slider.type="range";slider.step=1;slider.oninput=()=>{stop();draw()};
  const speed=add(timeline,"select");choices(speed,["1","5","10","60"].map(k=>[k,k+"×"]));
  this.btn(timeline,"▶ / Ⅱ",()=>{
    if(this.play){stop();return}
    if(!loaded)return;
    view.value="history";
    if(+slider.value>=+slider.max)slider.value=slider.min;
    this.play=setInterval(()=>{slider.value=+slider.value+Number(speed.value);draw();if(+slider.value>=+slider.max)stop()},1000)
  });
  notice(x,t("Ein Gerät auswählen, um Distanzringe zu sehen. Die gestrichelten Grenzen veranschaulichen ±6 dB, kein garantiertes Intervall. Die Heatmap zeigt die Zahl der Empfangsmeldungen am Scanner.","Select one device for distance rings. Dashes illustrate ±6 dB, not a guaranteed range. Heatmap shows signal counts per scanner."));
  const draw=()=>{
    if(!current||!img)return;
    const d=this.data,w=canvas.width,h=canvas.height,unit=w/current.width,rad=Math.max(9,w/68);
    ctx.clearRect(0,0,w,h);ctx.drawImage(img,0,0,w,h);
    const replay=["history","heat"].includes(view.value),heat=view.value==="heat",status=view.value==="status";
    const records=replay?history.filter(r=>heat||r.ts<=+slider.value&&r.ts>+slider.value-d.interval):Object.entries(d.live).flatMap(([address,v])=>v.map(r=>({...r,address,n:1})));
    updateSelectors();hits=[];
    const on=k=>flags[k]?.checked;
    const groups={},byDevice=new Map(),placed=new Set(Object.keys(current.points).filter(id=>id in d.scanners));
    const category=a=>d.profiles[a]?.category||"unknown";
    if(!replay&&!status&&on("past")){
      const seen=new Set([...Object.keys(d.live),...Object.keys(d.presence)]);
      for(const row of d.rows)if(!seen.has(row.address)){
        seen.add(row.address);records.push({...row,n:1,past:true})
      }
    }
    for(const r of records){
      if(!placed.has(r.source)||!on(category(r.address))||device.value&&r.address!==device.value)continue;
      if(!r.past){
        const g=groups[r.source]??={n:0,rssi:-999};
        g.n+=r.n;g.rssi=Math.max(g.rssi,r.rssi)
      }
      if(heat||status)continue;
      const [px,py]=current.points[r.source],c=d.calibration[r.source]||{reference:-59,attenuation:2};
      const rMeters=10**((c.reference-r.rssi)/(10*c.attenuation));
      if(!byDevice.has(r.address))byDevice.set(r.address,[]);
      byDevice.get(r.address).push({...r,x:px*w/unit,y:py*h/unit,r:rMeters})
    }
    const max=Math.max(1,...Object.values(groups).map(g=>g.n));
    const nodes=Object.entries(current.points).filter(([id])=>id in d.scanners);
    const labels=[];
    for(const [id,[px,py]] of nodes){
      const x=px*w,y=py*h,g=groups[id],c=d.calibration[id]||{reference:-59,attenuation:2};
      const circle=(r,color,fill=false)=>{ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);if(fill){ctx.fillStyle=color;ctx.fill()}else{ctx.strokeStyle=color;ctx.stroke()}};
      let text=d.scanners[id]||id;
      if(heat&&g){
        const radius=rad*(3+6*g.n/max),grad=ctx.createRadialGradient(x,y,0,x,y,radius);
        grad.addColorStop(0,"#ff4600ed");grad.addColorStop(.55,"#ffab2188");grad.addColorStop(1,"#ffaa0000");circle(radius,grad,true)
      }
      if(g&&!status){
        if(!heat&&device.value&&on("rings")){
          const meters=10**((c.reference-g.rssi)/(10*c.attenuation)),err=10**(6/(10*c.attenuation));
          ctx.lineWidth=rad/7;circle(meters*unit,"#00bbc9");ctx.setLineDash([6,6]);
          for(const k of [1/err,err])circle(meters*unit*k,"#00bbc9ac");
          ctx.setLineDash([]);text+=" · ≈ "+meters.toFixed(1)+" m"
        }else text+=" · "+g.n
      }
      if(on("scanner")||edit.checked||status)labels.push([x,y,text,(!replay&&!d.active[id])?"#da523f":g&&!status?"#03dbcd":"#648aa6"])
    }
    for(const [x,y,text,color] of labels){
      ctx.fillStyle=color;ctx.beginPath();ctx.arc(x,y,rad,0,Math.PI*2);ctx.fill();ctx.strokeStyle="#102536";ctx.lineWidth=2;ctx.stroke();
      ctx.font="bold "+Math.round(rad*1.1)+"px system-ui";const width=Math.min(w,ctx.measureText(text).width+14);
      const left=Math.max(0,Math.min(w-width,x-width/2)),top=y>rad*4?y-rad*3.4:y+rad;
      ctx.fillStyle="#0a2133ed";ctx.fillRect(left,top,width,rad*2);ctx.fillStyle="white";ctx.fillText(text,left+7,top+rad*1.4,width-14)
    }
    const anchored=new Map(),markers=[];
    const scroll=legend.scrollTop;legend.replaceChildren();
    legend.hidden=heat||status;
    const names=new Map(d.rows.slice().reverse().map(r=>[r.address,r.name]));
    const title=a=>d.profiles[a]?.alias||names.get(a)||a;
    const tag=(x,y,text,color,address,faded=false)=>{
      ctx.save();ctx.globalAlpha=faded ? .68 : 1;ctx.font="bold 23px system-ui";
      const tw=Math.min(385,ctx.measureText(text).width+44,w),left=Math.max(0,Math.min(w-tw,x)),top=Math.max(0,Math.min(h-40,y));
      ctx.fillStyle="#0a2133f5";ctx.fillRect(left,top,tw,39);
      ctx.fillStyle=color;ctx.beginPath();ctx.arc(left+16,top+19,9,0,Math.PI*2);ctx.fill();
      ctx.fillStyle="white";ctx.fillText(text,left+32,top+28,tw-39);ctx.restore();
      hits.push({left,top,tw,address});
    };
    let index=0;
    for(const [a,signals] of byDevice){
      index++;
      signals.sort((u,v)=>v.rssi-u.rssi);
      const best=signals[0],cat=category(a),color=palette[cat];
      const latest=Math.max(...signals.map(s=>s.ts??s.last));
      const recent=signals.filter(s=>latest-(s.ts??s.last)<=10);
      const estimates=on("locate")&&cat==="own"&&!best.past?estimateBLE(recent,current.width,h/unit):[];
      const note=best.past?t("Zuletzt","Last"):estimates.length?(estimates[0].ambiguous?t("Möglich","Possible"):t("Geschätzt","Estimate")):t("Empfang","Received");
      const desc=(on("names")?title(a):"#"+index)+(on("rssi")?" "+Math.round(best.rssi)+" dBm":"");
      if(estimates.length)for(const e of estimates)markers.push({...e,address:a,color,desc});
      else{
        const items=anchored.get(best.source)||[];
        items.push({a,color,desc:(best.past?"◷ ":"")+desc,past:best.past});anchored.set(best.source,items)
      }
      const b=this.btn(legend,"● "+(on("names")?title(a):"#"+index)+" · "+note+" · "+d.scanners[best.source]+(on("rssi")?" · "+Math.round(best.rssi)+" dBm":"")+(best.past?" · "+this.date(best.last):""),()=>selectDevice(a));
      b.title=on("names")?a:note;b.style.borderLeft="5px solid "+color;b.style.fontSize="12px";
    }
    legend.scrollTop=scroll;
    for(const [src,items] of anchored){
      const [px,py]=current.points[src],x=px*w,y=py*h;
      const left=x>w-410?x-408:x+30;
      const limit=Math.min(5,Math.max(1,Math.floor(h/44)));
      const count=Math.min(limit,items.length);
      const top=Math.max(0,Math.min(h-count*44,y+30));
      ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(left+10,top+18);ctx.strokeStyle="#17374b";ctx.lineWidth=4;ctx.stroke();
      items.slice(0,count).forEach(({a,color,desc,past},i)=>{
        const extra=i===count-1&&items.length>count?" +"+(items.length-count):"";
        tag(left,top+44*i,desc+extra,color,a,past)
      })
    }
    for(const m of markers){
      const x=m.x*unit,y=m.y*unit;
      ctx.fillStyle=m.color+"33";ctx.strokeStyle=m.color;ctx.lineWidth=4;
      ctx.beginPath();ctx.arc(x,y,m.error?m.error*unit:24,0,Math.PI*2);ctx.fill();ctx.stroke();
      ctx.fillStyle=m.color;ctx.beginPath();ctx.arc(x,y,12,0,Math.PI*2);ctx.fill();
      tag(x+18,y-20,(m.ambiguous?"? ":"≈ ")+m.desc,m.color,m.address)
    }
    if(measure?.length){ctx.fillStyle="#e85011";ctx.fillRect(measure[0][0]*w-5,measure[0][1]*h-5,10,10)}
    line.textContent=(replay?(loaded?(heat?history.length+t(" Intervalle"," intervals"):this.date(+slider.value)):t("Bitte Zeitraum laden","Load an interval")):view.value)+" · "+nodes.length+" Scanner · "+(heat||status?"":byDevice.size+t(" Geräte · "," devices · "))+current.width.toFixed(1)+" m "+t("Breite","wide");
  };
  this.drawMap=draw;
  async function selectMap(index){
    idx=index;current=maps[idx];measure=null;
    choices(choose,maps.map((m,i)=>[String(i),m.name]));choose.value=String(idx);
    canvas.hidden=!current;
    if(!current){line.textContent="";legend.replaceChildren();return}
    img=await image(current.image);canvas.width=1600;canvas.height=Math.min(4800,Math.round(1600*img.height/img.width));draw()
  }
  choose.onchange=()=>this.run(()=>selectMap(Number(choose.value)));
  upload.onchange=()=>this.run(async()=>{
    const file=upload.files[0];if(!file)return;
    const url=URL.createObjectURL(file);
    try{
      const im=await image(url),tmp=document.createElement("canvas"),ratio=Math.min(1,1800/Math.max(im.width,im.height));
      tmp.width=im.width*ratio;tmp.height=im.height*ratio;
      if(!tmp.width||tmp.height>3*tmp.width)throw Error(t("Bitte Querformat verwenden.","Use landscape format."));
      const g=tmp.getContext("2d");g.fillStyle="white";g.fillRect(0,0,tmp.width,tmp.height);g.drawImage(im,0,0,tmp.width,tmp.height);
      const name=prompt(t("Kartenname","Map name"),file.name);if(!name)return;
      const width=Number(prompt(t("Gesamte Breite in Metern","Total width in metres"),"30")?.replace(",","."));
      if(!(width>0&&width<=100000))return;
      maps.push({name,width,points:{},image:tmp.toDataURL("image/webp",.82)});
      edit.checked=true;edit.onchange();dirty();await selectMap(maps.length-1)
    }finally{URL.revokeObjectURL(url);upload.value=""}
  });
  const position=e=>{const b=canvas.getBoundingClientRect();return [(e.clientX-b.left)/b.width,(e.clientY-b.top)/b.height].map(v=>Math.max(0,Math.min(v,1)))};
  canvas.onpointerdown=e=>{
    if(!current)return;
    const p=position(e);
    if(!edit.checked){
      const x=p[0]*canvas.width,y=p[1]*canvas.height;
      const hit=hits.slice().reverse().find(b=>x>=b.left&&x<=b.left+b.tw&&y>=b.top&&y<=b.top+40);
      if(hit)selectDevice(hit.address);
      return;
    }
    if(measure){
      measure.push(p);
      if(measure.length===2){
        const distance=Math.hypot(p[0]-measure[0][0],(p[1]-measure[0][1])*canvas.height/canvas.width);
        const meters=Number(prompt(t("Abstand in Metern","Distance in metres"))?.replace(",","."));
        if(distance&&meters>0&&meters/distance<=100000){current.width=meters/distance;dirty()}
        measure=null;scale.textContent=""
      }
      draw();return
    }
    drag=Object.keys(current.points).find(k=>Math.hypot(p[0]-current.points[k][0],(p[1]-current.points[k][1])*canvas.height/canvas.width)<.022)||source.value;
    if(drag){canvas.setPointerCapture(e.pointerId);current.points[drag]=p;source.value=drag;dirty();draw()}
  };
  canvas.onpointermove=e=>{if(drag){current.points[drag]=position(e);draw()}};
  canvas.onpointerup=canvas.onpointercancel=()=>{drag=null};
  edit.onchange=()=>canvas.style.touchAction=edit.checked?"none":"auto";
  device.onchange=()=>selectDevice(device.value);
  start.onchange=end.onchange=()=>{stop();history=[];loaded=false;scope="";draw()};
  view.onchange=()=>{stop();draw()};
  await selectMap(0)
};
HomeSentinel.prototype.learningView=function(x){
  const t=this.t,labels=Object.fromEntries(this.labels),date=this.date;
  const states={insufficient:t("Zu wenig Vergleichsdaten","Insufficient coverage"),constant:t("Weitgehend durchgehend","Mostly continuous"),once:t("Ein Besuch","One visit"),night:t("Nur nachts","Night only"),day:t("Nur tagsüber","Day only"),regular:t("Regelmäßig","Regular"),occasional:t("Gelegentlich","Occasional")};
  const field=(parent,title,items)=>{
    const el=add(parent,"select");el.setAttribute("aria-label",title);choices(el,items);return el
  };
  const top=tools(x),choose=field(top,t("Zeitraum","Period"),[]),compare=field(top,t("Vergleich","Compare"),[]);
  const actions=tools(x),summary=add(x,"div"),filters=tools(x),search=add(filters,"input");
  filters.classList.add("pinned");
  search.type="search";search.placeholder=t("Name, Adresse, Hersteller","Name, address, company");
  const category=field(filters,t("Kategorie","Category"),[["",t("Alle Kategorien","All categories")],...this.labels]);
  const state=field(filters,t("Einstufung","Classification"),[["",t("Alle Muster","All patterns")],...Object.entries(states)]);
  const scanner=field(filters,"Scanner",[]);
  const order=field(filters,t("Sortieren","Sort"),[["samples",t("Meldungen","Signals")],["visits",t("Besuche","Visits")],["duration",t("Empfangsdauer","Reception time")],["high","RSSI"],["days",t("Tage","Days")],["last",t("Zuletzt","Last")],["name","Name A–Z"]]);
  const bulk=tools(x),selected=new Set(),expanded=new Set(),batch=field(bulk,t("Zuordnen","Classify"),this.labels);
  let rows=[],filtered=[],prior=null,page=0,request=0,run=null;
  const all=this.btn(bulk,t("Seite auswählen","Select page"),()=>{for(const r of filtered.slice(page*50,page*50+50))selected.add(r.address);render()});
  this.btn(bulk,t("Auswahl aufheben","Clear selection"),()=>{selected.clear();render()});
  const apply=this.btn(bulk,t("Zuordnen","Classify"),async()=>{
    if(!selected.size||!confirm(selected.size+" → "+labels[batch.value]+"? "+t("Bestehende Kategorien werden ersetzt.","Existing categories will be replaced.")))return;
    await this.control("classify",{addresses:[...selected],category:batch.value});selected.clear();render()
  });
  this.btn(bulk,"JSON ↓",()=>download("HomeSentinel-learning",{run,devices:filtered,comparison:prior?[...prior.values()]:undefined}));
  const prev=this.btn(bulk,"←",()=>{page--;render()}),next=this.btn(bulk,"→",()=>{page++;render()}),count=add(bulk,"small"),list=add(x,"div");
  function render(){
    const d=self.data;
    const items=rows.map(r=>{
      const profile=d.profiles[r.address]||{},meta=d.stats[r.address]||{};
      return {...r,category:profile.category||"unknown",alias:profile.alias||"",description:profile.description||"",name:profile.alias||r.name||meta.name||r.address,company:r.company||meta.company||""}
    });
    filtered=items.filter(r=>(!category.value||category.value===r.category)&&(!state.value||state.value===r.status)&&(!scanner.value||r.sources[scanner.value])&&[r.address,r.name,r.company,r.description,r.alias].join(" ").toLowerCase().includes(search.value.trim().toLowerCase()));
    filtered.sort((a,b)=>order.value==="name"?a.name.localeCompare(b.name):(b[order.value]??-999)-(a[order.value]??-999));
    page=Math.max(0,Math.min(page,Math.ceil(filtered.length/50)-1));prev.disabled=page===0;next.disabled=(page+1)*50>=filtered.length;
    count.textContent=filtered.length+" / "+items.length+" · "+(page+1)+" / "+Math.max(1,Math.ceil(filtered.length/50));
    apply.disabled=!selected.size||selected.size>500;apply.textContent=t("Zuordnen","Classify")+" ("+selected.size+"/500)";
    all.disabled=!filtered.length;list.replaceChildren();
    if(!filtered.length)add(list,"p",t("Keine passenden Sichtungen","No matching observations"));
    const db=v=>v==null?"—":v+" dBm";
    for(const r of filtered.slice(page*50,page*50+50)){
      const id=r.address,a=entry(list,[r.name,id,r.company||"—",labels[r.category]],[states[r.status],r.days+" "+(r.days===1?t("Tag","day"):t("Tage","days")),t("Besuche ","Visits ")+(r.visits??"—"),r.duration==null?"—":duration(r.duration)],[r.samples+t(" Meldungen"," signals"),t("Tag / Nacht ","Day / night ")+(r.samples-r.night)+" / "+r.night,Object.keys(r.sources).length+" Scanner",db(r.avg)]);
      const check=document.createElement("input");check.type="checkbox";check.checked=selected.has(id);check.setAttribute("aria-label",r.name);a.prepend(check);
      check.onchange=()=>{if(check.checked)selected.add(id);else selected.delete(id);render()};
      self.btn(a,t("Bearbeiten","Edit"),()=>self.edit({...self.device(id),name:r.name}));
      const detail=add(a,"details");detail.style="flex-basis:100%;margin:0";add(detail,"summary",t("Zeiten und Scanner","Times and scanners"));
      detail.open=expanded.has(id);detail.ontoggle=()=>{if(detail.isConnected){if(detail.open)expanded.add(id);else expanded.delete(id)}};
      add(detail,"div",date(r.first)+" → "+date(r.last));
      if(prior){
        const old=prior.get(id);
        add(detail,"div",old?t("Vorher · Meldungen / Besuche ","Previous · signals / visits ")+old.samples+" / "+(old.visits??"—"):t("Im Vergleichszeitraum nicht empfangen","Not seen in comparison"))
      }
      add(detail,"div",t("Stärkster Scanner im Mittel","Strongest average receiver")+" · "+(d.scanners[r.best]||r.best||"—"));
      add(detail,"div",t("Minimum / Mittel / Maximum","Minimum / mean / maximum")+" · "+[r.low,r.avg,r.high].map(db).join(" / "));
      for(const [src,v] of Object.entries(r.sources))add(detail,"small",(d.scanners[src]||src)+" · "+v.samples+" × · "+db(v.avg)).style.display="block";
      if(r.complete){
        add(detail,"small",t("Meldungen nach Ortsstunde · 00–23 Uhr","Signals by local hour · 00–23"));
        const chart=add(detail,"div");chart.className="chart";chart.style.height="52px";
        r.hours.forEach((v,i)=>{const n=add(chart,"div");n.style.height=100*v/Math.max(1,...r.hours)+"%";n.title=i+":00 · "+v});
      }else add(detail,"small",t("Altdaten · fehlende Messwerte wurden nicht rekonstruiert.","Legacy data · missing measurements were not reconstructed."))
    }
  }
  const self=this;
  filters.oninput=()=>{page=0;render()};
  const refresh=async()=>{
    const d=this.data,runs=d.runs||[],live=d.mode==="learning",id=++request;
    const periods=runs.map(r=>[String(r.session),date(r.session)]);
    choices(choose,periods);choices(compare,[["",t("Vergleichen mit …","Compare with …")],...periods.filter(([k])=>k!==choose.value)]);
    const sid=Number(choose.value);
    actions.replaceChildren();
    if(live){
      if(!d.catchup_until)this.btn(actions,d.paused?t("Fortsetzen","Resume"):t("Pausieren","Pause"),()=>this.control(d.paused?"resume":"pause",true));
      this.btn(actions,t("Um 24 h verlängern","Extend by 24 h"),()=>this.control("extend",true));
      this.btn(actions,t("Beenden","Finish"),()=>this.control("mode","normal"))
    }else this.btn(actions,t("Lernphase starten","Start learning"),async()=>{choose.replaceChildren();selected.clear();await this.control("mode","learning")});
    if(sid&&(!live||sid!==d.learning_start))this.btn(actions,t("Zeitraum löschen","Delete session"),async()=>{
      if(confirm(date(sid)+" · "+t("Nur diese Lerndaten endgültig löschen?","Permanently delete only this learning session?"))){selected.clear();await this.control("drop_run",sid)}
    }).className="danger";
    if(!sid){
      summary.replaceChildren();notice(summary,t("Keine gespeicherten Lernphasen. Reguläre Meldungen sind bis zum geplanten Ende stumm.","No stored sessions. Regular alerts are muted until the scheduled end."));
      rows=[];run=null;prior=null;render();return
    }
    const [report,other]=await Promise.all([this.read("lesson",{start:sid}),compare.value?this.read("lesson",{start:Number(compare.value)}):null]);
    if(request!==id||!x.contains(top))return;
    run=report.run;rows=report.rows;prior=other?new Map(other.rows.map(r=>[r.address,r])):null;
    const sources=new Set(rows.flatMap(r=>Object.keys(r.sources)));
    choices(scanner,[["",t("Alle Scanner","All scanners")],...[...sources].map(s=>[s,d.scanners[s]||s])]);
    summary.replaceChildren();
    const current=live&&sid===d.learning_start;
    const catchingUp=current&&d.catchup_until;
    if(catchingUp&&run){
      const missing=Math.max(0,Math.ceil(86400-run.observed));
      notice(summary,t("Fehlende Beobachtungszeit · ","Observation time still needed · ")+duration(missing)+
        t(". Reguläre Meldungen sind wieder aktiv. Die Lernphase endet bei 24 Stunden Beobachtung, spätestens um ",
          ". Regular alerts are active again. Learning ends at 24 hours of observation or by ")+date(d.catchup_until)+".")
    }else if(current){
      const now=d.paused||Date.now()/1000,remain=Math.max(0,d.until-now),pct=Math.min(100,100*(now-sid)/Math.max(1,d.until-sid));
      const progress=add(summary,"progress");progress.max=100;progress.value=pct;progress.style="width:100%;accent-color:var(--primary-color)";
      add(summary,"p",(d.paused?t("Pausiert","Paused"):t("Läuft","Running"))+" · "+pct.toFixed(1)+" % · "+duration(remain)+t(" übrig"," left")+(d.paused?"":" · "+date(d.until)))
    }
    const unknown=rows.filter(r=>(d.profiles[r.address]?.category||"unknown")==="unknown").length;
    entry(summary,[date(sid),date(run?.finish)],[rows.length+t(" Adressen"," addresses"),unknown+t(" unbekannt"," unknown"),(rows.length-unknown)+t(" zugeordnet"," classified")],[sources.size+t(" empfangende Scanner"," receiving scanners"),rows.filter(r=>r.visits===1).length+t(" einmalig"," single visit"),rows.filter(r=>r.visits>1).length+t(" mehrfach"," multiple visits")]);
    if(run){
      add(summary,"p",t("Beobachtungszeit · Tag / Nacht ","Observed time · day / night ")+duration(run.observed-run.night)+" / "+duration(run.night));
      if(run.legacy)notice(summary,t("Ältere Lernphase mit unvollständigen Messdaten.","Older session with incomplete measurements."));
      else if(!catchingUp&&(run.observed<86400||Math.min(run.night,run.observed-run.night)<14400)){
        let hint=t("Einstufung ab 24 h Beobachtung mit mindestens 4 h am Tag und 4 h nachts (22–6 Uhr).","Patterns require 24 h of observation with at least 4 h each of daytime and night (22:00–06:00).");
        if(current&&d.one_day)hint+=t(" Bei kurzen Ausfällen misst HomeSentinel bis zu 15 Minuten nach. Bei längeren Lücken kannst du vor Ablauf um 24 h verlängern."," HomeSentinel can make up short gaps for up to 15 minutes. For longer gaps, extend by 24 h before the session ends.");
        if(current)hint+=t(" Reguläre Meldungen sind bis zum geplanten Ende stumm."," Regular alerts are muted until the scheduled end.");
        notice(summary,hint)
      }
    }
    if(prior){
      const ids=new Set(rows.map(r=>r.address)),same=rows.filter(r=>prior.has(r.address)).length;
      add(summary,"p",same+t(" gemeinsam · "," shared · ")+(ids.size-same)+t(" neu · "," new · ")+(prior.size-same)+t(" nur zuvor"," previous only"))
    }
    render()
  };
  choose.onchange=()=>{selected.clear();expanded.clear();page=0;this.run(refresh)};
  compare.onchange=()=>this.run(refresh);
  this.refreshLessons=()=>this.run(refresh);
  this.refreshLessons()
};

HomeSentinel.prototype.scannerView=function(x){
  const t=this.t,initial=this.data.scanner_settings;
  if(!initial)return notice(x,t("Scanner-Einstellungen benötigen das aktuelle Backend.","Scanner settings require the current backend."));
  const {defaults,rows}=initial;
  const fields=[
    ["floor",t("Erfassungsgrenze","Minimum RSSI"),"dBm",-127,0],
    ["threshold",t("Meldeschwelle","Alert threshold"),"dBm",-127,0],
    ["reference",t("Referenz bei 1 m","Reference at 1 m"),"dBm",-110,-1],
    ["offset",t("Signalkorrektur","Signal offset"),"dB",-40,40],
    ["attenuation",t("Dämpfungsfaktor","Attenuation"),"",1,8],
    ["smoothing",t("Glättung","Smoothing"),"s",0,300]
  ];
  const bar=tools(x);bar.classList.add("pinned");
  const count=add(bar,"small"),reset=add(bar,"button",t("Verwerfen","Discard"));
  const save=add(bar,"button",t("Speichern","Save"));
  save.className="primary";
  notice(x,t("Aktiv gilt für HomeSentinel. Leere Felder übernehmen den angezeigten Standard. Die Erfassungsgrenze filtert schwache Signale. Beim Erreichen der Meldeschwelle kann eine Automation auslösen.","Enabled applies to HomeSentinel. Empty fields inherit the displayed defaults. Minimum RSSI filters weak signals. Reaching the alert threshold can trigger an automation."));
  const form=add(x,"div"),cards=new Map();

  let changes={},saving=false;
  for(const [src,r] of Object.entries(rows).sort((a,b)=>a[1].name.localeCompare(b[1].name))){
    const box=add(form,"article");box.className="receiver";
    const head=add(box,"div");head.className="receiverHead";
    const name=add(head,"span");add(name,"b",r.name);if(!r.name.includes(src))add(name,"small",src);
    const live=add(head,"span"),limits=add(head,"span");
    const toggle=add(head,"label",t("Aktiv","Enabled")),enabled=add(toggle,"input");
    enabled.type="checkbox";enabled.checked=r.enabled;enabled.setAttribute("aria-label",r.name+" · "+toggle.textContent);
    const details=add(box,"details");add(details,"summary",t("Schwellwerte und Kalibrierung","Thresholds and calibration"));
    const grid=add(details,"div");grid.className="receiverGrid";
    const inputs={};
    for(const [k,label,unit,min,max] of fields){
      const wrap=add(grid,"label",label+(unit?" ("+unit+")":""));
      const input=inputs[k]=add(wrap,"input");
      Object.assign(input,{type:"number",min,max,step:k==="floor"||k==="threshold"?"1":"any",placeholder:String(defaults[k]),value:r[k]??""});
      input.name=k;
      add(wrap,"small",t("Standard","Default")+" · "+defaults[k]+(unit?" "+unit:""));
    }
    const inherit=add(details,"button",t("Alle Werte auf Standard setzen","Reset all values to defaults"));
    inherit.type="button";inherit.onclick=()=>{for(const n of Object.values(inputs))n.value="";update()};
    cards.set(src,{box,enabled,live,limits,inputs,details});
  }
  if(!cards.size)notice(x,t("Keine Bluetooth-Scanner gefunden.","No Bluetooth scanners found."));
  const update=()=>{
    const d=this.data,delta=d.threshold_delta||0;
    changes=Object.create(null);
    let active=0;
    for(const [src,c] of cards){
      const r=rows[src],patch={};
      if(c.enabled.checked)active++;
      if(c.enabled.checked!==r.enabled)patch.enabled=c.enabled.checked;
      for(const [k,n] of Object.entries(c.inputs)){
        const v=n.value===""?null:n.valueAsNumber;
        if(v!==(r[k]??null))patch[k]=v;
      }
      const changed=!!Object.keys(patch).length;
      if(changed)changes[src]=patch;
      c.box.classList.toggle("changed",changed);
      const signals=Object.values(d.live).flat().filter(s=>s.source===src);
      const on=Object.hasOwn(d.active,src);
      c.live.replaceChildren();
      add(c.live,on?"em":"b",!r.enabled?t("Ausgeschlossen","Excluded"):on?"● Online":"Offline");
      add(c.live,"small",signals.length+" "+t("Adressen","addresses")+(signals.length?" · "+Math.max(...signals.map(s=>s.rssi))+" dBm":""));
      const floor=c.inputs.floor.value||defaults.floor,threshold=Number(c.inputs.threshold.value||defaults.threshold)+delta;
      c.limits.replaceChildren();
      add(c.limits,"b",floor+" / "+threshold+" dBm");
      add(c.limits,"small",t("Erfassung / Meldung","Minimum / alert")+(delta?" ("+(delta>0?"+":"")+delta+" dB)":""));
      if(threshold<Number(floor))add(c.limits,"small",t("Meldeschwelle unter Erfassungsgrenze","Alert below minimum")).className="danger";
    }
    const n=Object.keys(changes).length;
    this.scannerDirty=n>0||!!form.querySelector(":invalid");
    count.textContent=active+" / "+cards.size+" "+t("aktiv","enabled")+(n?" · "+n+" "+t("geändert","changed"):"");
    save.disabled=saving||!this.scannerDirty;reset.disabled=save.disabled;
  }

  form.oninput=update;
  reset.onclick=()=>{this.scannerDirty=false;this.go("scanners")};
  save.onclick=()=>this.run(async()=>{
    if(saving)return;
    for(const c of cards.values())for(const n of Object.values(c.inputs)){
      if(!n.validity.valid){c.details.open=true;n.reportValidity();return}
    }
    if(!Object.keys(changes).length)return;
    if(![...cards.values()].some(c=>c.enabled.checked)&&!confirm(t("Alle Scanner für HomeSentinel deaktivieren?","Disable all scanners for HomeSentinel?")))return;
    saving=true;form.inert=true;update();
    try{
      await this.ha.callService("homesentinel","control",{action:"scanners",value:changes});
      if(!form.isConnected)return;
      this.scannerDirty=false;
      if(this.view==="scanners"){
        this.q("#message").textContent="";
        count.textContent=t("Gespeichert · neu laden …","Saved · reloading …");
        let attempts=0;
        const refreshBeforeSave=this.refreshScanners;
        this.refreshScanners=()=>{
          const latest=this.data.scanner_settings?.rows;
          if(Object.entries(changes).every(([src,patch])=>Object.entries(patch).every(([k,v])=>(latest?.[src]?.[k]??null)===v))){
            this.updateView(true);
          }else if(++attempts>=3){
            this.refreshScanners=refreshBeforeSave;saving=false;form.inert=false;update();
            this.q("#message").textContent=t("Übernahme nicht bestätigt. Bitte Werte prüfen.","Changes not confirmed. Please verify the settings.");
          }
        };
      }
    }catch(e){saving=false;form.inert=false;update();throw e}
  });
  this.refreshScanners=()=>{
    if(!saving&&!this.scannerDirty&&!form.querySelector("details[open]")&&JSON.stringify(initial)!==JSON.stringify(this.data.scanner_settings))return this.updateView(true);
    if(!saving)update()
  };
  update()
};

HomeSentinel.prototype.periodView=function(box){
  const t=this.t;
  add(box,"h3",t("Angekommen und wieder gegangen","Arrived and departed"));
  const now=new Date(),format=d=>new Date(+d-d.getTimezoneOffset()*60000).toISOString().slice(0,16);
  const bar=tools(box);
  const dateField=(label,value)=>{
    const input=add(add(bar,"label",label),"input");
    input.type="datetime-local";input.required=true;input.value=value;
    return input
  };
  const start=dateField(t("Start","Start"),format(new Date(+now-3600000)));
  const stop=dateField(t("Stopp","Stop"),format(now));
  const search=add(bar,"button",t("Zeitraum auswerten","Show results"));search.className="primary";
  add(box,"small",t("Browserzeit","Browser time")+" · "+Intl.DateTimeFormat().resolvedOptions().timeZone+
    t(" · Beide Minuten zählen mit. Als Abgang gilt die erkannte Abwesenheit nach dem Empfangs-Timeout. Die Aufbewahrungsfrist für Ereignisse gilt auch hier.",
      " · Includes both minutes. Departure is confirmed after the reception timeout. Event retention applies."));
  const result=add(box,"div");result.setAttribute("aria-live","polite");
  let generation=0;
  start.oninput=stop.oninput=()=>{generation++;result.replaceChildren();search.disabled=false};
  search.onclick=async()=>{
    const a=Date.parse(start.value)/1000,b=Date.parse(stop.value)/1000;
    const token=++generation;
    result.replaceChildren();
    if(!start.validity.valid||!stop.validity.valid||!Number.isFinite(a)||!Number.isFinite(b)||a>b||
       format(new Date(a*1000))!==start.value||format(new Date(b*1000))!==stop.value){
      add(result,"output",t("Bitte Start und Stopp prüfen. Der Start darf nicht nach dem Stopp liegen.","Check both dates. Start cannot be later than stop."));return
    }
    search.disabled=true;
    const progress=add(result,"p",t("Lade Aufenthalte …","Loading stays …"));
    try{
      const groups=new Map();let total=0,cursor=0,legacy=false;
      while(true){
        const batch=await this.read("completed",{start:a,end:b+60,cursor});
        if(token!==generation||!box.isConnected)return;
        for(const row of batch){
          if(!groups.has(row.address))groups.set(row.address,[]);
          groups.get(row.address).push(row);
          if(row.last_signal==null)legacy=true;
        }
        total+=batch.length;
        if(batch.length<500)break;
        const next=batch.at(-1).id;
        if(!next||(cursor&&next>=cursor))throw Error(t("Fehler beim Nachladen","Invalid page"));
        cursor=next;progress.textContent=String(total)+" …"
      }
      result.replaceChildren();
      if(!total){notice(result,t("Keine vollständigen Aufenthalte im gespeicherten Zeitraum gefunden.","No complete stays found in the retained period."));return}
      const top=tools(result);
      add(top,"b",groups.size+t(" Geräte · "," devices · ")+total+t(" Aufenthalte"," stays"));
      this.btn(top,"JSON ↓",()=>download("completed",{start:a,endExclusive:b+60,devices:Array.from(groups,([address,stays])=>({address,stays}))}));
      if(legacy)notice(result,t("Mit * markierte Aufenthalte stammen aus älteren Ereignispaaren. Fehlende Meldungen können das Ergebnis verfälschen.","* Older stays are reconstructed from event pairs. Missing events can affect results."));
      const entries=[...groups],list=add(result,"div");
      const source=s=>this.data.scanners[s]||this.data.scanner_settings?.rows?.[s]?.name||s||"—";
      function showRow(parent,r){
        const item=entry(parent,[t("Ankunft","Arrival"),this.date(r.arrival),source(r.entry_source)],
          [t("Abgang","Departure")+(r.last_signal==null?" *":""),this.date(r.departure),source(r.exit_source)],
          [duration(Math.round(r.departure-r.arrival)),r.last_signal==null?"":t("Letzter Empfang · ","Last signal · ")+this.date(r.last_signal)]);
        return item
      }
      let pos=0;
      const more=this.btn(result,t("Weitere Geräte","More devices"),()=>render());
      const render=()=>{
        for(const [address,stays] of entries.slice(pos,pos+50)){
          const d=this.device(address),block=add(list,"div"),head=tools(block);
          add(head,"b",d.alias||d.name||address);
          if(d.alias||d.name)add(head,"small",address);
          if(!this.embedded)this.btn(head,"Details",()=>this.go("device",address));
          showRow.call(this,block,stays[0]);
          if(stays.length>1){
            const details=add(block,"details");
            add(details,"summary",t("Weitere Aufenthalte","Other stays")+" · "+(stays.length-1));
            details.ontoggle=()=>{
              if(!details.open)return;
              details.ontoggle=null;
              for(const r of stays.slice(1))showRow.call(this,details,r)
            }
          }
        }
        pos+=50;more.hidden=pos>=entries.length
      };
      render()
    }catch(error){
      if(token===generation){result.replaceChildren();add(result,"output",error.message||String(error))}
    }finally{if(token===generation)search.disabled=false}
  }
};

if(!customElements.get("homesentinel-panel"))customElements.define("homesentinel-panel",HomeSentinel);
