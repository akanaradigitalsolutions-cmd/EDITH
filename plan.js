// No automatic cloud questions. Only a reviewed button click sends the editable text.
const planText=$('#planText'),planState=$('#planState'),planReply=$('#planReply');
const planAccount=$('#accountPlan'),planModel=$('#modelPlan'),planSend=$('#planSend');
let planBusy=false,waitingLogin=false,planCount=0,planTokens=0,planResult='';
function suggestHelp(question,answer,needsHelp=false){
 const hard=/strateg(y|i)|revenue|forecast|profitab|attribution|pendapatan|proyeksi|complex|kompleks|roas|optim(is|iz)|analys(is|e)|analisis/i.test(question);
 const unsure=needsHelp||/not sure|cannot |can't |don't know|insufficient|unable to|need more|tidak (tahu|yakin|bisa|cukup)|kurang informasi/i.test(answer);
 return unsure?'Local answer may be incomplete.':hard?'Consider a second opinion.':'';
}
function offerPlan(question,answer,failed,entry,needsHelp=false){
 const reason=failed?'Local answer unavailable.':suggestHelp(question,answer,needsHelp);
 function stage(){
  if(planBusy)return;
  if(planText.value.trim()&&planText.value.trim()!==question&&!confirm('Replace the question in the ChatGPT editor?'))return;
  planText.value=question;
  $('#planReason').textContent='Review this question. Local notes and the previous reply are excluded.';
  $('#planBox').open=true;
  $('#planBox').scrollIntoView({block:'nearest'});
 }
 if(entry){
  const button=document.createElement('button');
  button.textContent='Ask ChatGPT for help';button.onclick=stage;entry.append(button);
 }
 if(!$('#suggestPlan').checked||!reason||planBusy)return;
 if(planText.value.trim()&&planText.value.trim()!==question){
  msg('ChatGPT help available. Your current draft is unchanged.');return;
 }
 stage();
 $('#planReason').textContent=reason+' Review before sending.';
}
function planLock(busy){
 planBusy=busy;
 for(const n of document.querySelectorAll('#planBox button,#planBox select,#planText'))n.disabled=busy;
 $('#cancelLogin').hidden=!waitingLogin;$('#cancelLogin').disabled=false;
 planSend.disabled=busy||!planAccount.value||!planModel.value;
}
async function runPlan(fn){
 if(planBusy)return;
 planLock(true);
 try{await fn()}catch(e){waitingLogin=false;planState.textContent=e.message||'Check the connection before retrying.'}
 finally{planLock(waitingLogin)}
}
async function planModels(){
 planModel.replaceChildren();
 const client=planAccount.value;
 if(!client||planAccount.selectedOptions[0].dataset.connected!=='true')return;
 planState.textContent='Checking models for this account…';
 const {models}=await localCall({action:'planModels',client});
 for(const [slug,name] of Object.entries(models))planModel.add(new Option(name,slug));
 planState.textContent=planModel.value?'Connected · ChatGPT plan · Approval required':'No eligible models. Check plan access.';
}
async function planStatus(){
 const data=await localCall({action:'planStatus'});
 waitingLogin=!!data.pending;
 if(waitingLogin){
  planState.textContent='Finish signing in and reviewing permissions in your browser.';
  setTimeout(()=>{planBusy=false;runPlan(planStatus)},1500);
  return;
 }
 planAccount.replaceChildren(new Option('Choose saved account',''));
 planModel.replaceChildren();
 for(const a of data.accounts){
  const opt=new Option(a.label+(a.connected?'':' · Signed out'),a.id);
  opt.dataset.connected=String(a.connected);planAccount.add(opt);
 }
 planAccount.value=data.active;
 $('#planAccounts').hidden=!data.accounts.length;
 $('#planLogin').textContent=data.accounts.length?'Add ChatGPT account':'Continue with ChatGPT';
 $('#planLogout').hidden=!data.active;
 planState.textContent=data.message||'Local mode · No question sent.';
 if(data.welcome&&!$('#planWelcome').open)$('#planWelcome').showModal();
 await planModels();
 if(data.message&&data.active&&!data.message.startsWith('ChatGPT connected'))planState.textContent=data.message;
}
$('#planGotIt').onclick=()=>$('#planWelcome').close();
$('#planWelcome').onclose=()=>localCall({action:'planWelcome'}).catch(()=>{});
function beginLogin(client){
 stopAudio();
 runPlan(async()=>{
  planState.textContent='Starting sign-in…';
  await localCall({action:'planLogin',client});
  await planStatus();
 });
}
$('#planLogin').onclick=()=>beginLogin('');
$('#planReconnect').onclick=()=>beginLogin(planAccount.value);
$('#cancelLogin').onclick=()=>localCall({action:'planCancel'}).catch(()=>{});
$('#usagePlan').onclick=()=>localCall({action:'planUsage'}).catch(()=>{planState.textContent='Open ChatGPT Settings → Usage.'});
$('#reloadPlan').onclick=()=>runPlan(planModels);
planAccount.onchange=()=>runPlan(async()=>{
 planModel.replaceChildren();
 if(planAccount.value)await localCall({action:'planSelect',client:planAccount.value});
 await planStatus();
});
$('#planLogout').onclick=()=>runPlan(async()=>{
 planModel.replaceChildren();
 await localCall({action:'planLogout',client:planAccount.value});
 await planStatus();
});
function clearPlan(){
 planResult=planReply.textContent=planText.value=$('#planReason').textContent='';
 $('#planNote').hidden=true;
}
$('#planClear').onclick=clearPlan;
planSend.onclick=async()=>{
 const question=planText.value.trim(),client=planAccount.value,model=planModel.value;
 if(!question||!client||!model||planBusy)return;
 stopAudio();
 const label=planAccount.selectedOptions[0].text+' · '+planModel.selectedOptions[0].text;
 if(!confirm('Send this text to ChatGPT using your plan or available credits?\n'+label+'\n\n'+question))return;
 await runPlan(async()=>{
  planState.textContent='Using ChatGPT plan · '+label;
  planResult=planReply.textContent='';$('#planNote').hidden=true;
  const result=await localCall({action:'planAsk',client,model,question,confirmed:true});
  planCount++;planTokens+=Number(result.tokens)||0;
  planState.textContent='This window · '+planCount+' completed · '+planTokens+' reported tokens · See Manage usage for limits';
  planReply.textContent=label+'\n\n'+result.answer;
  planResult=question+'\n\n'+result.answer;
  $('#planNote').hidden=false;
 });
};
$('#planNote').onclick=()=>{
 if($('#note').value.trim()){planState.textContent='Save or clear your existing memory draft first.';return}
 $('#group').value='Conversations';
 $('#note').value=planResult.slice(0,4000);
 $('#feedback').textContent=(planResult.length>4000?'Shortened to 4,000 characters. ':'')+'Review before clicking Remember.';
 $('#note').focus();
};
if(server)runPlan(planStatus);
