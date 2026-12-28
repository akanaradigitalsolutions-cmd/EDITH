const actionChoice=$('#actionChoice'),actionStatus=$('#actionStatus');
let catalog,activeRef='',inFlight=false;
async function actionCall(body){
 const result=await (await vaultRequest('actions',JSON.stringify(body))).json();
 if(result.error)throw Error(result.error);
 return result;
}
function pickAction(key){
 actionChoice.value=key;
 $('#demoFields').hidden=key!=='demo';
}
async function prepareAction(key){
 if(inFlight||activeRef)return;
 stopAudio();
 pickAction(key);
 const params={};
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
 }catch(e){actionStatus.textContent=e.message}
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
 finally{inFlight=false;$('#previewAction').disabled=false}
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
 const normalized=text.toLowerCase().trim().replace(/[.!?]+$/,'').replace(/\s+/g,' ');
 const command=normalized.match(/^(?:(?:please|tolong) )?(?:open|launch|buka|bukakan) (.+)$/);
 if(!command)return false;
 const target=command[1];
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
 for(const [k,name] of Object.entries(data.options))actionChoice.add(new Option(name,k));
 pickAction('demo');
 $('#previewAction').disabled=false;
}).catch(()=>actionStatus.textContent='Restart EDITH from the latest launcher.');
