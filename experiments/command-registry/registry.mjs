// Exploratory platform-neutral dispatch contract; not production input handling.
export function createRegistry(definitions,bindings){
  const actions=new Map();
  for(const d of definitions){
    if(typeof d.id!=="string"||!d.id||actions.has(d.id)||typeof d.run!=="function")throw new Error("Invalid or duplicate action");
    actions.set(d.id,d);
  }
  const keyOf=b=>JSON.stringify([b.source,b.control,b.scope]);
  const maps=new Map();
  for(const b of bindings){
    if(!actions.has(b.action)||!["keyboard","hardware","touch"].includes(b.source)||typeof b.control!=="string"||!b.control||typeof b.scope!=="string"||!b.scope)throw new Error("Invalid binding");
    if(maps.has(keyOf(b)))throw new Error("Conflicting binding");
    maps.set(keyOf(b),b.action);
  }
  function invoke(id,context={}){
    const d=actions.get(id);
    if(!d)return {status:"unknown-action"};
    if(d.requires&& !d.requires(context))return {status:"unavailable",action:id};
    return {status:"executed",action:id,value:d.run(context)};
  }
  function dispatch(input,context={}){
    if(!["keyboard","hardware","touch"].includes(input.source))return {status:"unsupported-source"};
    if(input.source==="keyboard"&&(context.textEntry||context.musicalKeyboard||input.repeat))return {status:"ignored-input"};
    const scopes=[...new Set([...(context.scopes||[]),"global"])];
    for(const scope of scopes){
      const id=maps.get(keyOf({...input,scope}));
      if(id)return invoke(id,context);
    }
    return {status:"unmapped"};
  }
  return {invoke,dispatch};
}
