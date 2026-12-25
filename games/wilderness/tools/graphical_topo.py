#!/usr/bin/env python3
"""Draw the complete journey terrain as a native Apple II HGR topo sheet.

Contours interpolate the resident grid (400 ft intervals), north is up.
The image belongs to each disk's map, including alternate-map test disks.
No original copyrighted TOPO image is used.
"""

WIDTH, HEIGHT = 112, 84
# Two adjacent HGR pixels per stroke keep the letters white on a colour TV.
GLYPHS = {'C': ('0111', '1000', '1000', '1000', '1000', '1000', '0111'),
          'H': ('1001', '1001', '1001', '1111', '1001', '1001', '1001'),
          'R': ('1110', '1001', '1001', '1110', '1010', '1001', '1001'),
          'N': ('10001', '11001', '11001', '10101', '10011', '10011', '10001')}


def label_position(x, y, occupied, water):
    """Keep the ink clear of other marks and cover as little water as possible."""
    for distance in (0, 10, 20):
        options = []
        for dx, dy in ((1, 0), (-1, 0), (0, -1), (0, 1),
                       (1, -1), (-1, -1), (1, 1), (-1, 1)):
            left = max(30, min(242, x - 3 + dx*(8 + distance)))
            top = max(6, min(148, y - 3 + dy*(7 + distance)))
            # Eight by seven pixels of ink, with a two-pixel margin.
            if any(left-2 <= x1 and left+9 >= x0 and top-2 <= y1 and top+8 >= y0
                   for x0, y0, x1, y1 in occupied):
                continue
            wet = sum((u, v) in water for u in range(left-2, left+10)
                      for v in range(top-2, top+9))
            if not wet:
                return left, top
            options.append((wet, left, top))
        if options:
            return min(options)[1:]
    raise ValueError(f'no room for site label at {x},{y}')


def render(data):
    if len(data) < 64 + WIDTH * HEIGHT:
        raise ValueError('incomplete journey map')
    page = bytearray(8192)
    water = set()
    grid = data[64:64 + WIDTH * HEIGHT]

    def pixel(x, y, color):
        # HGR artifact colors: green on odd pixels, magenta on even pixels.
        # White uses adjacent bits. Keep phase zero throughout the sheet.
        x, y = round(x), round(y)
        if not (0 <= x < 280 and 0 <= y < 160):
            return
        offset = (y % 8) * 1024 + (y // 8 % 8) * 128 + y // 64 * 40
        if color == 'black':
            page[offset + x // 7] &= ~(1 << (x % 7))
        elif color == 'white':
            for px in (x, min(x + 1, 279)):
                page[offset + px // 7] |= 1 << (px % 7)
        else:
            x = (x & ~1) + (color == 'green')
            page[offset + x // 7] |= 1 << (x % 7)
            if color == 'magenta':
                water.add((x, y))

    def line(a, b, color):
        steps = max(1, round(max(abs(a[0]-b[0]), abs(a[1]-b[1])) * 2))
        for i in range(steps + 1):
            t = i / steps
            pixel(a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t, color)

    def point(x, y):
        return 28 + 2*x, 155 - y*150/(HEIGHT-1)

    # Piecewise linear contour crossings. Splitting each quad into triangles
    # resolves saddle cells consistently instead of joining ambiguous edges.
    for y in range(HEIGHT-1):
        for x in range(WIDTH-1):
            corners = [(point(xx, yy), grid[yy*WIDTH+xx] & 127)
                       for xx, yy in ((x,y), (x+1,y), (x+1,y+1), (x,y+1))]
            for tri in ((corners[0],corners[1],corners[2]),
                        (corners[0],corners[2],corners[3])):
                low, high = min(v for _,v in tri), max(v for _,v in tri)
                for level in range((low//4+1)*4, high+1, 4):
                    crossings = []
                    for (a,va),(b,vb) in zip(tri, tri[1:]+tri[:1]):
                        if min(va,vb) < level <= max(va,vb):
                            t = (level-va)/(vb-va)
                            crossings.append((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t))
                    if len(crossings) == 2:
                        line(*crossings, 'green')

    # Sparse woodland hatching beneath water and site symbols.
    forest = data[64 + WIDTH*HEIGHT:64 + WIDTH*HEIGHT + 294] if data[26] else b''
    for y in range(HEIGHT):
        for x in range(WIDTH):
            if forest:
                bit = (y//2)*56 + x//2
                if len(forest) > bit//8 and forest[bit//8] & (1 << (bit%8)) and (x+y)%4 == 0:
                    pixel(*point(x,y), 'green')
            if grid[y*WIDTH+x] & 128:
                a = point(x,y)
                line(a, (a[0]+1, a[1]+1), 'magenta')

    # Keep the location dot at the actual site, even when the adjacent
    # letter has to move inwards to clear the frame or another marker.
    def clear(left, top, width, height):
        for y in range(max(4, top), min(157, top + height)):
            for x in range(max(28, left), min(252, left + width)):
                pixel(x, y, 'black')

    def letter(symbol, x, y):
        for row, bits in enumerate(GLYPHS[symbol]):
            for col, bit in enumerate(bits):
                if bit == '1':
                    pixel(x + col*2, y + row, 'white')

    # Frame and true north.
    for a,b in (((26,3),(252,3)), ((252,3),(252,157)),
                ((252,157),(26,157)), ((26,157),(26,3))):
        line(a,b,'white')
    letter('N', 11, 5)
    line((15,15),(15,32),'white')
    line((15,15),(11,21),'white')
    line((15,15),(19,21),'white')

    marks = [('C', data[3] + data[2]/256, data[5] + data[4]/256),
             ('R', data[8], data[9])]
    if data[16]:
        marks.append(('H', data[17], data[18]))
    sites = []
    for symbol, x, y in marks:
        sx, sy = point(x, y)
        sites.append((symbol, round(sx), round(sy)))
    occupied = [(x-1, y-1, x+2, y+1) for _, x, y in sites]
    for _, x, y in sites:
        clear(x-3, y-2, 8, 5)
    for symbol, x, y in sites:
        pixel(x, y-1, 'white')
        pixel(x-1, y, 'white')
        pixel(x+1, y, 'white')
        pixel(x, y+1, 'white')

        left, top = label_position(x, y, occupied, water)
        clear(left-2, top-2, 12, 11)
        letter(symbol, left, top)
        occupied.append((left, top, left+7, top+6))
    return bytes(page)
