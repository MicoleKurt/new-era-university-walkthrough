// node marked.mjs FILE.glb... : how many of the files have the heads of round 5
import fs from 'node:fs';
console.log(process.argv.slice(2).filter(f=>{const b=fs.readFileSync(f),j=JSON.parse(b.subarray(20,20+b.readUInt32LE(12)));return j.meshes.some(m=>m.extras?.r5)}).length);
