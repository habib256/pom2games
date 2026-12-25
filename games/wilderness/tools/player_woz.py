"""Read back the standard 35-track WOZ2 images made for the II+ preview."""
import struct
import zlib

import dsk2woz as woz


def track_sectors(bits, track):
    """Use the disk builder's framing and 6-and-2 decoder on the written track."""
    data = bytes(woz.frame(bits))  # Two rotations, including fields across index.
    sectors = {}
    pos = 0
    while True:
        pos = data.find(b'\xd5\xaa\x96', pos)
        if pos < 0:
            break
        pos += 3
        address = data[pos:pos+8]
        if len(address) != 8 or data[pos+8:pos+10] != b'\xde\xaa':
            continue
        volume, number, physical, check = [
            ((hi << 1) | 1) & lo for hi, lo in zip(address[::2], address[1::2])]
        if (number != track or physical >= woz.SECTORS
                or check != volume ^ number ^ physical):
            continue
        # A missing data field must not borrow the next sector's contents.
        start = data.find(b'\xd5\xaa\xad', pos+11, pos+64)
        if start < 0 or data.find(b'\xd5\xaa\x96', pos+11, start) >= 0:
            continue
        payload = data[start+3:start+346]
        if len(payload) != 343 or data[start+346:start+348] != b'\xde\xaa':
            continue
        sector = woz.decode_data(payload)
        if sector is None:
            continue
        logical = woz.DOS_ORDER[physical]
        if sectors.setdefault(logical, sector) != sector:
            raise ValueError(f'Conflicting WOZ sectors on track {track}.')
    if len(sectors) != woz.SECTORS:
        raise ValueError(f'Incomplete WOZ track {track}. Keep the original disk.')
    return b''.join(sectors[i] for i in range(woz.SECTORS))


def read_preview(data):
    """Only accept the fixed INFO/TMAP/TRKS layout emitted by dsk2woz."""
    size = 512 * (woz.TRACK0_BLOCK + woz.TRACKS * woz.BLOCKS_PER_TRACK)
    if (len(data) != size or data[:8] != b'WOZ2\xff\n\r\n'
            or data[12:22] != b'INFO\x3c\0\0\0\x02\x01'
            or data[25:57].rstrip() != woz.CREATOR
            or data[80:88] != b'TMAP\xa0\0\0\0'
            or data[248:256] != b'TRKS' + struct.pack('<I', size-256)):
        raise ValueError('Expected a Wilderness preview WOZ2 from pom2games.')
    if int.from_bytes(data[8:12], 'little') != zlib.crc32(data[12:]):
        raise ValueError('Invalid WOZ checksum. Keep the original disk.')
    image = bytearray()
    for track in range(woz.TRACKS):
        start, blocks, count = struct.unpack_from('<HHI', data, 256 + track*8)
        if (data[88 + track*4] != track or blocks != woz.BLOCKS_PER_TRACK
                or start != woz.TRACK0_BLOCK + track*blocks or not 0 < count <= blocks*4096):
            raise ValueError(f'Unexpected WOZ track layout on track {track}.')
        raw = data[start*512:(start+blocks)*512]
        bits = [(b >> shift) & 1 for b in raw for shift in range(7, -1, -1)]
        image.extend(track_sectors(bits[:count], track))
    return bytes(image)


def write_preview(image):
    """Build and read back a fresh WOZ. Never patch the player's tracks."""
    volume = image[17 * woz.SECTORS * woz.SECTOR + 6]
    data = woz.build(image, woz.DOS_ORDER, volume, verify=False)
    if read_preview(data) != image:
        raise ValueError('The new WOZ failed sector verification.')
    return data
