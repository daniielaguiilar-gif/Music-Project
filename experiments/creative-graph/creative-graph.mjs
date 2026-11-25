function copy(value){return JSON.parse(JSON.stringify(value))}

function requireValid(condition,message){if(!condition)throw new Error(message)}

function key(value){return typeof value==="string"&&value.trim().length>0}

export class CreativeGraph {
  #assets=new Map(); #revisions=new Map(); #branches=new Map(); #projects=new Map(); #placements=new Map();
  constructor(snapshot){
    if(snapshot===undefined)return;
    requireValid(snapshot.version===1,"unsupported snapshot version");
    for(const v of snapshot.assets)this.addAsset(v);
    for(const v of snapshot.revisions)this.addRevision(v);
    for(const v of snapshot.branches)this.addBranch(v);
    for(const v of snapshot.projects)this.addProject(v);
    for(const v of snapshot.placements)this.place(v);
  }
  #insert(map,v){requireValid(v&&key(v.id)&&!map.has(v.id),"invalid or duplicate id");map.set(v.id,copy(v));return copy(v)}
  #existing(map,id){requireValid(map.has(id),"unknown reference: "+id);return map.get(id)}
  addAsset({id,label}){requireValid(key(label),"asset label required");return this.#insert(this.#assets,{id,label})}
  addRevision({id,assetId,parents=[],blobId=null,operation}){
    this.#existing(this.#assets,assetId);
    requireValid(Array.isArray(parents)&&new Set(parents).size===parents.length,"invalid parent list");
    for(const p of parents)this.#existing(this.#revisions,p);
    requireValid(blobId===null||key(blobId),"invalid blob identifier");
    requireValid(operation&&key(operation.type),"operation type required");
    requireValid(parents.length>0||blobId!==null||operation.type==="generate","root requires blob or generator");
    return this.#insert(this.#revisions,{id,assetId,parents,blobId,operation});
  }
  addBranch({id,assetId,head}){
    this.#existing(this.#assets,assetId);
    requireValid(this.#existing(this.#revisions,head).assetId===assetId,"branch head asset mismatch");
    return this.#insert(this.#branches,{id,assetId,head});
  }
  advanceBranch(id,expectedHead,newHead){
    const branch=this.#existing(this.#branches,id),revision=this.#existing(this.#revisions,newHead);
    requireValid(branch.head===expectedHead,"stale branch head");
    requireValid(revision.assetId===branch.assetId&&revision.parents.includes(expectedHead),"branch advance must derive from current head");
    const next={...branch,head:newHead};this.#branches.set(id,next);return copy(next);
  }
  addProject({id,label}){requireValid(key(label),"project label required");return this.#insert(this.#projects,{id,label})}
  place({id,projectId,revisionId}){
    this.#existing(this.#projects,projectId);this.#existing(this.#revisions,revisionId);
    return this.#insert(this.#placements,{id,projectId,revisionId});
  }
  revision(id){return copy(this.#existing(this.#revisions,id))}
  branch(id){return copy(this.#existing(this.#branches,id))}
  projectPlacements(id){this.#existing(this.#projects,id);return copy([...this.#placements.values()].filter(p=>p.projectId===id))}
  ancestors(id){
    this.#existing(this.#revisions,id);const visited=new Set(),pending=[...this.#revisions.get(id).parents];
    while(pending.length){const next=pending.pop();if(visited.has(next))continue;visited.add(next);pending.push(...this.#revisions.get(next).parents)}
    return [...visited];
  }
  uses(id){
    this.#existing(this.#revisions,id);
    return copy({children:[...this.#revisions.values()].filter(v=>v.parents.includes(id)).map(v=>v.id),placements:[...this.#placements.values()].filter(v=>v.revisionId===id)});
  }
  snapshot(){return copy({version:1,assets:[...this.#assets.values()],revisions:[...this.#revisions.values()],branches:[...this.#branches.values()],projects:[...this.#projects.values()],placements:[...this.#placements.values()]})}
}
