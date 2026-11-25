import { createRegistry } from './registry.mjs';
function runChecks(createRegistry){
  const assert=(v,msg)=>{if(!v)throw new Error(msg)};
  const results=[];
  function check(name,fn){try{fn();results.push({name,pass:true})}catch(e){results.push({name,pass:false,error:e.message})}}
  const calls=[];
  const definitions=[{id:"transport.record",run:c=>calls.push(["record",c.session])},{id:"journal.record",run:c=>calls.push(["journal",c.session])},{id:"clip.split",requires:c=>!!c.clip,run:c=>calls.push(["split",c.clip])}];
  const bindings=[{source:"keyboard",control:"R",scope:"global",action:"transport.record"},{source:"hardware",control:"pedal:test",scope:"global",action:"transport.record"},{source:"touch",control:"capture",scope:"global",action:"transport.record"},{source:"keyboard",control:"R",scope:"journal",action:"journal.record"},{source:"keyboard",control:"Cmd+T",scope:"global",action:"clip.split"}];
  const registry=createRegistry(definitions,bindings);
  check("menu, keyboard, hardware, touch invoke same action",()=>{calls.length=0;const c={session:"S1"};assert(registry.invoke("transport.record",c).status==="executed","direct");for(const [source,control] of [["keyboard","R"],["hardware","pedal:test"],["touch","capture"]])assert(registry.dispatch({source,control},c).status==="executed",source);assert(JSON.stringify(calls)===JSON.stringify(Array(4).fill(["record","S1"])),"different calls")});
  check("specific scope takes precedence",()=>{calls.length=0;registry.dispatch({source:"keyboard",control:"R"},{scopes:["journal"],session:"S2"});assert(calls[0][0]==="journal","wrong action")});
  check("text entry, musical keyboard and repeat protected",()=>{calls.length=0;for(const c of [{textEntry:true},{musicalKeyboard:true}])assert(registry.dispatch({source:"keyboard",control:"R"},c).status==="ignored-input","not ignored");assert(registry.dispatch({source:"keyboard",control:"R",repeat:true},{}).status==="ignored-input","repeat");assert(calls.length===0,"mutated")});
  check("unavailable action cannot mutate state",()=>{calls.length=0;assert(registry.dispatch({source:"keyboard",control:"Cmd+T"},{}).status==="unavailable","not unavailable");assert(calls.length===0,"mutated");assert(registry.invoke("clip.split",{clip:"C1"}).status==="executed","valid clip")});
  check("conflicting and unknown mappings rejected",()=>{for(const b of [[...bindings,bindings[0]],[{source:"keyboard",control:"X",scope:"global",action:"missing"}]]){let rejected=false;try{createRegistry(definitions,b)}catch(e){rejected=true}assert(rejected,"accepted invalid map")}});
  check("unmapped and unknown inputs are safe",()=>{calls.length=0;assert(registry.dispatch({source:"keyboard",control:"Z"},{}).status==="unmapped","unmapped");assert(registry.invoke("missing").status==="unknown-action","unknown");assert(calls.length===0,"mutated")});
  return results;
}
const results=runChecks(createRegistry);
console.log(JSON.stringify(results,null,2));
if(results.some(r=>!r.pass))process.exitCode=1;
