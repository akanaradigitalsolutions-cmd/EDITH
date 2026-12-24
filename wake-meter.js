// Emit 50 ms of mono PCM at a time. Keep no recording on the audio thread.
class Meter extends AudioWorkletProcessor {
 constructor(){
  super();
  this.frame=new Float32Array(800);
  this.pos=0;
 }
 process(inputs){
  const channel=inputs[0]?.[0];
  if(channel)for(const value of channel){
   this.frame[this.pos++]=value;
   if(this.pos===this.frame.length){
    this.port.postMessage(this.frame);
    this.pos=0;
   }
  }
  return true;
 }
}
registerProcessor('wake-meter',Meter);
