"""UTF-8 JSON bridge for any active local conversation."""
import json,sys,time,argparse
import writer as w
sys.stdout.reconfigure(encoding="utf-8")
p=argparse.ArgumentParser()
p.add_argument("action",choices=["list","new","read","wait","pause","offer","pick","reword","reroll","undo","redo","break"])
p.add_argument("doc",nargs="?",default="c17")
p.add_argument("args",nargs="*")
p.add_argument("--timeout",type=int,default=300,help="idle seconds before leaving the writing session (default: 300)")
p.add_argument("--after",type=int)
p.add_argument("--history",action="store_true")
a=p.parse_args()
def out(data):
    print(json.dumps(data,ensure_ascii=False))
def brief(s):
    doc=w.view(s)
    doc["instructions"]=w.notes(s)
    doc["recent"]=s["log"] if a.history else s["log"][-3:]
    doc["original"]=s["original"]
    doc["queued"]=len(s["reserve"])
    return doc
try:
    if a.action=="list":
        out(w.listing())
    elif a.action=="new":
        if (w.folder(a.doc)/"current.json").exists():p.error("document exists")
        out(brief(w.create(a.doc,a.args[0] if a.args else "")))
    elif a.action=="wait":
        idle=max(0,a.timeout)
        last_rev=None
        while True:
            s=w.read(a.doc)
            # While candidates are on screen, saves come from the writer. Polls never change rev.
            if last_rev!=s["rev"]:
                last_rev=s["rev"]
                end=time.monotonic()+idle
            if (a.after is None and s["waiting"]) or (a.after is not None and s["rev"]>a.after):
                out(brief(s))
                break
            if time.monotonic()>=end:
                out(dict(timeout=True,rev=s["rev"]))
                break
            time.sleep(.18)
    elif a.action=="read":
        out(brief(w.read(a.doc)))
    else:
        q=dict(op=a.action)
        if a.action=="offer":
            q["request"]=a.args[0]
            if len(a.args)==1:
                batches=json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
                if isinstance(batches[0],str):batches=[batches]
                q.update(options=batches[0],reserve=batches[1:])
            else:q["options"]=a.args[1:]
        else:
            q["rev"]=int(a.args[0])
            if a.action in ("pick","reword"):q["index"]=int(a.args[1])-1
        out(brief(w.update(a.doc,q)))
except w.Conflict:
    out({"stale":True,"current":brief(w.read(a.doc))})
    sys.exit(2)
except (IndexError,ValueError,FileNotFoundError) as e:p.error(str(e))
