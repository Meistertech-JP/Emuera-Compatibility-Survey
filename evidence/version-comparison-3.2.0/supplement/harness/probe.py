import gc, json, os, sys, time, traceback
from pathlib import Path
from collections import Counter
from array import array
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE,GUI,PINS,ENG,load,dump,sha,prepare,pins
sys.path.insert(0,str(HERE/"host"))
from private_desktop import current
assert current()==os.environ["PROBE_DESKTOP"]!=os.environ["PROBE_PARENT_DESKTOP"]
import tkinter as tk
from tools.reference_gui.menus import GameClient
from tools.reference_gui.wire import Pipe
from canvas_capture import native_capture
pins()
assert Path(sys.modules[GameClient.__module__].__file__).is_relative_to(HERE/"host")
PALETTE=dict(red=0xff0000, green=0x00ff00,blue=0x0000ff,magenta=0xff00ff,white=0xffffff,cyan=0x00ffff,yellow=0xffff00)
class Sink:
    def write_bytes(self,b): return len(b)
def trial(case,attempt):
    gc.collect()
    cid=case["case_id"]
    dest=HERE/"gui"/cid/str(attempt);dest.mkdir(parents=True,exist_ok=False)
    game=dest/"game";prepare(case,game)
    begin=time.monotonic();win=tk.Tk();errors=[]
    win.report_callback_exception=lambda t,e,b: errors.append(str(e))
    peer=Pipe([sys.executable,"-B","-S","-u",str(ENG["320"]),str(game),"--jsonl-api","--jsonl-version","2"])
    app=GameClient(win,peer,game=game,engine=ENG["320"])
    result=dict(case=cid,attempt=attempt,engine=PINS["320"],fixture=case["fixture"],config=case["config"],phases=[],actions=[],errors=errors)
    def pump(seconds):
        deadline=time.monotonic()+seconds
        while True:
            win.update()
            if errors or app.status.get().startswith("Runtime error"): raise RuntimeError(str(errors or app.status.get()))
            remain=deadline-time.monotonic()
            if remain<=0:break
            time.sleep(min(.005,remain))
    def ready(last=None):
        stop=time.monotonic()+9
        while time.monotonic()<stop:
            pump(.01)
            if app.input and app.input["input_id"]!=last and app.frame and not app.frames and app.viewport_size==(app.canvas.winfo_width(),app.canvas.winfo_height()):
                return
        raise TimeoutError(str((app.input,app.status.get(),str(peer.error))))
    def shot(label,persist=True):
        cv=app.canvas; cv.update_idletasks()
        assert cv.winfo_ismapped()
        rgb,w,h=native_capture(cv,dest/(label+".png") if persist else Sink())
        cw,ch=min(w,700),min(h,320)
        crop=b"".join(rgb[y*w*3:(y*w+cw)*3] for y in range(h-ch,h))
        raw=bytearray(len(crop)//3*4);raw[0::4]=crop[2::3];raw[1::4]=crop[1::3];raw[2::4]=crop[::3]
        pixels=memoryview(raw).cast("I");counts=Counter(pixels)
        colors={k:counts[v] for k,v in PALETTE.items()}
        bounds={}
        if cid in ("gui-button-01","gui-button-mousekey-01","gui-sprite-position-01","gui-button-clear-01"):
            for k in ("green","red","magenta"):
                if colors[k]:
                    hits=[i for i,v in enumerate(pixels) if v==PALETTE[k]]
                    xs=[i%cw for i in hits]
                    bounds[k]=[min(xs),h-ch+hits[0]//cw,max(xs),h-ch+hits[-1]//cw]
        lines=[cv.itemcget(i,"text") for i in cv.find_withtag("displayed") if cv.type(i)=="text"]
        rec=dict(label=label,t=round(time.monotonic()-begin,3),frame=app.frame["frame_id"],wait={k:app.input[k] for k in ("input_id","kind")} if app.input else None,canvas=[w,h],crop=[0,h-ch,cw,ch],colors=colors,bounds=bounds,rgb_sha256=sha(rgb))
        if persist:rec.update(png=label+".png",text=lines)
        result["phases"].append(rec)
        return rec
    def enter(value):
        last=app.input["input_id"];app.entry.focus_force();win.update()
        app.entry.delete(0,"end");app.entry.insert(0,str(value));app.entry.event_generate("<KeyPress-Return>");app.entry.event_generate("<KeyRelease-Return>")
        result["actions"].append(dict(entry=value));ready(last)
    try:
        ready();first=shot("ready")
        if cid=="gui-animation-01":
            t=time.monotonic()
            for i in range(25):
                pump(max(0,t+i*.2-time.monotonic()));shot("animation-"+str(i),i in (0,6,12,18,24))
        elif cid in ("gui-background-clear-01","gui-button-clear-01","gui-sprite-position-01"):
            for i in (2,3):enter(0);shot("phase-"+str(i))
        elif cid in ("gui-button-01","gui-button-mousekey-01"):
            a,b,c,d=first["bounds"]["green"];x,y=(a+c)//2,(b+d)//2;last=app.input["input_id"]
            app.canvas.event_generate("<Motion>",x=x,y=y);pump(.07);shot("hover")
            for ev in ("ButtonPress","ButtonRelease"): app.canvas.event_generate("<"+ev+"-1>",x=x,y=y)
            result["actions"].append(dict(hover_then_left_click=[x,y],bottom_relative_y=y-first["canvas"][1]))
            if cid=="gui-button-01":
                pump(3);shot("click-3s")
                if app.input and app.input["input_id"]==last:enter(23);shot("numeric-control")
            else:ready(last);shot("after-click")
        result["status"]="observed"
    except Exception:
        result["status"]="partial";result["failure"]=traceback.format_exc(limit=3)
    finally:
        result["before_close"]=dict(status=app.status.get(),poll=peer.proc.poll(),pipe_error=str(peer.error) if peer.error else None)
        try:app.close()
        except Exception as e:result["close_error"]=str(e)
        peer.close(2);result.update(seconds=round(time.monotonic()-begin,3),exit=peer.proc.returncode)
        dump(dest/"result.json",result)
    return result["status"]
cases=load(GUI/"cases.json")["cases"]
out=Path(os.environ["PROBE_OUT"]);log=[]
for attempt in (1,2):
    for case in cases:
        if attempt==2 and case["case_id"] in ("gui-cbgsetg-01","gui-sprite-paint-01","gui-draw-copy-mask-01"):continue
        log.append([case["case_id"],attempt,trial(case,attempt)])
dump(out/"result.json",dict(checks=dict(isolated=True,finished=len(log)==15,all_observed=all(row[2]=="observed" for row in log)),trials=log))
