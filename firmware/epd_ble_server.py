import time, gc, struct, bluetooth
from micropython import const
from machine import Pin, SPI

_IRQ_CENTRAL_CONNECT    = const(1)
_IRQ_CENTRAL_DISCONNECT = const(2)
_IRQ_GATTS_WRITE        = const(3)
_IRQ_MTU_EXCHANGED      = const(21)

_FLAG_READ              = const(0x0002)
_FLAG_WRITE_NO_RESPONSE = const(0x0004)
_FLAG_WRITE             = const(0x0008)
_FLAG_NOTIFY            = const(0x0010)

_NUS_UUID = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
_NUS_RX   = (bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E"), _FLAG_WRITE | _FLAG_WRITE_NO_RESPONSE)
_NUS_TX   = (bluetooth.UUID("6E400003-B5A3-F393-E0A9-E50E24DCCA9E"), _FLAG_NOTIFY | _FLAG_READ)
_NUS_SVC  = (_NUS_UUID, (_NUS_TX, _NUS_RX))

# Calibrated 64-Gray Hybrid Table & 32-Gray Strict Table
TUP_64 = [(0, 0, 0, 168, 0), (0, 5, 3, 168, 0), (0, 7, 3, 168, 0), (0, 8, 3, 168, 0), (0, 10, 3, 168, 0), (0, 11, 3, 168, 0), (0, 13, 3, 168, 0), (1, 8, 3, 168, 0), (0, 12, 3, 168, 0), (0, 14, 3, 168, 0), (1, 11, 3, 168, 0), (1, 10, 3, 168, 0), (0, 15, 3, 168, 0), (1, 13, 3, 168, 0), (1, 14, 3, 168, 0), (0, 19, 3, 168, 0), (1, 15, 3, 168, 0), (0, 13, 2, 168, 0), (0, 15, 2, 168, 0), (0, 12, 2, 168, 0), (0, 14, 2, 168, 0), (0, 25, 3, 168, 0), (2, 12, 1, 168, 0), (2, 14, 1, 168, 0), (2, 15, 1, 168, 0), (2, 13, 1, 168, 0), (0, 18, 2, 168, 0), (1, 13, 2, 168, 0), (1, 14, 2, 168, 0), (1, 15, 2, 168, 0), (0, 22, 2, 168, 0), (0, 23, 2, 168, 0), (0, 25, 2, 168, 0), (0, 27, 2, 168, 0), (0, 17, 1, 168, 0), (0, 16, 1, 168, 0), (2, 25, 1, 168, 0), (0, 30, 2, 168, 0), (0, 19, 1, 168, 0), (0, 29, 2, 168, 0), (1, 26, 2, 168, 0), (1, 27, 2, 168, 0), (0, 23, 1, 168, 0), (1, 28, 2, 168, 0), (3, 28, 0, 193, 1), (3, 28, 0, 178, 2), (0, 25, 1, 168, 0), (3, 28, 0, 163, 4), (3, 28, 0, 158, 5), (3, 28, 0, 163, 5), (3, 28, 0, 188, 3), (3, 28, 0, 148, 4), (3, 28, 0, 173, 5), (3, 28, 0, 188, 4), (0, 26, 0, 168, 0), (3, 28, 0, 148, 6), (3, 28, 0, 193, 4), (3, 28, 0, 198, 6), (0, 28, 0, 168, 0), (0, 33, 0, 168, 0), (0, 36, 0, 168, 0), (0, 40, 0, 168, 0), (0, 44, 0, 168, 0), (0, 63, 0, 168, 0)]
VP_TUP = [(148, 2), (158, 2), (163, 2), (173, 2), (178, 1), (188, 1), (188, 2), (193, 1), (193, 2), (198, 2)]
TUP_32 = [(0, 0), (5, 3), (7, 3), (9, 3), (10, 3), (11, 3), (12, 3), (13, 3), (14, 3), (15, 3), (18, 3), (27, 3), (15, 2), (17, 2), (20, 2), (24, 2), (26, 2), (28, 2), (31, 2), (16, 1), (18, 1), (20, 1), (23, 1), (25, 1), (28, 1), (31, 1), (24, 0), (28, 0), (33, 0), (40, 0), (48, 0), (63, 0)]

C64_212_P1 = bytearray(64); C64_212_P2 = bytearray(64); C64_212_P3 = bytearray(64)
C64_212_4A = bytearray(64); C64_212_4B = bytearray(64)
C64_155_P1 = bytearray(64); C64_155_P2 = bytearray(64); C64_155_P3 = bytearray(64)
C64_155_4N = bytearray(64)

for _i in range(64):
    _eng, _p, _c4, _vb, _z = TUP_64[_i]
    if _eng == 0 or _eng == 1:
        C64_212_P1[_i] = _p // 16
        C64_212_P2[_i] = (_p % 16) // 4
        C64_212_P3[_i] = _p % 4
        if _eng == 0: C64_212_4A[_i] = _c4
        else:         C64_212_4B[_i] = _c4
    else:
        C64_155_P1[_i] = _p // 16
        C64_155_P2[_i] = (_p % 16) // 4
        C64_155_P3[_i] = _p % 4
        if _eng == 2: C64_155_4N[_i] = 1

C32_P1 = bytearray(32); C32_P2 = bytearray(32); C32_P3 = bytearray(32); C32_P4 = bytearray(32)
for _i in range(32):
    _p, _c4 = TUP_32[_i]
    C32_P1[_i] = _p // 16
    C32_P2[_i] = (_p % 16) // 4
    C32_P3[_i] = _p % 4
    C32_P4[_i] = _c4

B24_MAP = (1, 1, 0, 0)
B26_MAP = (1, 0, 1, 0)

# Hardware LUTs (SSD1675B 70-byte)
def _make_luts():
    p1 = bytearray(70)
    p1[0] = p1[7] = p1[14] = p1[21] = 0x48
    p1[35], p1[36], p1[37], p1[38], p1[39] = 48, 2, 48, 2, 3
    p1[22] = 0x00; p1[8] = 0x04; p1[15] = 0x14; p1[1] = 0x54
    p1[40], p1[41], p1[42], p1[43], p1[44] = 16, 16, 16, 0, 0

    p2 = bytearray(70)
    p2[21] = 0x00; p2[7] = 0x04; p2[14] = 0x14; p2[0] = 0x54
    p2[35], p2[36], p2[37], p2[38], p2[39] = 4, 4, 4, 0, 0

    p3 = bytearray(70)
    p3[21] = 0x00; p3[7] = 0x04; p3[14] = 0x14; p3[0] = 0x54
    p3[35], p3[36], p3[37], p3[38], p3[39] = 1, 1, 1, 0, 0

    p4a = bytearray(70)
    p4a[21] = 0x00; p4a[7] = 0x06; p4a[14] = 0x16; p4a[0] = 0x56
    p4a[35], p4a[36], p4a[37], p4a[38], p4a[39] = 2, 2, 4, 3, 0
    p4a[22] = 0x00; p4a[8] = 0x00; p4a[15] = 0x80; p4a[1] = 0xA0
    p4a[40], p4a[41], p4a[42], p4a[43], p4a[44] = 2, 2, 6, 0, 0

    p4b = bytearray(70)
    p4b[21] = 0x00; p4b[7] = 0x06; p4b[14] = 0x16; p4b[0] = 0x56
    p4b[35], p4b[36], p4b[37], p4b[38], p4b[39] = 2, 2, 3, 2, 0
    p4b[22] = 0x00; p4b[8] = 0x00; p4b[15] = 0x80; p4b[1] = 0xA0
    p4b[40], p4b[41], p4b[42], p4b[43], p4b[44] = 2, 2, 6, 0, 0

    c155 = bytearray(70)
    c155[21] = 0x00; c155[7] = 0x04; c155[14] = 0x14; c155[0] = 0x54
    c155[35], c155[36], c155[37], c155[38], c155[39] = 16, 16, 16, 0, 0

    n4 = bytearray(70)
    n4[21] = 0x00; n4[7] = 0x60
    n4[35], n4[36], n4[37], n4[38], n4[39] = 4, 4, 0, 0, 0

    v123 = bytearray(70)
    v123[21] = 0x00; v123[7] = 0x6C; v123[14] = 0x6F; v123[0] = 0x6F
    v123[35], v123[36], v123[37], v123[38], v123[39] = 6, 4, 1, 1, 0
    v123[1] = 0xC0
    v123[40], v123[41], v123[42], v123[43], v123[44] = 1, 2, 0, 0, 0

    v456 = bytearray(70)
    v456[21] = 0x00; v456[7] = 0x6C; v456[14] = 0x6F; v456[0] = 0x6F
    v456[35], v456[36], v456[37], v456[38], v456[39] = 6, 4, 4, 1, 0
    v456[1] = 0xC0
    v456[40], v456[41], v456[42], v456[43], v456[44] = 1, 2, 0, 0, 0

    bw = bytearray(70)
    bw[0] = 0x01; bw[7] = 0xAA; bw[14] = 0x40; bw[21] = 0x0A
    bw[35], bw[36], bw[37], bw[38], bw[39] = 18, 16, 1, 1, 0
    bw[40] = 2

    return p1, p2, p3, p4a, p4b, c155, n4, v123, v456, bw

LUT_P1, LUT_P2, LUT_P3, LUT_P4A, LUT_P4B, LUT_155C, LUT_155_4N, LUT_V123, LUT_V456, LUT_BW = _make_luts()

class EPD213:
    def __init__(self):
        self.res_p = Pin(10, Pin.OUT, value=1)
        self.busy_p = Pin(7, Pin.IN)
        self.cs_p = Pin(4, Pin.OUT, value=1)
        self.dc_p = Pin(5, Pin.OUT, value=0)
        self.sp = SPI(1, baudrate=20000000, polarity=0, phase=0, sck=Pin(6), mosi=Pin(1))
        self.buf24 = bytearray(2756)
        self.buf26 = bytearray(2756)
        self.prv_bw = bytearray(2756)
        self.bw_synced = False

    def wb(self):
        t0 = time.ticks_ms()
        bv = self.busy_p.value
        while bv() == 1:
            if time.ticks_diff(time.ticks_ms(), t0) > 8000:
                print("BUSY_TO"); break

    def cmd(self, c):
        self.dc_p.value(0); self.cs_p.value(0); self.sp.write(bytes([c])); self.cs_p.value(1)

    def data(self, d):
        self.dc_p.value(1); self.cs_p.value(0)
        self.sp.write(bytes([d]) if isinstance(d, int) else d)
        self.cs_p.value(1)

    def _wake(self, fr_3b=0x04):
        self.res_p.value(0); time.sleep_ms(20); self.res_p.value(1); time.sleep_ms(20); self.wb()
        self.cmd(0x12); self.wb()
        self.cmd(0x01); self.data(b'\xD3\x00\x00')
        self.cmd(0x11); self.data(0x03)
        self.cmd(0x44); self.data(b'\x00\x0C')
        self.cmd(0x45); self.data(b'\x00\x00\xD3\x00')
        self.cmd(0x18); self.data(0x80)
        if fr_3b is not None:
            self.cmd(0x3A); self.data(0x02)
            self.cmd(0x3B); self.data(fr_3b)
        self.cmd(0x2C); self.data(0x26)
        self.cmd(0x3C); self.data(0x07)

    def sleep(self):
        self.cmd(0x10); self.data(0x01)

    def _pack_img(self, img, ctbl):
        b24m = B24_MAP; b26m = B26_MAP
        b24 = self.buf24; b26 = self.buf26
        for hy in range(212):
            ioff = hy * 104
            boff = hy * 13
            for xb in range(13):
                p0 = ioff + (xb << 3)
                v24 = 0; v26 = 0
                c = ctbl[img[p0]];     v24 |= b24m[c] << 7; v26 |= b26m[c] << 7
                c = ctbl[img[p0 + 1]]; v24 |= b24m[c] << 6; v26 |= b26m[c] << 6
                c = ctbl[img[p0 + 2]]; v24 |= b24m[c] << 5; v26 |= b26m[c] << 5
                c = ctbl[img[p0 + 3]]; v24 |= b24m[c] << 4; v26 |= b26m[c] << 4
                c = ctbl[img[p0 + 4]]; v24 |= b24m[c] << 3; v26 |= b26m[c] << 3
                c = ctbl[img[p0 + 5]]; v24 |= b24m[c] << 2; v26 |= b26m[c] << 2
                c = ctbl[img[p0 + 6]]; v24 |= b24m[c] << 1; v26 |= b26m[c] << 1
                c = ctbl[img[p0 + 7]]; v24 |= b24m[c];      v26 |= b26m[c]
                b24[boff + xb] = v24
                b26[boff + xb] = v26

    def _fire(self, lut, vsh2_b, img, ctbl, final=False):
        self.cmd(0x04); self.data(bytes([0x41, vsh2_b, 0x32]))
        self.cmd(0x32); self.data(lut)
        self._pack_img(img, ctbl)
        self.cmd(0x4E); self.data(0x00); self.cmd(0x4F); self.data(b'\x00\x00'); self.cmd(0x24); self.data(self.buf24)
        self.cmd(0x4E); self.data(0x00); self.cmd(0x4F); self.data(b'\x00\x00'); self.cmd(0x26); self.data(self.buf26)
        self.cmd(0x22); self.data(0xC7 if final else 0xC4); self.cmd(0x20); self.wb()

    def render_64g(self, img):
        self.bw_synced = False
        self._wake(0x04)
        t0 = time.ticks_ms()
        self._fire(LUT_P1,  0xA8, img, C64_212_P1, False)
        self._fire(LUT_P2,  0xA8, img, C64_212_P2, False)
        self._fire(LUT_P3,  0xA8, img, C64_212_P3, False)
        self._fire(LUT_P4A, 0xA8, img, C64_212_4A, False)
        self._fire(LUT_P4B, 0xA8, img, C64_212_4B, False)
        self.cmd(0x3B); self.data(0x06)
        self._fire(LUT_155C,   0xA8, img, C64_155_P1, False)
        self._fire(LUT_P2,     0xA8, img, C64_155_P2, False)
        self._fire(LUT_P3,     0xA8, img, C64_155_P3, False)
        self._fire(LUT_155_4N, 0xA8, img, C64_155_4N, False)
        tmp = bytearray(64)
        nv = len(VP_TUP)
        for iv in range(nv):
            vb, grp = VP_TUP[iv]
            for i in range(64):
                eng, _, _, tvb, tz = TUP_64[i]
                if eng == 3 and tvb == vb:
                    if grp == 1 and 1 <= tz <= 3:   tmp[i] = tz
                    elif grp == 2 and 4 <= tz <= 6: tmp[i] = tz - 3
                    else:                           tmp[i] = 0
                else:
                    tmp[i] = 0
            self._fire(LUT_V123 if grp == 1 else LUT_V456, vb, img, tmp, iv == nv - 1)
        dt = time.ticks_diff(time.ticks_ms(), t0)
        self.sleep()
        return dt

    def render_32g(self, img):
        self.bw_synced = False
        self._wake(0x04)
        t0 = time.ticks_ms()
        self._fire(LUT_P1,  0xA8, img, C32_P1, False)
        self._fire(LUT_P2,  0xA8, img, C32_P2, False)
        self._fire(LUT_P3,  0xA8, img, C32_P3, False)
        self._fire(LUT_P4A, 0xA8, img, C32_P4, True)
        dt = time.ticks_diff(time.ticks_ms(), t0)
        self.sleep()
        return dt

    def render_bw(self, bw_bytes):
        self._wake(None)
        t0 = time.ticks_ms()
        if not self.bw_synced:
            # First B/W after grayscale/boot: clean factory white first so partial diff is spotless
            for i in range(2756): self.prv_bw[i] = 0xFF
            self.cmd(0x3C); self.data(0x05)
            self.cmd(0x4E); self.data(0x00); self.cmd(0x4F); self.data(b'\x00\x00')
            self.cmd(0x24); self.data(self.prv_bw); self.cmd(0x26); self.data(self.prv_bw)
            self.cmd(0x22); self.data(0xF7); self.cmd(0x20); self.wb()
            self.cmd(0x2C); self.data(0x26)
            self.cmd(0x3C); self.data(0x07)
            self.bw_synced = True
        self.cmd(0x32); self.data(LUT_BW)
        self.cmd(0x4E); self.data(0x00); self.cmd(0x4F); self.data(b'\x00\x00'); self.cmd(0x24); self.data(bw_bytes)
        self.cmd(0x4E); self.data(0x00); self.cmd(0x4F); self.data(b'\x00\x00'); self.cmd(0x26); self.data(self.prv_bw)
        self.cmd(0x22); self.data(0xC7); self.cmd(0x20); self.wb()
        self.prv_bw[:] = bw_bytes
        dt = time.ticks_diff(time.ticks_ms(), t0)
        self.sleep()
        return dt

    def clear_white(self):
        self._wake(None)
        t0 = time.ticks_ms()
        for i in range(2756): self.prv_bw[i] = 0xFF
        self.cmd(0x3C); self.data(0x05)
        self.cmd(0x4E); self.data(0x00); self.cmd(0x4F); self.data(b'\x00\x00')
        self.cmd(0x24); self.data(self.prv_bw); self.cmd(0x26); self.data(self.prv_bw)
        self.cmd(0x22); self.data(0xF7); self.cmd(0x20); self.wb()
        self.bw_synced = True
        dt = time.ticks_diff(time.ticks_ms(), t0)
        self.sleep()
        return dt


def _adv_payload(name):
    b = bytearray(b'\x02\x01\x06')
    nb = name.encode('ascii')
    b += bytes([len(nb) + 1, 0x09]) + nb
    return bytes(b)

def _resp_payload_uuid128(uuid_bytes_le):
    return bytes([len(uuid_bytes_le) + 1, 0x07]) + uuid_bytes_le


class EPDBLEServer:
    def __init__(self, name="EPD-213-64G"):
        self.name = name
        self.epd = EPD213()
        self.rx_buf = bytearray(22048)
        self.rx_mv = memoryview(self.rx_buf)
        self.rx_pos = 0
        self.exp_len = 0
        self.mode = 0
        self.pending = False
        self.conn = None

        self.ble = bluetooth.BLE()
        self.ble.active(True)
        try:
            self.ble.config(gap_name=name)
            self.ble.config(mtu=256)
        except Exception:
            pass
        self.ble.irq(self._irq)
        ((self.tx_h, self.rx_h),) = self.ble.gatts_register_services((_NUS_SVC,))
        self.ble.gatts_set_buffer(self.rx_h, 256, False)
        self._advertise()

    def _advertise(self):
        adv = _adv_payload(self.name)
        # 6E400001-B5A3-F393-E0A9-E50E24DCCA9E in little-endian
        nus_le = bytes([0x9E,0xCA,0xDC,0x24,0x0E,0xE5,0xA9,0xE0,0x93,0xF3,0xA3,0xB5,0x01,0x00,0x40,0x6E])
        resp = _resp_payload_uuid128(nus_le)
        self.ble.gap_advertise(100_000, adv_data=adv, resp_data=resp)
        print("BLE_READY:", self.name)

    def _notify(self, msg):
        if self.conn is not None:
            try:
                self.ble.gatts_notify(self.conn, self.tx_h, msg)
            except Exception:
                pass

    def _irq(self, event, data):
        if event == _IRQ_CENTRAL_CONNECT:
            self.conn = data[0]
            print("BLE_CONN:", self.conn)
        elif event == _IRQ_CENTRAL_DISCONNECT:
            print("BLE_DISC:", data[0])
            self.conn = None
            self._advertise()
        elif event == _IRQ_MTU_EXCHANGED:
            print("BLE_MTU:", data[1])
        elif event == _IRQ_GATTS_WRITE:
            conn_h, attr_h = data
            if attr_h != self.rx_h:
                return
            pkt = self.ble.gatts_read(self.rx_h)
            if not pkt:
                return
            op = pkt[0]
            if op == 0x01 and len(pkt) >= 5:
                # START: [0x01, mode, len_lo, len_mid, len_hi]
                self.mode = pkt[1]
                self.exp_len = pkt[2] | (pkt[3] << 8) | (pkt[4] << 16)
                self.rx_pos = 0
                self.pending = False
                self._notify(b"READY\n")
            elif op == 0x02:
                # DATA: [0x02, payload...]
                n = len(pkt) - 1
                if self.rx_pos + n <= 22048:
                    self.rx_buf[self.rx_pos : self.rx_pos + n] = pkt[1:]
                    self.rx_pos += n
            elif op == 0x03:
                # COMMIT
                if self.rx_pos != self.exp_len:
                    self._notify(("ERR:LEN:%d!=%d\n" % (self.rx_pos, self.exp_len)).encode())
                else:
                    self._notify(b"RENDERING\n")
                    self.pending = True
            elif op == 0x04:
                self._notify(b"PONG:EPD213\n")

    def loop(self):
        while True:
            if self.pending:
                self.pending = False
                gc.collect()
                try:
                    m = self.mode
                    if m == 0:
                        dt = self.epd.render_64g(self.rx_buf)
                    elif m == 1:
                        dt = self.epd.render_32g(self.rx_buf)
                    elif m == 2:
                        dt = self.epd.render_bw(self.rx_mv[:2756])
                    elif m == 3:
                        dt = self.epd.clear_white()
                    else:
                        dt = 0
                    print("BLE_RENDER_DONE mode=", m, "ms=", dt)
                    self._notify(("DONE:%d\n" % dt).encode())
                except Exception as e:
                    print("RENDER_ERR:", e)
                    self._notify(("ERR:%s\n" % str(e)).encode())
                gc.collect()
            time.sleep_ms(20)


def run():
    gc.collect()
    srv = EPDBLEServer("EPD-213-64G")
    srv.loop()
