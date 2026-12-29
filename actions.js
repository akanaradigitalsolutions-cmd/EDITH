const actionChoice=$('#actionChoice'),actionStatus=$('#actionStatus');
let catalog,activeRef='',inFlight=false;
async function actionCall(body){
 const result=await (await vaultRequest('actions',JSON.stringify(body))).json();
 if(result.error)throw Error(result.error);
 return result;
}
function pickAction(key){
 actionChoice.value=key;
 $('#profileBox').hidden=!catalog?.browserKeys.includes(key);
 $('#rateFields').hidden=key!=='rates';
 $('#demoFields').hidden=key!=='demo';
}
async function prepareAction(key){
 if(inFlight||activeRef)return;
 stopAudio();
 pickAction(key);
 const params={};
 if(!$('#profileBox').hidden)params.profile=$('#profile').value;
 if(key==='rates'){
  for(const node of document.querySelectorAll('#rateFields input:not([type=file]),#rateFields select')){
   if(!node.reportValidity())return;
   params[node.id]=node.type==='number'?node.valueAsNumber:node.value;
  }
 }
 if(key==='demo'){
  for(const node of document.querySelectorAll('#demoFields input')){
   if(!node.reportValidity())return;
   params[node.name]=node.valueAsNumber;
  }
 }
 inFlight=true;
 try{
  const plan=await actionCall({action:'preview',key,params});
  activeRef=plan.ref;
  $('#actionTitle').textContent=plan.title;
  $('#actionDetail').textContent=plan.detail;
  $('#actionDialog').showModal();
  $('#decline').focus();
 }catch(e){msg(e.message);actionStatus.textContent=e.message}
 finally{inFlight=false}
}
async function decide(run){
 if(!activeRef||inFlight)return;
 const ref=activeRef;activeRef='';inFlight=true;
 $('#actionDialog').close();
 actionStatus.textContent=run?'Opening…':'Cancelling…';
 $('#previewAction').disabled=true;
 try{
  const result=await actionCall({action:run?'run':'cancel',ref});
  actionStatus.textContent=result.message;
  msg(result.message);
 }catch(e){actionStatus.textContent=e.message;msg(e.message)}
 finally{
  inFlight=false;$('#previewAction').disabled=false;
  const list=$('#recentActions'),row=document.createElement('li');
  row.textContent=[new Date().toLocaleTimeString(),$('#actionTitle').textContent,$('#actionDetail').textContent,actionStatus.textContent].join(' · ');
  list.prepend(row);
  if(list.children.length>8)list.lastElementChild.remove();
 }
}
$('#actionDialog').oncancel=e=>{e.preventDefault();decide(false)};
$('#decline').onclick=()=>decide(false);
$('#approveAction').onclick=()=>decide(true);
$('#previewAction').onclick=()=>prepareAction(actionChoice.value);
actionChoice.onchange=()=>{
 pickAction(actionChoice.value);
 actionStatus.textContent=actionChoice.value==='demo'?'The promotion demo runs offline in a separate Chrome window.':'Review the destination before launching.';
};
async function openCommand(text){
 if(/\bbooking(?:[. ]com)?\b/i.test(text)&&/\b(harga|prices?|rates?|biaya|tarif)\b/i.test(text)){
  pickAction('rates');
  try{
   const {params}=await actionCall({action:'parseRate',text});
   if(!params)throw Error('Check guest-rate details.');
   for(const [key,value] of Object.entries(params)){
    const node=$('#'+key);
    if(key==='profile'&&value&&![...node.options].some(o=>o.value===value))throw Error('Refresh the profile list.');
    if(key!=='profile'||value)node.value=value;
   }
   await prepareAction('rates');
  }catch(e){msg(e.message);actionStatus.textContent=e.message}
  return true;
 }
 const normalized=text.toLowerCase().trim().replace(/[.!?]+$/,'').replace(/\s+/g,' ');
 const command=normalized.match(/^(?:(?:please|tolong) )?(?:open|launch|buka|bukakan) (.+)$/);
 if(!command)return false;
 let target=command[1];
 const named=target.match(/^(.+?) (?:in |with |di |dengan )?(?:chrome )?(?:profile|profil) (.+)$/);
 if(named){
  const matches=catalog?.profiles.filter(n=>n.toLowerCase()===named[2]);
  if(matches?.length!==1||!catalog.browserKeys.includes(catalog.aliases[named[1]])){
   msg('Check the shortcut and Chrome profile in Mac controls.');return true;
  }
  target=named[1];
  $('#profile').value=matches[0];
 }
 if(!catalog||!Object.hasOwn(catalog.aliases,target)){
  msg('No matching shortcut. Select a destination under Mac controls.');
  return true;
 }
 const key=catalog.aliases[target];
 if(field.value.trim()===text)field.value='';
 await prepareAction(key);
 return true;
}
if(server)actionCall({action:'catalog'}).then(data=>{
 catalog=data;
 for(const name of data.profiles)$('#profile').add(new Option(name,name));
 for(const [k,name] of Object.entries(data.options))actionChoice.add(new Option(name,k));
 pickAction('demo');
 $('#previewAction').disabled=false;
}).catch(()=>actionStatus.textContent='Restart EDITH from the latest launcher.');

$('#rateImage').onchange=async e=>{
 const file=e.target.files[0],out=$('#scanResult');
 if(!file)return;
 if(file.size>8000000){out.textContent='Crop the rate image below 8 MB.';return}
 out.textContent='Reading locally…';
 try{
  const {prices}=await (await vaultRequest('rate-image',file)).json();
  out.textContent=prices.length?'Visible amounts, unverified · '+prices.join(' / '):'No IDR amount found. Try a clearer crop.';
 }catch{out.textContent='Could not scan. Check the Mac Swift installation and the image.'}
 finally{e.target.value=''}
};

let managing=false;
async function profilesPanel(body={action:'inspectProfiles'}){
 if(managing||!catalog)return;
 managing=true;
 const status=$('#profileStatus'), picker=$('#detected'), select=$('#profile');
 try{
  const data=await actionCall(body);
  const previous=select.value;
  catalog.profiles=data.profiles;
  select.replaceChildren(new Option('Let Chrome choose',''));
  for(const name of data.profiles)select.add(new Option(name,name));
  if(data.profiles.includes(previous))select.value=previous;
  if(body.action==='addProfile'){select.value=body.name;$('#businessName').value=''}
  picker.replaceChildren(new Option('Select Chrome profile',''));
  for(const [directory,name] of Object.entries(data.choices)){
   const option=new Option(name===directory?directory:name+' · '+directory,directory);
   option.dataset.display=name;picker.add(option);
  }
  picker.add(new Option('Enter folder from chrome://version…','manual'));
  $('#folderID').hidden=true;
  $('#links').replaceChildren();
  for(const [name,directory] of Object.entries(data.links)){
   const row=document.createElement('div'),remove=document.createElement('button');
   row.textContent=name+' → '+directory+(data.profiles.includes(name)?'':' (missing)');
   remove.textContent='Unlink';
   remove.onclick=()=>{if(confirm('Remove the EDITH link for '+name+'? Chrome stays unchanged.'))profilesPanel({action:'removeProfile',name,directory})};
   row.append(remove);$('#links').append(row);
  }
  status.textContent=(picker.options.length-2)+' profiles found · '+data.profiles.length+' active links';
 }catch(e){status.textContent=e.message}
 finally{managing=false}
}
$('#business').ontoggle=()=>{if($('#business').open)profilesPanel()};
$('#scanProfiles').onclick=()=>profilesPanel();
$('#detected').onchange=()=>$('#folderID').hidden=$('#detected').value!=='manual';
$('#linkProfile').onclick=()=>{
 const picker=$('#detected'),name=$('#businessName').value.trim();
 if(!name||!picker.value){$('#profileStatus').textContent='Choose a profile and enter a business name.';return}
 const option=picker.selectedOptions[0],manual=picker.value==='manual';
 const directory=manual?$('#folderID').value.trim():picker.value;
 if(manual&&!/^(Default|Profile [0-9]+)$/.test(directory)){$('#profileStatus').textContent='Enter Default or Profile followed by a space and number.';return}
 if(confirm('Link '+name+' to '+(manual?directory:option.text)+' on this Mac?'))profilesPanel({action:'addProfile',name,directory,manual,display:option.dataset.display});
};

const bridge=window.webkit?.messageHandlers?.learning;
const watch=$('#watch'),draft=$('#skillDraft'),taskName=$('#taskName'),learnStatus=$('#learnStatus');
let watching=false,steps=[],previousLabels=[];
if(bridge)$('#learn').hidden=false;
watch.onclick=()=>{
 if(watching){bridge.postMessage('stop');return}
 if(!taskName.value.trim()){taskName.focus();learnStatus.textContent='Enter a task name first.';return}
 stopAudio();
 steps=[];previousLabels=[];
 bridge.postMessage('start');
};
function learningUpdate(state,labels){
 watching=['watching','choosing'].includes(state);
 $('#learn').classList.toggle('active',watching);
 taskName.disabled=watching;
 watch.textContent=watching?'Stop learning':'Choose window';
 if(watching){
  const added=labels.filter(label=>!previousLabels.includes(label));
  previousLabels=labels;
  if(added.length&&steps.length<35)steps.push(added.join(' · '));
  learnStatus.textContent=state==='choosing'?'Select one work window…':'● Learning · '+steps.length+' observations · '+(steps.at(-1)||'Waiting for familiar terms');
  return;
 }
 if(state==='cancelled'){learnStatus.textContent='Off · Selection cancelled.';return}
 learnStatus.textContent=({timeout:'Time limit reached.',error:'Capture ended. Check screen sharing permissions.'}[state]||'Stopped.')+
  (steps.length?' Review inferred topics and add the actual steps.':' No topics detected. Add steps manually or discard.');
 draft.value=[taskName.value.trim(),'Observed topics in order (verify manually)',...steps.map((s,i)=>(i+1)+'. '+s)].join('\n');
 $('#reviewSkill').hidden=false;watch.disabled=true;
}
function resetSkill(text){
 steps=[];previousLabels=[];draft.value='';taskName.value='';
 $('#reviewSkill').hidden=true;watch.disabled=false;learnStatus.textContent=text;
}
$('#dropSkill').onclick=()=>resetSkill('Discarded · nothing saved.');
$('#keepSkill').onclick=async()=>{
 const text=draft.value.trim();
 if(!text||text.length>4000){learnStatus.textContent='Enter 1–4000 characters.';return}
 $('#keepSkill').disabled=$('#dropSkill').disabled=draft.disabled=true;
 try{
  await vaultRequest('jobs',JSON.stringify({action:'remember',id:'Skills',text}));
  resetSkill('Saved to Obsidian · Skills');sync();
 }catch{learnStatus.textContent='Save failed. Check the vault and try again.'}
 finally{$('#keepSkill').disabled=$('#dropSkill').disabled=draft.disabled=false}
};

// Interpret selected Skills only. A draft stays in this window until explicitly saved.
const sourceList=$('#sources08'),procedureStatus=$('#procedureStatus');
const procedureBody=$('#procedureBody'),procedureName=$('#procedureName');
let procedureSources=[],draftBusy=false;
function selectedSkills(){
 return [...sourceList.querySelectorAll('input:checked')].map(box=>box.value);
}
function refreshProcedures(){
 if(draftBusy)return;
 const previous=selectedSkills();
 const skills=memories.filter(n=>n.group==='Skills').sort((a,b)=>
  Number(b.text.includes('Observed topics in order'))-Number(a.text.includes('Observed topics in order')));
 sourceList.replaceChildren();
 if(!skills.length)sourceList.textContent='Save a learning session to Skills first.';
 for(const skill of skills){
  const label=document.createElement('label'),box=document.createElement('input'),preview=document.createElement('pre');
  box.type='checkbox';box.value=skill.name;box.checked=previous.includes(skill.name);
  preview.textContent=skill.text;preview.hidden=!box.checked;
  box.onchange=()=>{preview.hidden=!box.checked};
  label.append(box,' '+skill.name,preview);sourceList.append(label);
 }
}
refreshProcedures();
function busyDraft(value){
 draftBusy=value;
 for(const control of document.querySelectorAll('#procedure input,#procedure button,#procedure textarea,#procedure select'))control.disabled=value;
}
function formattedProcedure(){
 return ['# '+procedureName.value.trim(),procedureBody.value.trim(),'## Sources',
  ...procedureSources.map((name,i)=>(i+1)+'. Skills/'+name)].join('\n\n');
}
function showProcedureSize(){
 const length=formattedProcedure().length;
 $('#procedureSize').textContent=length+' / 4000 characters including sources · '+procedureSources.join(' · ');
 $('#saveProcedure').disabled=length>4000||!procedureBody.value.trim()||!procedureName.value.trim();
}
procedureBody.oninput=procedureName.oninput=showProcedureSize;
$('#interpret').onclick=async()=>{
 const sources=selectedSkills(),model=$('#model').value;
 if(!sources.length||sources.length>4){procedureStatus.textContent='Select 1–4 saved skills.';return}
 if(!model){procedureStatus.textContent='Reconnect LM Studio and select a local model.';return}
 if(procedureSources.length&&!confirm('Replace the current draft if a new one is ready?'))return;
 busyDraft(true);
 procedureStatus.textContent='Drafting locally with '+model+'…';
 try{
  const result=await localCall({action:'interpret',sources,model,language:$('#procedureLanguage').value,correction:$('#correction').value.trim()});
  procedureSources=result.sources;
  procedureName.value='SOP · '+sources[0].replace(/ - [0-9a-f]{10}$/,'');
  procedureBody.value=result.answer;
  $('#procedureReview').hidden=false;
  procedureStatus.textContent='Draft only · Nothing saved or executed.';
  $('#procedureReview').scrollIntoView({block:'nearest'});
 }catch(e){procedureStatus.textContent=e.message||'Check LM Studio and try again.'}
 finally{busyDraft(false);showProcedureSize();refreshProcedures()}
};
function clearProcedure(message){
 procedureBody.value=procedureName.value=$('#correction').value='';
 procedureSources=[];$('#procedureReview').hidden=true;
 procedureStatus.textContent=message;
}
$('#discardProcedure').onclick=()=>clearProcedure('Draft discarded. Original notes unchanged.');
$('#saveProcedure').onclick=async()=>{
 busyDraft(true);
 try{
  await vaultRequest('jobs',JSON.stringify({action:'remember',id:'Skills',text:formattedProcedure()}));
  clearProcedure('New Skill saved. Original notes unchanged.');sync();
 }catch{procedureStatus.textContent='Save failed. Your draft is still here.'}
 finally{busyDraft(false);showProcedureSize();refreshProcedures()}
};

const desktopBridge=window.webkit?.messageHandlers?.desktop;
const scope09=$('#scope09'),mode09=$('#mode09'),text09=$('#text09');
let desktopBusy=false;
if(desktopBridge)$('#desktop').hidden=false;
function desktopStatus(message,busy){
 desktopBusy=busy;
 $('#result09').textContent=message;
 for(const node of [scope09,mode09,text09,$('#start09'),$('#settings09'),$('#calc09')])node.disabled=busy;
 $('#stop09').disabled=!busy;
 watch.disabled=busy||!$('#reviewSkill').hidden;
 if(!busy){text09.value='';scope09.value='practice';scope09.onchange()}
}
scope09.onchange=()=>{
 const live=scope09.value==='live';
 $('#desktop').classList.toggle('live',live);
 $('#settings09').hidden=$('#calc09').hidden=!live;
 $('#start09').textContent=live?'Start 7s timer':'Preview practice';
 $('#help09').textContent=live?'After starting, switch to the correct account and hover over a labelled control for 7 seconds. Verify the preview. Live actions can change data immediately.':'Try the sample campaign window. No permissions needed.';
};
mode09.onchange=()=>{text09.hidden=mode09.value!=='fill'};
$('#settings09').onclick=()=>desktopBridge.postMessage({mode:'settings'});
$('#stop09').onclick=()=>desktopBridge.postMessage({mode:'cancel'});
$('#start09').onclick=()=>{
 if(watching||desktopBusy){$('#result09').textContent='Stop learning or cancel the current action first.';return}
 if(mode09.value==='fill'&&!text09.value.trim()){text09.focus();return}
 stopAudio();
 desktopBridge.postMessage({mode:mode09.value,scope:scope09.value,text:mode09.value==='fill'?text09.value:''});
};

$('#calc09').onclick=()=>{
 if(watching||desktopBusy)return;
 stopAudio();
 desktopBridge.postMessage({mode:'calculator8'});
};
