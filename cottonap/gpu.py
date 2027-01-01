"""Windows GPU memory observations. Join WDDM per-process counters to DXGI by adapter LUID."""

import ctypes as C
import re
import sys
import uuid

MIB = 1 << 20
LUID = re.compile(r"luid_0x([a-f0-9]+)_0x([a-f0-9]+)_phys_\d+", re.IGNORECASE)
PTR = C.c_void_p
U32 = C.c_uint32


class Adapter(C.Structure):
    _fields_ = [
        ("description", C.c_wchar * 128),
        ("vendor", U32),
        ("device", U32),
        ("subsystem", U32),
        ("revision", U32),
        ("dedicated", C.c_size_t),
        ("system", C.c_size_t),
        ("shared", C.c_size_t),
        ("luid", C.c_uint64),
        ("flags", U32),
    ]


class Item(C.Structure):
    _fields_ = [("name", C.c_wchar_p), ("status", U32), ("value", C.c_int64)]


def invoke(pointer, slot, *types):
    method = C.cast(pointer, C.POINTER(C.POINTER(PTR)))[0][slot]
    return C.WINFUNCTYPE(U32, PTR, *types)(method)


def adapters():
    if sys.platform != "win32":
        return {}
    dxgi = C.WinDLL("dxgi.dll", winmode=0x800)
    guid = uuid.UUID("770aae78-f26f-4dba-a829-253c83d1b387").bytes_le
    factory = PTR()
    if dxgi.CreateDXGIFactory1(guid, C.byref(factory)):
        return {}
    result = {}
    try:
        enum = invoke(factory, 12, U32, C.POINTER(PTR))
        for index in range(32):
            obj = PTR()
            if enum(factory, index, C.byref(obj)):
                break
            try:
                desc = Adapter()
                if invoke(obj, 10, C.POINTER(Adapter))(obj, C.byref(desc)) or desc.flags & 2:
                    continue
                result[desc.luid] = {"name": desc.description, "total": desc.dedicated // MIB}
            finally:
                invoke(obj, 2)(obj)
    finally:
        invoke(factory, 2)(factory)
    return result


def stats(cards, pid, dedicated, shared, totals):
    found = {}
    for field, counters in (("game", dedicated), ("shared", shared), ("used", totals)):
        for name, value in counters:
            if field != "used" and not name.startswith(f"pid_{pid}_"):
                continue
            m = LUID.search(name)
            if not m:
                continue
            luid = int(m[1], 16) << 32 | int(m[2], 16)
            if luid not in cards or value < 0:
                continue
            row = found.setdefault(luid, {})
            row[field] = row.get(field, 0) + value
    # Never attribute another GPU's memory use to this game.
    active = [
        (v.get("game", 0) + v.get("shared", 0), k)
        for k, v in found.items()
        if v.get("game") or v.get("shared")
    ]
    if not active:
        return None
    key = max(active)[1]
    return {**cards[key], **{k: v // MIB for k, v in found[key].items()}}


class Monitor:
    def __init__(self, pid):
        self.pid = pid
        self.handle = PTR()
        self.counters = []
        try:
            self.cards = adapters()
            if not self.cards:
                return
            self.pdh = C.WinDLL("pdh.dll", winmode=0x800)
            if self.pdh.PdhOpenQueryW(None, 0, C.byref(self.handle)):
                return
            for path in (
                r"\GPU Process Memory(*)\Dedicated Usage",
                r"\GPU Process Memory(*)\Shared Usage",
                r"\GPU Adapter Memory(*)\Dedicated Usage",
            ):
                counter = PTR()
                code = self.pdh.PdhAddEnglishCounterW(self.handle, path, 0, C.byref(counter))
                self.counters.append(counter if not code else None)
        except (OSError, AttributeError, ValueError):
            self.close()

    def values(self, counter):
        if not counter:
            return []
        size, count = U32(), U32()
        query = self.pdh.PdhGetFormattedCounterArrayW
        query(counter, 0x400, C.byref(size), C.byref(count), None)
        if not 0 < size.value <= 16 * MIB:
            return []
        buf = C.create_string_buffer(size.value)
        if query(counter, 0x400, C.byref(size), C.byref(count), buf):
            return []
        if count.value * C.sizeof(Item) > len(buf):
            return []
        return [
            (x.name, x.value) for x in (Item * count.value).from_buffer(buf) if x.status in (0, 1) and x.name
        ]

    def read(self):
        if not self.handle or len(self.counters) != 3 or self.pdh.PdhCollectQueryData(self.handle):
            return None
        try:
            return stats(self.cards, self.pid, *(self.values(c) for c in self.counters))
        except (OSError, ValueError, AttributeError):
            return None

    def close(self):
        if self.handle:
            self.pdh.PdhCloseQuery(self.handle)
            self.handle = PTR()
