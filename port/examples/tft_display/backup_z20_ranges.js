// Back up only the ranges touched by the Z20 animation partition migration.
// Run inside an activated ESP-IDF environment: node backup_z20_ranges.js DIR
const fs = require('fs'), path = require('path'), {spawnSync} = require('child_process');
const dir = process.argv[2];
if (!dir || !fs.statSync(dir).isDirectory()) throw Error('backup directory required');
const ranges = [
    {name: 'partition-table.bin', start: 0x8000, size: 0x1000},
    {name: 'original-app-tail.bin', start: 0x4c0000, size: 0x240000},
];
for (const range of ranges) {
    const chunks = [];
    for (let offset = 0; offset < range.size; offset += 0x10000) {
        const start = range.start + offset, size = Math.min(0x10000, range.size - offset);
        const file = path.join(dir, 'chunk-' + start.toString(16) + '.bin');
        let ok = false;
        for (let attempt = 1; attempt <= 3 && !ok; attempt++) {
            const args = ['--chip','esp32s3','--port','/dev/ttyACM0','--baud','921600',
                'read_flash', '0x' + start.toString(16), '0x' + size.toString(16), file];
            const r = spawnSync('esptool.py', args, {timeout: 20000, stdio: 'pipe'});
            ok = r.status === 0 && fs.existsSync(file) && fs.statSync(file).size === size;
            if (!ok) console.error('retry', range.name, 'offset', offset, 'attempt', attempt);
        }
        if (!ok) throw Error('failed to back up ' + range.name + ' at ' + start.toString(16));
        chunks.push(fs.readFileSync(file));
        console.log(range.name, offset + size, '/', range.size);
    }
    fs.writeFileSync(path.join(dir, range.name), Buffer.concat(chunks), {flag: 'wx'});
}
console.log('Affected ranges backed up; original chunk files retained.');
