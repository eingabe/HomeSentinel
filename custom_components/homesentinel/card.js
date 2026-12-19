class HomeSentinelCard extends HTMLElement {
  setConfig(config){this.config=config;this.last=null;this.panel=null;if(this.shadowRoot)this.shadowRoot.replaceChildren()}
  set hass(ha){
    const c=this.config||{},root=this.shadowRoot||this.attachShadow({mode:"open"});
    if(["home","map","stats","events"].includes(c.view)){
      if(!ha.user?.is_admin){root.textContent="HomeSentinel · Admin";return}
      if(!this.panel){
        const panel=document.createElement("homesentinel-panel");
        this.panel=panel;
        panel.embedded=c.view;
        const card=document.createElement("ha-card");
        card.style="display:block;max-height:750px;overflow:auto";
        card.append(panel);root.replaceChildren(card);
        this.currentHA=ha;
        import("/homesentinel-assets/panel-0120.js").then(()=>{panel.hass=this.currentHA}).catch(()=>{root.textContent="HomeSentinel offline";this.panel=null});
      }
      this.currentHA=ha;
      if(customElements.get("homesentinel-panel"))this.panel.hass=ha;
      return;
    }
    const de=ha.language.startsWith("de");
    const states=c.entities||[c.entity||"sensor.homesentinel_online","sensor.homesentinel_scanner"];
    const values=states.map(k=>ha.states[k]).filter(Boolean);
    const signature=JSON.stringify([values.map(s=>[s.state,s.attributes.friendly_name]),c,de]);
    if(signature===this.last)return;
    this.last=signature;
    root.innerHTML='<ha-card><div style="padding:18px"><a href="/homesentinel" style="color:var(--primary-text-color);display:flex;align-items:center;font-size:19px;text-decoration:none;gap:10px"><img width="34" src="/homesentinel-assets/icon.png">HomeSentinel</a></div></ha-card>';
    if(c.title)root.querySelector("a").append(" · "+c.title);
    const box=root.querySelector("div");
    for(const s of values){
      const row=document.createElement("div");row.style="display:flex;justify-content:space-between;margin-top:12px";
      row.textContent=(s.attributes.friendly_name||s.entity_id).replace(/^HomeSentinel /,"");
      const b=document.createElement("b");b.textContent=s.state+" "+(s.attributes.unit_of_measurement||"");row.append(b);box.append(row)
    }
    if(!values.length)box.append(de?"Bitte entities konfigurieren":"Configure entities");
  }
  getCardSize(){return 3}
}
if(!customElements.get("homesentinel-card")){
  customElements.define("homesentinel-card",HomeSentinelCard);
  (window.customCards??=[]).push({type:"homesentinel-card",name:"HomeSentinel",description:"Bluetooth · HomeSentinel"});
}
