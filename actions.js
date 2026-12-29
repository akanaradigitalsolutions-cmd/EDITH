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
