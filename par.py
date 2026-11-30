#!/usr/bin/env python3
"""Lecteur / extracteur d'archives PARC (Ryu ga Gotoku PS3, big-endian).

  par.py list    <archive.par>
  par.py extract <archive.par> <dossier>
"""
import struct, sys, os

def be(fmt, b, o): return struct.unpack_from('>' + fmt, b, o)

def sllz_decompress(src):
    # SLLZ v1 (Yakuza PS3) : en-tête 16 octets, LZ77 à bits de drapeaux
    magic = src[:4]
    if magic != b'SLLZ':
        raise ValueError('pas du SLLZ')
    endian = src[4]
    version = src[5]
    hsize = struct.unpack_from('>H' if endian else '<H', src, 6)[0]
    fmt = '>' if endian else '<'
    usize, csize = struct.unpack_from(fmt + 'II', src, 8)
    if version != 1:
        raise ValueError('SLLZ version %d non gérée' % version)
    out = bytearray()
    i = hsize
    flags = src[i]; i += 1; bit = 8
    while len(out) < usize:
        is_copy = flags & 0x80
        # le drapeau suivant est rechargé tout de suite, avant les données de l'élément
        flags = (flags << 1) & 0xFF
        bit -= 1
        if bit == 0:
            flags = src[i]; i += 1; bit = 8
        if is_copy:
            v = (src[i] | (src[i + 1] << 8)); i += 2
            dist = (v >> 4) + 1
            length = (v & 0xF) + 3
            for _ in range(length):
                out.append(out[-dist])
        else:
            out.append(src[i]); i += 1
    return bytes(out[:usize])

class Par:
    def __init__(self, data):
        self.data = data
        b = data
        if b[:4] != b'PARC':
            raise ValueError('pas une archive PARC')
        self.nfold, self.foldoff, self.nfile, self.fileoff = be('IIII', b, 0x10)
        names = []
        for k in range(self.nfold + self.nfile):
            raw = b[0x20 + 64 * k: 0x20 + 64 * (k + 1)]
            names.append(raw.split(b'\0')[0].decode('cp932', 'replace'))
        self.folders = []
        for k in range(self.nfold):
            nf, ff, nfi, fi, attr = be('IIIII', b, self.foldoff + 32 * k)
            self.folders.append(dict(name=names[k], nfold=nf, firstfold=ff, nfile=nfi, firstfile=fi, attr=attr))
        self.files = []
        for k in range(self.nfile):
            o = self.fileoff + 32 * k
            comp, usize, csize, off, attr, offhi = be('IIIIII', b, o)
            ts = be('Q', b, o + 24)[0]
            self.files.append(dict(name=names[self.nfold + k], comp=comp, usize=usize, csize=csize,
                                   off=off | (offhi << 32), attr=attr, ts=ts, raw=o))
        # chemins
        self.paths = [None] * self.nfile
        def walk(fi, prefix):
            f = self.folders[fi]
            p = prefix + ('' if fi == 0 else f['name'] + '/')
            for j in range(f['firstfile'], f['firstfile'] + f['nfile']):
                self.paths[j] = p + self.files[j]['name']
            for j in range(f['firstfold'], f['firstfold'] + f['nfold']):
                walk(j, p)
        if self.folders:
            walk(0, '')

    def read(self, k):
        f = self.files[k]
        blob = self.data[f['off']: f['off'] + f['csize']]
        if f['comp'] & 0x80000000:
            return sllz_decompress(blob)
        return blob

def rebuild(par, replace):
    """Reconstruit l'archive. replace : {chemin interne: octets} (stockés non compressés).
    Tout le reste est recopié tel quel, dans le même ordre, aligné sur 0x800."""
    b = par.data
    unknown = set(replace) - set(par.paths)
    if unknown:
        raise KeyError('absent de l\'archive : %s' % ', '.join(sorted(unknown)))
    out = bytearray(b[:par.fileoff + 32 * par.nfile])
    def align(n): return (n + 0x7FF) & ~0x7FF
    pos = align(len(out))
    out.extend(b'\0' * (pos - len(out)))
    order = sorted(range(par.nfile), key=lambda k: par.files[k]['off'])
    end = pos
    for k in order:
        f = par.files[k]
        path = par.paths[k]
        if path in replace:
            blob = replace[path]; comp = 0; usize = len(blob)
        else:
            blob = b[f['off']: f['off'] + f['csize']]; comp = f['comp']; usize = f['usize']
        pos = align(len(out))
        out.extend(b'\0' * (pos - len(out)))
        out.extend(blob)
        end = len(out)
        e = f['raw']
        struct.pack_into('>IIII', out, e, comp, usize, len(blob), pos & 0xFFFFFFFF)
        struct.pack_into('>I', out, e + 20, pos >> 32)
    struct.pack_into('>I', out, 0x0C, end & 0xFFFFFFFF)
    out.extend(b'\0' * (align(len(out)) - len(out)))
    return bytes(out)

def main():
    cmd, path = sys.argv[1], sys.argv[2]
    p = Par(open(path, 'rb').read())
    if cmd == 'list':
        for k, f in enumerate(p.files):
            print('%4d %s %9d %9d  %s' % (k, 'Z' if f['comp'] & 0x80000000 else '-', f['usize'], f['csize'], p.paths[k]))
    elif cmd == 'extract':
        out = sys.argv[3]
        for k in range(p.nfile):
            dst = os.path.join(out, p.paths[k])
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, 'wb').write(p.read(k))
        print('%d fichiers extraits dans %s' % (p.nfile, out))

if __name__ == '__main__':
    main()
