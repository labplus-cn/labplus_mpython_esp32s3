// Losslessly decode the supported APNG source frames into RGB565, then store
// per-frame changed rectangles compressed with zlib. No third-party packages.
// node convert_z20_apng.js <source-directory> <output-directory>
const fs = require('fs'), path = require('path'), zlib = require('zlib');
const [source, output] = process.argv.slice(2);
const quantize = Number(process.env.Z20_QUANTIZE || 0);
const paletteMode = process.env.Z20_PALETTE === '1';
const paletteCount = Number(process.env.Z20_PALETTE_COUNT || 256);
const temporalTolerance = Number(process.env.Z20_TEMPORAL_TOLERANCE || 0);
const dither = process.env.Z20_DITHER === '1';
const blackMask = process.env.Z20_BLACK_MASK === '1';
const windowBits = Number(process.env.Z20_WINDOW || 10);
if (windowBits < 10 || windowBits > 15) throw Error('Z20_WINDOW must be 10..15');
if (paletteMode && ![256, 512].includes(paletteCount)) throw Error('unsupported palette size');
if (![0, 1, 2].includes(quantize)) throw Error('Z20_QUANTIZE must be 0, 1 or 2');
if (!source || !output) throw Error('Expected source and output directories');
fs.mkdirSync(output, {recursive: true});
function paeth(a,b,c) { const p=a+b-c, x=Math.abs(p-a), y=Math.abs(p-b), z=Math.abs(p-c); return x<=y && x<=z?a:y<=z?b:c; }
function decode(data, w, h) {
    const scan = zlib.inflateSync(Buffer.concat(data));
    const stride=w*4, rgba=Buffer.alloc(stride*h);
    if (scan.length !== (stride+1)*h) throw Error('unexpected PNG data size');
    for (let y=0;y<h;y++) {
        const kind=scan[y*(stride+1)];
        for (let x=0;x<stride;x++) {
            const i=y*stride+x, raw=scan[y*(stride+1)+1+x], a=x>=4?rgba[i-4]:0, b=y?rgba[i-stride]:0, c=y&&x>=4?rgba[i-stride-4]:0;
            if (kind>4) throw Error('invalid PNG filter');
            rgba[i]=(raw + (kind===0?0:kind===1?a:kind===2?b:kind===3?Math.floor((a+b)/2):paeth(a,b,c))) & 255;
        }
    }
    let background=null;
    if (blackMask) {
        // Remove only dark pixels connected to an image edge. Enclosed pupils
        // and dark features are retained, rather than globally thresholded.
        background=new Uint8Array(w*h);
        const queue=new Int32Array(w*h); let head=0,tail=0;
        function push(i) {
            if(background[i])return;
            const o=i*4,a=rgba[o+3];
            const peak=Math.max(rgba[o],rgba[o+1],rgba[o+2])*a/255;
            if(peak>96)return;
            background[i]=1;queue[tail++]=i;
        }
        for(let x=0;x<w;x++){push(x);push((h-1)*w+x);}
        for(let y=1;y<h-1;y++){push(y*w);push(y*w+w-1);}
        while(head<tail){const i=queue[head++],x=i%w,y=Math.floor(i/w);
            if(x)push(i-1);if(x+1<w)push(i+1);if(y)push(i-w);if(y+1<h)push(i+w);}
    }
    const pixels=Buffer.alloc(w*h*2);
    for (let i=0;i<w*h;i++) {
        const a=rgba[i*4+3];
        let r=Math.round(rgba[i*4]*a/255), g=Math.round(rgba[i*4+1]*a/255), b=Math.round(rgba[i*4+2]*a/255);
        // Fade out the source's dark navy background and its soft halo.
        // Dark pupil details become black; saturated, bright face features remain.
        const peak=Math.max(r,g,b);
        let mask;
        if (blackMask) {
            if (background[i]) mask=0;
            else {
                const x=i%w,y=Math.floor(i/w);
                const edge=(x>0&&background[i-1])||(x+1<w&&background[i+1])||(y>0&&background[i-w])||(y+1<h&&background[i+w]);
                mask=edge?Math.max(0,Math.min(1,(peak-96)/24)):1;
            }
        } else mask=Math.max(0,Math.min(1,(peak-40)/24));
        r=Math.round(r*mask); g=Math.round(g*mask); b=Math.round(b*mask);
        let v=((r>>3)<<11)|((g>>2)<<5)|(b>>3);
        if (quantize === 1) v &= 0xf7de; // discard one low bit per channel
        if (quantize === 2 && dither) {
            // Ordered 2x2 dither anchored to screen coordinates: stable across
            // frames, reaches both black and full white, and preserves mean tone.
            const x=i%w,y=Math.floor(i/w), threshold=[0,2,3,1][(y%2)*2+(x%2)];
            const qr=Math.min(7,Math.floor(((v>>11)*7*8+(threshold*2+1)*31)/(31*8)));
            const qg=Math.min(15,Math.floor((((v>>5)&63)*15*8+(threshold*2+1)*63)/(63*8)));
            const qb=Math.min(7,Math.floor(((v&31)*7*8+(threshold*2+1)*31)/(31*8)));
            v=(Math.round(qr*31/7)<<11)|(Math.round(qg*63/15)<<5)|Math.round(qb*31/7);
        } else if (quantize === 2) v &= 0xe79c; // discard two low bits per channel
        pixels.writeUInt16LE(v, i*2);
    }
    return pixels;
}
function encodeFrame(pixels, prev, delay) {
    let minX=320,minY=240,maxX=-1,maxY=-1;
    for (let y=0;y<240;y++) for (let x=0;x<320;x++) {
        const i=(y*320+x)*2;
        if (!prev || pixels[i]!==prev[i] || pixels[i+1]!==prev[i+1]) {
            minX=Math.min(x,minX); maxX=Math.max(x,maxX); minY=Math.min(y,minY); maxY=Math.max(y,maxY);
        }
    }
    const h=Buffer.alloc(14); h.writeUInt16LE(delay,8);
    if(maxX<0) return h;
    const width=maxX-minX+1,height=maxY-minY+1, raw=Buffer.alloc(width*height*2);
    for(let row=0;row<height;row++) pixels.copy(raw,row*width*2,((minY+row)*320+minX)*2,((minY+row)*320+minX+width)*2);
    const packed=zlib.deflateSync(raw,{level:9,windowBits});
    h.writeUInt16LE(minX,0); h.writeUInt16LE(minY,2); h.writeUInt16LE(width,4); h.writeUInt16LE(height,6); h.writeUInt32LE(packed.length,10);
    return Buffer.concat([h,packed]);
}
function encodeIndexed(pixels, prev, delay) {
    const bytesPerPixel=paletteCount===512?2:1;
    let x0=320,y0=240,x1=-1,y1=-1;
    for(let y=0;y<240;y++) for(let x=0;x<320;x++) {
        const i=(y*320+x)*bytesPerPixel;
        if(!prev || pixels[i]!==prev[i] || (bytesPerPixel===2 && pixels[i+1]!==prev[i+1])) {x0=Math.min(x0,x);y0=Math.min(y0,y);x1=Math.max(x1,x);y1=Math.max(y1,y);}
    }
    const head=Buffer.alloc(14); head.writeUInt16LE(delay,8);
    if(x1<0) return head;
    const w=x1-x0+1,h=y1-y0+1,raw=Buffer.alloc(w*h*bytesPerPixel);
    for(let y=0;y<h;y++) pixels.copy(raw,y*w*bytesPerPixel,((y0+y)*320+x0)*bytesPerPixel,((y0+y)*320+x0+w)*bytesPerPixel);
    const data=zlib.deflateSync(raw,{level:9,windowBits});
    head.writeUInt16LE(x0,0);head.writeUInt16LE(y0,2);head.writeUInt16LE(w,4);head.writeUInt16LE(h,6);head.writeUInt32LE(data.length,10);
    return Buffer.concat([head,data]);
}
function createPalette(frames) {
    const hist=new Uint32Array(65536);
    for(const {pixels} of frames) for(let i=0;i<pixels.length;i+=2) hist[pixels.readUInt16LE(i)]++;
    const colors=[];
    for(let v=1;v<65536;v++) if(hist[v]) colors.push({v,n:hist[v],r:(v>>11)*255/31,g:((v>>5)&63)*255/63,b:(v&31)*255/31});
    function info(c) {
        let min=[255,255,255],max=[0,0,0],pop=0;
        for(const v of c) {let p=[v.r,v.g,v.b]; for(let j=0;j<3;j++){min[j]=Math.min(min[j],p[j]);max[j]=Math.max(max[j],p[j]);}pop+=v.n;}
        const range=max.map((v,i)=>v-min[i]); let axis=range.indexOf(Math.max(...range));
        return {colors:c,pop,axis,score:range[axis]*Math.sqrt(pop)};
    }
    let boxes=[info(colors)];
    while(boxes.length<paletteCount-1) {
        let best=-1; for(let i=0;i<boxes.length;i++) if(boxes[i].colors.length>1 && (best<0||boxes[i].score>boxes[best].score))best=i;
        if(best<0) break;
        const box=boxes.splice(best,1)[0], key=['r','g','b'][box.axis];
        box.colors.sort((a,b)=>a[key]-b[key]); let n=0,cut=1;
        for(;cut<box.colors.length;cut++){n+=box.colors[cut-1].n;if(n>=box.pop/2)break;}
        cut=Math.min(cut,box.colors.length-1);
        boxes.push(info(box.colors.slice(0,cut)),info(box.colors.slice(cut)));
    }
    const entries=[0];
    for(const box of boxes) { let r=0,g=0,b=0;for(const c of box.colors){r+=c.r*c.n;g+=c.g*c.n;b+=c.b*c.n;}
        entries.push((Math.round(r/box.pop*31/255)<<11)|(Math.round(g/box.pop*63/255)<<5)|Math.round(b/box.pop*31/255)); }
    const table=Buffer.alloc(paletteCount*2), lookup=new Uint16Array(65536);
    entries.forEach((v,i)=>table.writeUInt16LE(v,i*2));
    let paletteError=0,quantError=0,total=0;
    for(const c of colors) {
        let best=0,dist=Infinity;
        for(let i=0;i<entries.length;i++){const v=entries[i],dr=c.r-(v>>11)*255/31,dg=c.g-((v>>5)&63)*255/63,db=c.b-(v&31)*255/31;
            const d=dr*dr+dg*dg+db*db;if(d<dist){dist=d;best=i;}}
        lookup[c.v]=best;paletteError+=dist*c.n;
        const q=c.v&0xe79c,dr=c.r-(q>>11)*255/31,dg=c.g-((q>>5)&63)*255/63,db=c.b-(q&31)*255/31;
        quantError+=(dr*dr+dg*dg+db*db)*c.n;total+=c.n;
    }
    return {table,lookup,paletteError,quantError,total};
}
let total=0;
for(const name of fs.readdirSync(source).filter(n=>n.endsWith('.png')).sort()) {
    const input=fs.readFileSync(path.join(source,name));
    if (input.readUInt32BE(16)!==320 || input.readUInt32BE(20)!==240 || input[24]!==8 || input[25]!==6 || input[28]!==0) throw Error('unsupported PNG: '+name);
    let pos=8, chunks=[], frames=[], prev=null, delay=60, controls=false;
    function finish() { if(!chunks.length)return; const pixels=decode(chunks,320,240); if(paletteMode)frames.push({pixels,delay});else frames.push(encodeFrame(pixels,prev,delay)); prev=pixels; chunks=[]; }
    while(pos<input.length) {
        const size=input.readUInt32BE(pos), kind=input.toString('ascii',pos+4,pos+8), d=pos+8;
        if(kind==='fcTL') {
            finish(); controls=true;
            if(input.readUInt32BE(d+4)!==320 || input.readUInt32BE(d+8)!==240 || input.readUInt32BE(d+12)!==0 || input.readUInt32BE(d+16)!==0 || input[d+24]!==0 || input[d+25]!==0) throw Error('unsupported frame composition: '+name);
            delay=Math.round(1000*input.readUInt16BE(d+20)/(input.readUInt16BE(d+22)||100));
        } else if(kind==='IDAT') chunks.push(input.subarray(d,d+size));
        else if(kind==='fdAT') chunks.push(input.subarray(d+4,d+size));
        pos+=size+12;
    }
    finish(); if(!controls || frames.length!==48) throw Error('unexpected frames: '+name);
    const header=Buffer.alloc(8); header.write(paletteMode?(paletteCount===512?'ZAI2':'ZAI1'):'ZAN1'); header.writeUInt16LE(320,4); header.writeUInt16LE(frames.length,6);
    let result;
    if(paletteMode) {
        const p=createPalette(frames); let last=null; const encoded=[];
        for(const f of frames){const indexed=Buffer.alloc(320*240*(paletteCount===512?2:1)); for(let i=0;i<320*240;i++){let v=p.lookup[f.pixels.readUInt16LE(i*2)];
            if(last && temporalTolerance && paletteCount===256){const old=last[i],a=p.table.readUInt16LE(v*2),b=p.table.readUInt16LE(old*2),dr=((a>>11)-(b>>11))*255/31,dg=(((a>>5)&63)-((b>>5)&63))*255/63,db=((a&31)-(b&31))*255/31;if(dr*dr+dg*dg+db*db<=temporalTolerance*temporalTolerance)v=old;}
            if(paletteCount===512)indexed.writeUInt16LE(v,i*2);else indexed[i]=v;} encoded.push(encodeIndexed(indexed,last,f.delay));last=indexed;}
        result=Buffer.concat([header,p.table,...encoded]);
        console.log('  color RMS palette',Math.sqrt(p.paletteError/(p.total*3)).toFixed(2),'vs previous',Math.sqrt(p.quantError/(p.total*3)).toFixed(2));
    } else result=Buffer.concat([header,...frames]);
    const out=name.slice(0,2)+'.zan';
    fs.writeFileSync(path.join(output,out),result); total+=result.length;
    console.log(name, frames.length+' frames',result.length+' bytes');
}
console.log('TOTAL',total,'bytes');
