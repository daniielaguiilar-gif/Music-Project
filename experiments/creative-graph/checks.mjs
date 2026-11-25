import { CreativeGraph } from './creative-graph.mjs';

function copy(value){return JSON.parse(JSON.stringify(value))}

function runChecks(){
  const checks=[];
  function check(name,test){test();checks.push(name)}
  function eq(a,b){if(JSON.stringify(a)!==JSON.stringify(b))throw new Error("expected "+JSON.stringify(b)+" got "+JSON.stringify(a))}
  function rejects(f){let threw=false;try{f()}catch{threw=true}if(!threw)throw new Error("expected rejection")}
  const g=new CreativeGraph();
  check("distinct identities can share a blob token",()=>{
    g.addAsset({id:"guitar",label:"First take"});g.addAsset({id:"duplicate",label:"Different context"});
    g.addRevision({id:"r0",assetId:"guitar",blobId:"fixture-a",operation:{type:"import"}});
    g.addRevision({id:"d0",assetId:"duplicate",blobId:"fixture-a",operation:{type:"import"}});
    eq(g.revision("r0").blobId,g.revision("d0").blobId);eq(g.snapshot().assets.length,2);
  });
  check("non-destructive branch and pinned reuse",()=>{
    g.addBranch({id:"dry",assetId:"guitar",head:"r0"});g.addBranch({id:"wet",assetId:"guitar",head:"r0"});
    g.addProject({id:"p1",label:"Sketch"});g.addProject({id:"p2",label:"New song"});
    g.place({id:"p1-r0",projectId:"p1",revisionId:"r0"});g.place({id:"p2-r0",projectId:"p2",revisionId:"r0"});
    g.addRevision({id:"r1",assetId:"guitar",parents:["r0"],operation:{type:"crop",start:10,end:40}});
    g.advanceBranch("wet","r0","r1");eq(g.branch("dry").head,"r0");eq(g.projectPlacements("p2")[0].revisionId,"r0");eq(g.revision("r0").blobId,"fixture-a");
  });
  check("multiple-parent layers remain individually traceable",()=>{
    g.addAsset({id:"blend",label:"Layered sound"});
    const operation={type:"blend",layers:[{revisionId:"r1",locked:true,gain:0.5},{revisionId:"d0",locked:false,gain:0.3}]};
    g.addRevision({id:"b0",assetId:"blend",parents:["r1","d0"],operation});
    operation.layers[0].gain=0;
    eq(g.revision("b0").operation.layers[0].gain,0.5);eq(g.ancestors("b0").sort(),["d0","r0","r1"]);
    eq(g.uses("r0").placements.length,2);
  });
  check("invalid references and stale heads do not mutate catalog",()=>{
    const before=g.snapshot();
    rejects(()=>g.addRevision({id:"bad",assetId:"guitar",parents:["missing"],operation:{type:"crop"}}));
    rejects(()=>g.place({id:"bad",projectId:"p1",revisionId:"missing"}));
    rejects(()=>g.advanceBranch("wet","r0","r1"));
    rejects(()=>g.addBranch({id:"bad",assetId:"guitar",head:"b0"}));
    rejects(()=>g.advanceBranch("dry","r0","b0"));
    rejects(()=>g.addAsset({id:"guitar",label:"overwrite"}));
    eq(g.snapshot(),before);
  });
  check("JSON snapshot reconstruction retains graph and pinned references",()=>{
    const original=g.snapshot(),reopened=new CreativeGraph(JSON.parse(JSON.stringify(original)));
    eq(reopened.snapshot(),original);eq(reopened.ancestors("b0").sort(),["d0","r0","r1"]);
    const mutable=reopened.revision("r0");mutable.blobId="changed";eq(reopened.revision("r0").blobId,"fixture-a");
    const broken=copy(original);broken.placements[0].revisionId="missing";rejects(()=>new CreativeGraph(broken));
    rejects(()=>new CreativeGraph({...original,version:2}));
  });
  return checks;
}

for (const name of runChecks()) console.log('PASS '+name);
