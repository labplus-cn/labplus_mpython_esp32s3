// Convert generated native RGB565 frames into independently compressed 80x60
// tiles. Run: node build_tiles.js (Node's built-in zlib, no dependencies).
const fs = require('fs');
const zlib = require('zlib');
const names = ['happy', 'surprised', 'sleepy', 'crying'];
for (const name of names) {
    const image = fs.readFileSync(name + '.rgb565');
    if (image.length !== 320 * 240 * 2) throw Error('invalid image size');
    const tiles = [];
    for (let ty = 0; ty < 4; ty++) for (let tx = 0; tx < 4; tx++) {
        const raw = Buffer.alloc(80 * 60 * 2);
        let nonzero = false;
        for (let row = 0; row < 60; row++) {
            const start = ((ty * 60 + row) * 320 + tx * 80) * 2;
            image.copy(raw, row * 160, start, start + 160);
        }
        // Quantize near-black background noise to true black, so empty tiles
        // need no storage or screen update. Preserve all brighter detail.
        for (let i = 0; i < raw.length; i += 2) {
            const v = raw.readUInt16LE(i);
            if ((v >> 11) <= 2 && ((v >> 5) & 63) <= 3 && (v & 31) <= 2) {
                raw.writeUInt16LE(0, i);
            }
        }
        for (const byte of raw) if (byte !== 0) { nonzero = true; break; }
        if (nonzero) tiles.push([ty * 4 + tx, zlib.deflateSync(raw, {level: 9, windowBits: 10})]);
    }
    const header = Buffer.from([0x5a, 0x46, 0x54, 0x31, tiles.length]);
    const parts = [header];
    for (const [index, compressed] of tiles) {
        const entry = Buffer.alloc(5);
        entry[0] = index;
        entry.writeUInt32LE(compressed.length, 1);
        parts.push(entry, compressed);
    }
    const result = Buffer.concat(parts);
    fs.writeFileSync(name + '.zft', result);
    console.log(name, tiles.length + ' tiles', image.length + ' -> ' + result.length + ' bytes');
}
