"""Lettres accentuées -> codes Shift-JIS libres de la police pleine largeur (zenkaku8182)."""
LETTERS = "àâäçéèêëîïôöùûüÿœæÀÂÄÇÉÈÊËÎÏÔÖÙÛÜŒÆ"
FREE = list(range(0x8240, 0x824F)) + list(range(0x81B0, 0x81B8)) + list(range(0x81C0, 0x81C8)) + \
       list(range(0x81D0, 0x81D5))
CODES = dict(zip(LETTERS, FREE))
CODES.update({'«': 0x8173, '»': 0x8174})

# Lettres en DEMI-LARGEUR (police hankaku, largeur proportionnelle mesurée par le moteur) : cases ASCII
# jamais affichées par le texte français. NE PAS utiliser '|' (0x7C) ni 0x80 : le moteur les traite à part
# (testé : « cœur » perdait son c, « naïve » avait un trou). Prioritaires sur CODES (voir hankaku.py).
HANKAKU = {'é': 0x23, 'à': 0x26, 'è': 0x5B, 'ê': 0x5D, '«': 0x22, '»': 0x3D, 'ç': 0x7E, 'î': 0x2A,
           'â': 0x24, 'û': 0x40, 'ù': 0x5C, 'ô': 0x5F, 'œ': 0x7B, 'Ç': 0x3B, 'É': 0x7F, 'ï': 0x7D,
           'À': 0x60}
