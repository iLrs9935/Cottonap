"""Read public MC百科 indexes for local lookups. No JARs or player data leave the device."""

import csv
import re
import unicodedata
from contextvars import ContextVar
from dataclasses import dataclass, replace

HAN = re.compile(r"[\u3400-\u9fff]")
SLUG = re.compile(r"[a-zA-Z0-9_.+-]{1,160}")
SEPARATORS = re.compile(r"[\W_]+")
UNSAFE = re.compile(r"[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]")
MINIMUM = {"wiki": 5000, "mod": 5000, "modpack": 100}


def norm(s):
    return SEPARATORS.sub("", unicodedata.normalize("NFKC", str(s)).lower())


def slug(s):
    return s.lower() if SLUG.fullmatch(s) else ""


@dataclass(frozen=True, slots=True)
class Record:
    number: int
    zh: str
    en: str
    cf: str
    mr: str
    ids: tuple = ()
    short: str = ""

    def platform(self, source):
        return self.cf if source == "curseforge" else self.mr

    def keyword(self, source):
        return self.en or self.platform(source).replace("-", " ")


def _wiki(lines):
    # A line number is an MC百科 id. Empty lines matter. The final line is a
    # compact popularity table with one 3-character value per nonempty line.
    tail = lines.pop()
    if (
        not tail.isascii()
        or not tail.isprintable()
        or len(tail) != 3 * sum(map(bool, lines))
    ):
        raise ValueError("百科索引不完整")
    for number, line in enumerate(lines, 1):
        if not line:
            continue
        for project in line.split("¨"):
            links, _, title = project.partition("|")
            if not HAN.search(title):
                continue
            cf, split, mr = links.partition("@")
            if split and not mr:
                mr = cf
            cn, sep, rest = title.partition(" (")
            en = rest.rsplit(")", 1)[0] if sep and ")" in rest else ""
            cn = cn.split("*", 1)[0].strip()
            if not HAN.search(cn) or not (slug(cf) or slug(mr)):
                continue
            yield Record(number, cn, en.strip("* "), slug(cf), slug(mr))


def _hmcl(kind, lines):
    columns = 7 if kind == "mod" else 6
    rows = csv.reader(
        (s for s in lines if s and not s.startswith("#")),
        escapechar="\\",
        quoting=csv.QUOTE_NONE,
        strict=True,
    )
    for fields in rows:
        if len(fields) != columns or not fields[0].isdecimal():
            raise ValueError("百科表格格式变化")
        number, cf, mr, cn, en, short, *extra = fields
        if not HAN.search(cn):
            continue
        ids = (
            tuple(x.lower() for x in extra[0].split(";") if x and x != "-")
            if extra
            else ()
        )
        if not (slug(cf) or slug(mr) or ids or en):
            continue
        yield Record(
            int(number), cn.strip(), en.strip(), slug(cf), slug(mr), ids, short.strip()
        )


def parse(kind, payload):
    text = payload.decode("utf-8-sig")
    lines = text.splitlines()
    if not lines or (kind != "wiki" and not text.endswith("\n")):
        raise ValueError("百科数据不完整")
    if any(
        len(v) > 4096 or UNSAFE.search(v)
        for v in (lines[:-1] if kind == "wiki" else lines)
    ):
        raise ValueError("百科条目格式错误")
    records = tuple(_wiki(lines) if kind == "wiki" else _hmcl(kind, lines))
    if len(records) < MINIMUM[kind] or len({r.number for r in records}) < MINIMUM[kind]:
        raise ValueError("中文词库条目过少")
    return records


class Index:
    """A published index is read-only. Keep all slug namespaces separate."""

    def __init__(self, datasets):
        self.projects = {}
        self.labels = {}
        self.ids = {}
        self.queries = {}
        self.titles = {}
        self.counts = {}
        for kind in ("mod", "modpack"):
            exported = {r.number: r for r in datasets.get(kind, ())}
            wiki = datasets.get("wiki", ()) if kind == "mod" else ()
            known = set()
            # Prefer PCL's platform-specific entries, including ports with separate slugs.
            for r in wiki:
                self._insert(kind, r, exported.get(r.number))
                known.add(r.number)
            for r in exported.values():
                self._insert(kind, r, None)
                known.add(r.number)
            self.counts[kind] = len(known)

    def _insert(self, kind, r, other):
        if (
            not r.en
            and other
            and other.en
            and (r.cf and r.cf == other.cf or r.mr and r.mr == other.mr)
        ):
            r = replace(r, en=other.en)
        names = [r.zh]
        if other and other.zh != r.zh:
            names.append(other.zh)
        if r.en:
            # Some MC百科 entries only provide a title, with no platform link.
            # It is still a useful exact search phrase, never a project id.
            for label in names:
                self.titles.setdefault((kind, norm(label)), r)
        for source, key in (("curseforge", r.cf), ("modrinth", r.mr)):
            if not key:
                continue
            self.projects.setdefault((kind, source, key), r)
            by_name = self.queries.setdefault((kind, source), {})
            for label in names:
                for word in (label, *label.split("/")):
                    if HAN.search(word):
                        by_name.setdefault(norm(word), r)
        # A mod id or normalized title shared by unrelated projects is ambiguous.
        # In that case prefer the other metadata fields to guessing a translation.
        for table, keys in ((self.labels, (r.en, r.cf, r.mr)), (self.ids, r.ids)):
            for raw in keys:
                if not raw:
                    continue
                key = raw if table is self.ids else norm(raw)
                if not key:
                    continue
                prev = table.setdefault((kind, key), r)
                if prev and prev.number != r.number:
                    table[kind, key] = None

    def match(self, kind, source, key):
        return self.projects.get((kind, source, (key or "").lower()))

    def find(self, labels, kind="mod", ids=()):
        for raw in ids:
            if result := self.ids.get((kind, raw.lower())):
                return result
        for raw in labels:
            if raw and (result := self.labels.get((kind, norm(raw)))):
                return result
        return None

    def search(self, text, kind, source, *, partial=False):
        if not HAN.search(text):
            return None
        q = norm(text)
        table = self.queries.get((kind, source), {})
        if q in table:
            return table[q]
        if (kind, q) in self.titles:
            return self.titles[kind, q]
        if partial and len(q) >= 2:
            # Prefer a short prefix match to a long unrelated addon.
            closest = min(
                (k for k in table if q in k),
                key=lambda k: (not k.startswith(q), len(k)),
                default=None,
            )
            return table.get(closest)
        return None


EMPTY = Index({})
current = ContextVar("mcmod_index", default=EMPTY)
