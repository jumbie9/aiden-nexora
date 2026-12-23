const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
globalThis.crypto??=crypto.webcrypto;
const root=process.argv[2]||path.resolve(__dirname,"../static"),model=require(path.resolve(root,"vision-mini.js")),m=model.validateManifest(JSON.parse(fs.readFileSync(path.join(root,"vision-mini-v1.json"),"utf8")));
(async()=>{
 assert.equal(m.models.length,4);assert.equal(m.training.samples,1344);
 assert.equal(model.parse("A tree at sunset").time,"dusk");assert.equal(model.parse("A pine forest at night").subject,"forest");assert.equal(model.parse("photorealistic portrait"),null);
 assert.equal(model.request("Generate a neural image of a tree at sunset"),"a tree at sunset");assert.equal(model.request("Generate an image of a tree"),null);
 const hashes=[];
 for(const r of m.models){
  const bytes=fs.readFileSync(path.join(root,r.weight_file));assert.equal(bytes.length,r.bytes);const buf=bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength);
  const t=await model.decode(buf,r),p=model.infer(t,"dusk",142),p2=model.infer(t,"dusk",142),other=model.infer(t,"dusk",143),night=model.infer(t,"night",142);
  assert.deepEqual(p,p2);assert.notDeepEqual(p,other);assert.notDeepEqual(p,night);assert.equal(p.length,96*64*4);
  assert.ok(p.some(v=>v>180));assert.ok(p.some(v=>v<70));
  assert.ok(p.every((v,i)=>i%4!==3||v===255));assert.ok(r.training.held_out_rgb_rmse<r.training.mean_image_baseline_rmse);
  const sha=crypto.createHash("sha256").update(p).digest("hex");
  hashes.push(sha);console.log(r.id,"actual JS pixel hash:",sha);
  if(process.env.VISION_TEST_PPM){const rgb=Buffer.alloc(96*64*3);for(let i=0;i<96*64;i++)for(let j=0;j<3;j++)rgb[i*3+j]=p[i*4+j];fs.writeFileSync(path.join(process.env.VISION_TEST_PPM,r.subject+".ppm"),Buffer.concat([Buffer.from("P6\n96 64\n255\n"),rgb]));}
  const damaged=buf.slice(0);new Uint8Array(damaged)[0]^=1;await assert.rejects(model.decode(damaged,r),/integrity/);
 }
 assert.equal(new Set(hashes).size,4);
 assert.throws(()=>model.validateManifest({...m,models:[...m.models.slice(0,3),{...m.models[3],weight_file:"https://remote.example/model"}]}));
 console.log("PASS: four actual quantized models decoded, inferred, deterministic seeds, distinct scenes, palette controls, SHA-256 corruption rejection.");
})().catch(e=>{console.error(e);process.exitCode=1});
