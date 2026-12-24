// Wake mode is session-only. No task, note or approval endpoints are used.
const wakeButton=$('#wake'),wakeState=$('#wakeState');
let wakeSession=null;
function endWake(){
 const s=wakeSession;
 wakeSession=null;
 if(s){
  s.stream?.getTracks().forEach(t=>t.stop());
  s.node?.disconnect();
  s.source?.disconnect();
  s.ctx.close().catch(()=>{});
 }
 wakeButton.setAttribute('aria-pressed','false');
 wakeButton.textContent='Enable Hey EDITH';
 wakeState.textContent='Off';
 $('#headline').textContent='What’s the assignment?';
}
function statusWake(text){
 wakeState.textContent=text;
 stopVoice.disabled=false;
}
function toWav(frames){
 const size=frames.length*1600,buffer=new ArrayBuffer(44+size),v=new DataView(buffer);
 const str=(i,s)=>[...s].forEach((ch,j)=>v.setUint8(i+j,ch.charCodeAt(0)));
 const u32=(i,x)=>v.setUint32(i,x,true),u16=(i,x)=>v.setUint16(i,x,true);
 str(0,'RIFF');u32(4,size+36);str(8,'WAVEfmt ');u32(16,16);u16(20,1);u16(22,1);
 u32(24,16000);u32(28,32000);u16(32,2);u16(34,16);str(36,'data');u32(40,size);
 let pos=44;
 for(const frame of frames)for(const x of frame){
  v.setInt16(pos,Math.round(32767*Math.max(-1,Math.min(1,x))),true);pos+=2;
 }
 return buffer;
}
function resetSegment(s){
 s.frames=[];s.loud=0;s.quiet=0;s.active=false;
}
async function recognize(s,frames,follow){
 s.busy=true;
 statusWake(follow?'Transcribing…':'Checking phrase…');
 try{
  const endpoint=(follow?'listen-':'wake-')+language.value;
  const r=await (await vaultRequest(endpoint,toWav(frames))).json();
  if(wakeSession!==s||s.epoch!==generation||document.hidden)return;
  if(!follow&&!r.heard)return;
  const question=(follow?r.text:r.question).trim();
  if(!question){
   s.until=follow?0:performance.now()+9000;
   if(s.until)$('#headline').textContent='Yes? Ask your question.';
   return;
  }
  s.until=0;
  if(field.value.trim()||question.length>500||$('#ask').disabled){
   msg('Voice question skipped. Finish your current input or use a shorter question.');
   return;
  }
  field.value=question;
  statusWake('Asking EDITH…');
  await $('#ask').onclick();
 }catch{
  if(wakeSession===s){stopAudio();msg('Wake mode stopped. Check the local Whisper setup.')}
 }finally{
  s.busy=false;
  if(wakeSession===s)stopVoice.disabled=false;
 }
}
function monitor(s,frame){
 if(wakeSession!==s)return;
 if(s.busy||player||voicePreparing||$('#ask').disabled||field.value.trim()||document.hidden){
  resetSegment(s);
  if(!s.busy){s.until=0;statusWake('Paused')}
  return;
 }
 const time=performance.now();
 if(s.until&&time>s.until&&!s.active)s.until=0;
 if(!s.until&&$('#headline').textContent==='Yes? Ask your question.')$('#headline').textContent='What’s the assignment?';
 let energy=0;
 for(const x of frame)energy+=x*x;
 const rms=Math.sqrt(energy/frame.length);
 const loud=rms>Math.max(.009,Math.min(.055,s.noise*3.2));
 if(!loud&&!s.active)s.noise=.96*s.noise+.04*rms;
 s.frames.push(frame);
 if(loud){s.loud++;s.quiet=0}else s.quiet++;
 if(!s.active){
  if(s.quiet>=3)s.loud=0;
  if(s.frames.length>8)s.frames.shift();
  if(s.loud>=2)s.active=true;
 }
 const state=s.active?'Hearing speech…':s.until?'Listening for question':'Listening for Hey EDITH';
 if(wakeState.textContent!==state)statusWake(state);
 if(s.active&&(s.quiet>=15||s.frames.length>=400)){
  const frames=s.frames,follow=!!s.until,valid=s.loud>=4;
  resetSegment(s);
  if(valid){
   s.epoch=generation;
   recognize(s,frames,follow);
  }
 }
}
wakeButton.onclick=async()=>{
 if(wakeSession){stopAudio();return}
 if(document.hidden||listening||$('#ask').disabled||field.value.trim())return msg('Finish your current input first.');
 if(!$('#model').value)return msg('Connect to LM Studio before enabling Hey EDITH.');
 stopAudio();
 let s;
 try{
  s={ctx:new AudioContext({sampleRate:16000}),noise:.002,until:0,busy:false};
  resetSegment(s);wakeSession=s;
  wakeButton.setAttribute('aria-pressed','true');wakeButton.textContent='Disable Hey EDITH';
  statusWake('Starting microphone…');
  await s.ctx.resume();
  await s.ctx.audioWorklet.addModule('/wake-meter.js');
  if(wakeSession!==s)return;
  const stream=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true,autoGainControl:true}});
  if(wakeSession!==s){stream.getTracks().forEach(t=>t.stop());return}
  s.stream=stream;
  stream.getAudioTracks()[0].onended=()=>{if(wakeSession===s)stopAudio()};
  s.source=s.ctx.createMediaStreamSource(stream);
  s.node=new AudioWorkletNode(s.ctx,'wake-meter');
  s.node.port.onmessage=e=>monitor(s,e.data);
  s.source.connect(s.node);s.node.connect(s.ctx.destination);
  msg('Say “Hey EDITH, what do you know about me?” or wait for “Yes?”');
 }catch{
  if(wakeSession===s){stopAudio();msg('Could not start wake mode. Allow microphone access and try again.')}
 }
};
document.addEventListener('visibilitychange',()=>{if(document.hidden&&wakeSession)stopAudio()});
