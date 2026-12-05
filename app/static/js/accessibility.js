(() => {
 const panel=document.getElementById('accessibility-panel');
 const open=document.getElementById('accessibility-open');
 if (!panel || !open) return;
 const controls=[...panel.querySelectorAll('[data-access]')];
 let prefs={};
 try {prefs=JSON.parse(localStorage.getItem('undac-accessibility')||'{}')||{};}catch{}
 function apply(){for(const item of controls){item.checked=!!prefs[item.dataset.access];document.documentElement.classList.toggle('access-'+item.dataset.access,item.checked);}}
 function save(){try{localStorage.setItem('undac-accessibility',JSON.stringify(prefs));}catch{}}
 apply();
 for(const item of controls)item.addEventListener('change',()=>{prefs[item.dataset.access]=item.checked;apply();save();});
 open.addEventListener('click',()=>panel.showModal());
 document.getElementById('accessibility-close').addEventListener('click',()=>panel.close());
 panel.addEventListener('close',()=>open.focus());
 document.getElementById('accessibility-reset').addEventListener('click',()=>{prefs={};apply();save();if('speechSynthesis' in window) speechSynthesis.cancel();});
 const read=document.getElementById('accessibility-read');
 if(!('speechSynthesis' in window)){read.disabled=true;read.textContent='Lectura no disponible en este navegador';return;}
 read.addEventListener('click',()=>{if(speechSynthesis.speaking){speechSynthesis.cancel();read.textContent='Leer contenido en voz alta';return;}const content=(document.querySelector('main')||document.querySelector('#page-content'));if(!content)return;const utterance=new SpeechSynthesisUtterance(content.innerText.slice(0,12000));utterance.lang='es-PE';utterance.onend=utterance.onerror=()=>{read.textContent='Leer contenido en voz alta';};speechSynthesis.speak(utterance);read.textContent='Detener lectura';});
})();