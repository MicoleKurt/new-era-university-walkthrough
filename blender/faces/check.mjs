// node check.mjs FILE.glb... : stops when a file already went through shape.mjs
import fs from 'node:fs';
for(const f of process.argv.slice(2)){const b=fs.readFileSync(f),j=JSON.parse(b.subarray(20,20+b.readUInt32LE(12)));if(j.meshes.some(m=>m.extras?.shape)){console.error(f+' already has the new shapes. Start from the file before this step.');process.exit(1)}}
