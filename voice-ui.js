const language=$('select[aria-label="Voice language"]');
const mic=$('#mic'), stopVoice=$('#stopVoice'), sayStatus=t=>$('#voiceStatus').textContent=t;
let voicePreparing=false, generation=0, player=null, recording=null, micStream=null, timer=null;
function releaseMic(){
 clearTimeout(timer);
 if(micStream)micStream.getTracks().forEach(t=>t.stop());
 micStream=null;
}
function stopAudio(keepWake=false){
 if(keepWake!==true)endWake();
 voicePreparing=false;
 generation++;
 if(player){player.pause();URL.revokeObjectURL(player.src);player=null}
 if(recording?.state==='recording')recording.stop();
 recording=null;
 releaseMic();
 listening=false;
 mic.setAttribute('aria-pressed','false');
 $('#headline').textContent='What’s the assignment?';
 stopVoice.disabled=!wakeSession;
 sayStatus('Voice ready');
}
stopVoice.onclick=stopAudio;
window.addEventListener('pagehide',stopAudio);
language.onchange=stopAudio;
$('#speak').onchange=()=>{if(!$('#speak').checked)stopAudio()};
async function readReply(text,lang){
 stopAudio(true);
 voicePreparing=true;
 const id=generation;
 stopVoice.disabled=false;
 sayStatus('Preparing voice…');
 try{
  const audio=await (await vaultRequest('speech',JSON.stringify({text,lang}))).blob();
  if(id!==generation)return;
  voicePreparing=false;
  player=new Audio(URL.createObjectURL(audio));
  player.onended=()=>{if(id===generation)stopAudio(true)};
  await player.play();
  if(id===generation)sayStatus('Speaking · '+(lang==='id-ID'?'Damayanti':'Samantha'));
 }catch{
  if(id===generation){stopAudio(true);sayStatus('Playback unavailable. Try Read aloud on your Mac.')}
 }
}
mic.onclick=async()=>{
 if(recording?.state==='recording'){recording.stop();releaseMic();return}
 if(listening)return;
 if(field.value.trim()&&!confirm('Replace the current input with a voice transcript?'))return;
 stopAudio();
 const id=generation, lang=language.value;
 listening=true;
 stopVoice.disabled=false;
 sayStatus('Waiting for microphone…');
 try{
  const stream=await navigator.mediaDevices.getUserMedia({audio:true});
  if(id!==generation){stream.getTracks().forEach(t=>t.stop());return}
  micStream=stream;
  const r=new MediaRecorder(stream), chunks=[];
  recording=r;
  r.ondataavailable=e=>chunks.push(e.data);
  r.onerror=()=>{if(id===generation){stopAudio();sayStatus('Recording failed. Try again.')}};
  r.onstop=async()=>{
   if(id!==generation)return;
   releaseMic();recording=null;
   mic.setAttribute('aria-pressed','false');
   $('#headline').textContent='Transcribing…';
   sayStatus('Whisper · on this Mac');
   try{
    const result=await (await vaultRequest('listen-'+lang,new Blob(chunks,{type:r.mimeType}))).json();
    if(id!==generation)return;
    stopAudio();
    if(!result.text)return sayStatus('No speech detected. Try again.');
    field.value=result.text.slice(0,500);
    field.focus();
    msg(result.text.length>500?'Transcript shortened to 500 characters. Review before asking.':'Review your words, then press Ask.');
   }catch{if(id===generation){stopAudio();sayStatus('Check the local Whisper setup or try a longer recording.')}}
  };
  r.start();
  mic.setAttribute('aria-pressed','true');
  $('#headline').textContent='Listening…';
  sayStatus('Tap mic to finish · Stop cancels');
  timer=setTimeout(()=>{if(r.state==='recording'){r.stop();releaseMic()}},45000);
 }catch{if(id===generation){stopAudio();sayStatus('Allow microphone access in this tab, or type instead.')}}
};
function formatReply(el,value){
 for(const chunk of value.replace(/^\s*[*-] /gm,'• ').split(/(\*\*[^*\n]+\*\*)/g)){
  if(chunk.startsWith('**')&&chunk.endsWith('**')){
   const bold=document.createElement('strong');bold.textContent=chunk.slice(2,-2);el.append(bold);
  }else el.append(document.createTextNode(chunk))
 }
}
