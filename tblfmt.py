#!/usr/bin/env python3
"""Tableaux « 20070319 » (Ryu ga Gotoku Kenzan!) : en-tête 16 o, colonnes de 64 o
(nom 48 o, u32 type, u32 nombre, u32 taille, u32 0), puis les blocs de données bout à bout.
type 0 'string'     : nombre chaînes terminées par NUL (+ bourrage)
type 1 'string_tbl' : nombre chaînes terminées par NUL, puis un index d'un octet par ligne
"""
import struct

class Tbl:
    def __init__(self, d):
        assert d[:4] == b'\x20\x07\x03\x19'
        self.d = d
        self.ncol, self.nrow = struct.unpack_from('>II', d, 4)
        self.cols = []
        pos, data = 0x10, 0x10 + 64 * self.ncol
        for c in range(self.ncol):
            raw = d[pos:pos + 48]
            name = raw.split(b'\0')[0]
            t, cnt, sz, z = struct.unpack_from('>IIII', d, pos + 48)
            blob = d[data:data + sz]
            col = dict(name=name, type=t, count=cnt, size=sz, desc=pos, blob=blob)
            if t in (0, 1) and sz:
                strs, i = [], 0
                for k in range(cnt):
                    j = blob.index(b'\0', i); strs.append(blob[i:j]); i = j + 1
                col['strs'] = strs
                col['rest'] = blob[i:]
            self.cols.append(col)
            pos += 64; data += sz

    def build(self, changes):
        """changes : {(colonne, index): octets}"""
        out = bytearray(self.d[:0x10 + 64 * self.ncol])
        for c, col in enumerate(self.cols):
            blob = col['blob']
            if 'strs' in col and any(cc == c for cc, _ in changes):
                strs = [changes.get((c, k), s) for k, s in enumerate(col['strs'])]
                body = b''.join(s + b'\0' for s in strs)
                if col['type'] == 1:
                    blob = body + col['rest']
                else:
                    # garder le bourrage d'origine si la place suffit
                    pad = col['size'] - len(body)
                    blob = body + b'\0' * max(0, pad)
                struct.pack_into('>I', out, col['desc'] + 56, len(blob))
            out += blob
        return bytes(out)
