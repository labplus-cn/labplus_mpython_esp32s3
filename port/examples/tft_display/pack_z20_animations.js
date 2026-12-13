// Pack all 21 numbered .zan files into the dedicated face_anim partition.
// node pack_z20_animations.js <input-dir> <output.bin> [fallback-dir]
const fs = require('fs'), path = require('path');
const [dir, out, fallback] = process.argv.slice(2);
if (!dir || !out) throw Error('expected input directory and output file');
const count = 21, limit = 0x240000;
const head = Buffer.alloc(8 + count * 8);
head.write('ZPK1'); head.writeUInt32LE(count, 4);
const chunks = [head], assets = [];
for (let i = 1; i <= count; i++) {
    const filename = String(i).padStart(2, '0') + '.zan';
    const data = fs.readFileSync(path.join(dir, filename));
    if (data.toString('ascii', 0, 4) !== 'ZAN1') throw Error('invalid animation ' + filename);
    assets.push({i, filename, data});
}
// Place the largest files in the raw partition; the rest can live in VFS.
assets.sort((a, b) => b.data.length - a.data.length);
let offset = head.length, vfsBytes = 0;
for (const {i, filename, data} of assets) {
    if (offset + data.length > limit) {
        if (!fallback) throw Error('animation pack exceeds partition');
        fs.mkdirSync(fallback, {recursive: true});
        fs.writeFileSync(path.join(fallback, filename), data);
        head.writeUInt32LE(0x80000000, 8 + (i - 1) * 8);
        head.writeUInt32LE(data.length, 12 + (i - 1) * 8);
        vfsBytes += data.length;
        console.log('VFS', filename, data.length);
        continue;
    }
    head.writeUInt32LE(offset, 8 + (i - 1) * 8);
    head.writeUInt32LE(data.length, 12 + (i - 1) * 8);
    offset += data.length;
    chunks.push(data);
}
fs.writeFileSync(out, Buffer.concat(chunks));
console.log('animations:', count, 'partition bytes:', offset, 'partition free:', limit - offset, 'VFS bytes:', vfsBytes);
