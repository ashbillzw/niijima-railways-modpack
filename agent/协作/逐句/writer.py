"""Local document store. The browser and the agent use the same transactions."""
import json, os, re, tempfile, time, uuid
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Only the C17 review belongs to the modpack. Other manuscripts are local.
shared = HERE.parent.name == "协作" and HERE.parents[1].name == "agent"
home = HERE.parents[1]
if shared:
    home = HERE.parents[4] / "Agents" / "Minecraft相关"
    if not home.is_dir():
        home = Path.home() / "Documents"
ROOT = Path(os.environ.get("ZHUJU_HOME", home / "outputs" / "逐句")).resolve()
SNAP = None
if shared and "ZHUJU_HOME" not in os.environ:
    SNAP = HERE.parents[1] / "玩法与配置" / "C17欢迎信" / "审稿.json"
if os.environ.get("ZHUJU_SNAPSHOT"):
    SNAP = Path(os.environ["ZHUJU_SNAPSHOT"]).resolve()
ROOT.mkdir(parents=True, exist_ok=True)

def uid():
    return uuid.uuid4().hex[:12]

def folder(doc):
    if not isinstance(doc,str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", doc):
        raise ValueError("document id")
    p = (ROOT / doc).resolve()
    if p.parent != ROOT:
        raise ValueError("document path")
    return p

@contextmanager
def lock(p):
    p.mkdir(exist_ok=True)
    with (p / ".lock").open("a+b") as f:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX)
        yield

def write(path,data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    try:
        for attempt in range(8):
            try:
                os.replace(tmp.name,path)
                break
            except PermissionError:
                if attempt == 7:
                    raise
                time.sleep(.025)
    finally:
        Path(tmp.name).unlink(missing_ok=True)

def read(doc):
    p=folder(doc)
    s=json.loads((p/"current.json").read_bytes())
    # A selection without its target/return state must never start a new
    # rewrite on the next candidate edit. Only trust an identical saved range.
    if s.get("selection") and (not s.get("slot") or not s.get("resume")):
        try:
            prev=json.loads((p/"previous.json").read_bytes())
        except (FileNotFoundError, json.JSONDecodeError):
            prev={}
        if (prev.get("rev")==s["rev"]-1 and prev.get("resume")
            and all(prev.get(k)==s.get(k) for k in ("id","request","body","selection"))
            and prev.get("slot")==s["body"][slice(*s["selection"])]):
            # The old writer restored the parked group verbatim. It may
            # contain other sentences, not just four empty fields.
            parked=all(s.get(k)==v for k,v in prev["resume"].items())
            for k in ("slot","resume","reword","original"):
                s[k]=prev.get(k)
            if parked:
                for k in prev["resume"]:
                    s[k]=prev.get(k)
        else:
            s.pop("selection",None)
            s.pop("resume",None)
            s["slot"]=s["reword"]=None
    return s

def review_file(doc):
    if doc=="c17":
        return SNAP
    if doc=="c17-returning" and SNAP:
        return SNAP.with_name("老玩家审稿.json")

def save(s):
    p = folder(s["id"])
    s["rev"] += 1
    s["updated"] = time.time_ns() // 1000000
    cur = p / "current.json"
    if cur.exists():
        write(p/"previous.json",cur.read_bytes())
    data=(json.dumps(s,ensure_ascii=False,indent=1)+"\n").encode()
    review=review_file(s["id"])
    if review:
        review.parent.mkdir(parents=True,exist_ok=True)
        if review.exists() and cur.exists() and json.loads(review.read_bytes()) != json.loads(cur.read_bytes()):
            raise OSError("C17 snapshot changed on disk. Compare the two drafts before editing.")
        write(review,data)
    write(cur,data)

def listing():
    docs = []
    for path in ROOT.glob("*/current.json"):
        s = read(path.parent.name)
        docs.append({k:s[k] for k in ("id","title","updated")})
    return sorted(docs, key=lambda x:-x["updated"])

def string(v,limit=100000):
    if not isinstance(v,str) or len(v)>limit:
        raise ValueError("text")
    return v

def four(values):
    if not isinstance(values,list) or len(values)!=4:
        raise ValueError("four sentences required")
    return [string(v,4000) for v in values]

def fill(s,values):
    s["options"]=four(values)
    s["original"]=s["options"][:]
    s["waiting"]=not any(values)

def create(doc,title="",batches=None,body=""):
    with lock(folder(doc)):
        if (folder(doc)/"current.json").exists():
            return read(doc)
        s=dict(id=doc,title=string(title,180),body=string(body),rev=0,n=1,
               request=uid(),past=[],future=[],log=[],reserve=(batches or [])[1:])
        fill(s,batches[0] if batches else [""]*4)
        sync_slot(s)
        save(s)
        return s

def init():
    for doc in ("c17-returning","c17"):
        review=review_file(doc)
        if not review or not review.is_file():
            continue
        with lock(folder(doc)):
            local=folder(doc)/"current.json"
            data=review.read_bytes()
            saved=json.loads(data)
            if saved["id"]!=doc:
                raise ValueError(f"invalid snapshot for {doc}")
            if not local.exists():
                write(local,data)
            elif json.loads(local.read_bytes())!=saved:
                raise OSError(f"{doc} differs from the repository. Compare drafts before starting.")
        if doc=="c17":
            return saved
    seed=json.loads((HERE/"c17.json").read_text(encoding="utf8"))
    return create(seed["id"],seed["title"],seed["batches"])

def view(s):
    return {k:v for k,v in s.items() if k not in ("past","future","log","reserve","original","resume")} | {
        "undo":bool(s["past"]), "redo":bool(s["future"])}

class Conflict(Exception):
    pass

def snapshot(s):
    return {k:s.get(k) for k in ("body","options","original","n","waiting","reserve","resume","slot","reword","selection")}

def markers(s):
    return [m for m in re.finditer(r"(?<!\$)\$\[([^\]\n]+)\]",s["body"]) if m.group(1).strip()]

def notes(s):
    return [m.group(1).strip() for m in markers(s)]

def finish_slot(s):
    s.pop("selection",None)
    s["slot"]=None
    s.update(s.pop("resume"))

def sync_slot(s):
    selection=s.get("selection")
    if selection:
        target=s["body"][slice(*selection)]
    else:
        found=markers(s)
        target=found[0][0] if found else None
    if s.get("slot")==target:
        return
    if target:
        s.setdefault("reword",None)
        if not s.get("resume"):
            s["resume"]={k:s[k] for k in ("options","original","n","waiting","reserve","reword")}
            if not selection:
                s["n"]=max(1,s["n"]-1)
        s["reserve"]=[]
        s["reword"]=target if selection else None
        fill(s,[""]*4)
    elif s.get("resume"):
        s.update(s.pop("resume"))
    s["slot"]=target

def update(doc,q):
    with lock(folder(doc)):
        s=read(doc)
        op=q["op"]
        if op=="offer":
            if not s["waiting"] or s["request"]!=q["request"]:
                raise Conflict
            opts=four(q["options"])
            if len(set(x.strip() for x in opts))!=4 or not all(x.strip() for x in opts):
                raise ValueError("supply four different non-empty sentences")
            fill(s,opts)
            s["reserve"]=[four(b) for b in q.get("reserve",[])]
        else:
            if q.get("rev")!=s["rev"]:
                raise Conflict
            if op=="pause":
                if not s["waiting"]:
                    return s
                s["waiting"]=False
                s["request"]=uid()
            elif op=="edit":
                if "title" in q:
                    s["title"]=string(q["title"],180)
                if "body" in q and q["body"]!=s["body"]:
                    if s.get("selection"):
                        finish_slot(s)
                    s["body"]=string(q["body"])
                    s["request"]=uid()
                    if not s.get("slot") and not markers(s):
                        s["reserve"]=[]
                    s["future"]=[]
                if "options" in q:
                    s["options"]=four(q["options"])
                    if s["waiting"] and any(s["options"]):
                        s["waiting"]=False
            elif op in ("undo","redo"):
                a,b=("past","future") if op=="undo" else ("future","past")
                if not s[a]:
                    return s
                s[b].append(snapshot(s))
                s["reword"]=None
                s.update(s[a].pop())
                s["request"]=uid()
                s["log"].append(dict(op=op,n=s["n"]))
            elif op in ("pick","reword","reroll","break","select"):
                before=snapshot(s)
                event=dict(op=op,n=s["n"],options=s["options"],original=s["original"])
                if op=="select":
                    start,end=q["start"],q["end"]
                    if (type(start)!=int or type(end)!=int or not 0<=start<end<=len(s["body"])
                            or not s["body"][start:end].strip() or (s.get("slot") and not s.get("selection"))):
                        raise ValueError("invalid selection")
                    if s.get("selection"):
                        finish_slot(s)
                    s["selection"]=[start,end]
                elif op in ("pick","reword"):
                    i=q["index"]
                    if type(i)!=int or not 0<=i<4 or not s["options"][i].strip():
                        raise ValueError("empty choice")
                    text=s["options"][i]
                    event["text"]=text
                    event[op]=i+1
                    s["reword"]=text if op=="reword" else None
                    if op=="reword":
                        s["reserve"]=[]
                        fill(s,[""]*4)
                    elif s.get("slot"):
                        start,end=s.get("selection") or markers(s)[0].span()
                        event["slot"]=s["slot"]
                        s["body"]=string(s["body"][:start]+text+s["body"][end:])
                        finish_slot(s)
                    else:
                        s["body"]=string(s["body"]+text)
                        s["n"]+=1
                        s["reserve"]=[]
                        fill(s,[""]*4)
                elif op=="reroll":
                    if s["reserve"]:
                        fill(s,s["reserve"][0])
                        s["reserve"]=s["reserve"][1:]
                    else:
                        fill(s,[""]*4)
                else:
                    s["body"]=string(s["body"]+"\n\n")
                s["request"]=uid()
                s["past"]=(s["past"]+[before])[-60:]
                s["future"]=[]
                s["log"].append(event)
            else:
                raise ValueError("operation")
        # A candidate or title edit cannot start a different rewrite.
        if op!="edit" or "body" in q:
            sync_slot(s)
        save(s)
        return s
