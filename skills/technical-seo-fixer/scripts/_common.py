"""Shared helpers. Python 3 standard library only.

load_config() reads the subset of YAML used by config.yaml files in this
package: nested maps (2-space indent), scalars, inline lists [a, b] and
block lists of scalars ("- item"). Comments start with #.
"""
import json
import os
import sys
import urllib.error
import urllib.request


def die(msg, code=1):
    sys.stderr.write("ERROR: " + msg + "\n")
    sys.exit(code)


def _scalar(v):
    v = v.strip()
    if v == "" or v in ("null", "~"):
        return None
    if (v[0] == v[-1]) and v[0] in "\"'" and len(v) >= 2:
        return v[1:-1]
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        return [_scalar(x) for x in _split_inline(inner)] if inner else []
    low = v.lower()
    if low in ("true", "yes", "on"):
        return True
    if low in ("false", "no", "off"):
        return False
    try:
        return int(v)
    except ValueError:
        pass
    try:
        return float(v)
    except ValueError:
        return v


def _split_inline(s):
    out, cur, q = [], "", None
    for ch in s:
        if q:
            cur += ch
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
            cur += ch
        elif ch == ",":
            out.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur)
    return out


def _strip_comment(line):
    q = None
    for i, ch in enumerate(line):
        if q:
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            return line[:i].rstrip()
    return line.rstrip()


def parse_yaml(text):
    root = {}
    stack = [(-1, root)]
    lines = [_strip_comment(l) for l in text.splitlines()]
    for idx, line in enumerate(lines):
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        body = line.strip()
        while stack and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]
        if body.startswith("- "):
            if isinstance(parent, list):
                parent.append(_scalar(body[2:]))
            continue
        if ":" not in body:
            continue
        key, _, val = body.partition(":")
        key = key.strip().strip("\"'")
        if val.strip() == "":
            nxt = None
            for later in lines[idx + 1:]:
                if later.strip():
                    nxt = later
                    break
            child = [] if (nxt is not None and nxt.strip().startswith("- ")
                           and len(nxt) - len(nxt.lstrip(" ")) > indent) else {}
            parent[key] = child
            stack.append((indent, child))
        else:
            parent[key] = _scalar(val)
    return root


def load_config(path=None):
    if path is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config.yaml")
    if not os.path.exists(path):
        die("config not found: " + path)
    with open(path, encoding="utf-8") as f:
        return parse_yaml(f.read())


def env_key(name, required=True):
    val = os.environ.get(name, "").strip()
    if required and not val:
        die("missing env var " + name + " (see CONNECT.md)")
    return val


def http_json(url, payload=None, headers=None, method=None, timeout=120):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method or ("POST" if data else "GET"))
    req.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:500]
        raise RuntimeError("HTTP %s from %s: %s" % (e.code, url.split("?")[0], body))


def redact(headers):
    out = {}
    for k, v in headers.items():
        lk = k.lower()
        out[k] = "***" if ("key" in lk or "auth" in lk or "token" in lk) else v
    return out
