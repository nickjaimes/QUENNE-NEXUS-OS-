"""QUENNE application browser: public metadata only; never executes repo code."""
import json
import re
import webbrowser
import queue
import threading
import time
from compatibility import assess_repo
from dependencies import inspect
from lifecycle import sample, runtime_report
from registry import load_json, reconcile
from sync import discover, difference, validate_rows, read_cache, write_cache, TTL
from pathlib import Path
from urllib.parse import urlsplit

CATALOG = Path(__file__).with_name("catalog.json")
VALID = re.compile(r"^[A-Za-z0-9_.-]+$")

def load_catalog(path=CATALOG):
    catalog = json.loads(Path(path).read_text(encoding="utf-8"))
    if catalog["owner"] != "nickjaimes":
        raise ValueError("Unexpected GitHub owner")
    validate_rows(catalog["repositories"])
    for row in catalog["repositories"]:
        repository_url(row["name"])
    for row in catalog["webApps"]:
        web_url(row["url"])
    return catalog

def repository_url(name):
    if not VALID.fullmatch(name) or name in (".", ".."):
        raise ValueError("Invalid repository name")
    return "https://github.com/nickjaimes/" + name

def web_url(url):
    parts = urlsplit(url)
    if (parts.scheme != "https" or not parts.hostname or
        not parts.hostname.endswith(".chatgpt.site") or parts.username or
        parts.password or parts.port is not None or parts.path not in ("", "/") or
        parts.query or parts.fragment):
        raise ValueError("Unexpected web app URL")
    return url

def filter_rows(rows, query):
    terms = query.lower().split()
    return [r for r in rows if all(t in r["name"].lower() for t in terms)]

def main():
    import tkinter as tk
    from tkinter import ttk, messagebox, filedialog
    catalog = load_catalog()
    cached = read_cache()
    if cached is not None:
        catalog["repositories"] = cached["rows"]
    root = tk.Tk()
    root.title("QUENNE NEXUS OS — Application Center")
    root.geometry("850x620")
    root.minsize(600, 420)
    frame = ttk.Frame(root, padding=18)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text="QUENNE Application Center", font=("TkDefaultFont", 20, "bold")).pack(anchor="w")
    ttk.Label(frame, text="Public source and web app directory · " + catalog["date"]).pack(anchor="w", pady=8)
    status = tk.StringVar(value="Last known snapshot · "+catalog["date"])
    ttk.Label(frame, textvariable=status, wraplength=760).pack(anchor="w",pady=4)
    query, mode = tk.StringVar(), tk.StringVar(value="GitHub repositories")
    ttk.Combobox(frame, textvariable=mode, values=("GitHub repositories","Public web apps"), state="readonly").pack(fill="x")
    ttk.Entry(frame, textvariable=query).pack(fill="x", pady=8)
    count = ttk.Label(frame)
    count.pack(anchor="w")
    tree = ttk.Treeview(frame, columns=("status",), show="tree headings", selectmode="browse")
    tree.heading("#0",text="Name")
    tree.heading("status",text="Status")
    tree.column("#0",width=520)
    tree.column("status",width=180)
    tree.pack(fill="both",expand=True,pady=8)
    current = []
    def draw(*_):
        nonlocal current
        web = mode.get() == "Public web apps"
        current = filter_rows(catalog["webApps" if web else "repositories"], query.get())
        tree.delete(*tree.get_children())
        for i, r in enumerate(current):
            tree.insert("", "end", iid=str(i), text=r["name"], values=(r.get("status","Public web app"),))
        count.configure(text=f"{len(current)} matches · Native compatibility not assessed")
    def open_selected(*_):
        selected=tree.selection()
        if not selected:
            return
        r=current[int(selected[0])]
        try:
            url=web_url(r["url"]) if mode.get()=="Public web apps" else repository_url(r["name"])
            if not webbrowser.open(url, new=2):
                messagebox.showinfo("Open manually", url)
        except (ValueError,OSError) as err:
            messagebox.showerror("Unable to open", str(err))
    ttk.Button(frame,text="Open selected in browser",command=open_selected).pack(anchor="w")
    def assess_selected():
        selected=tree.selection()
        if not selected or mode.get()!="GitHub repositories":
            messagebox.showinfo("Compatibility","Select a GitHub repository to assess.")
            return
        name=current[int(selected[0])]["name"]
        view=tk.Toplevel(root);view.title("Compatibility evidence — "+name)
        output=tk.Text(view,width=90,height=26,wrap="word");output.pack(fill="both",expand=True)
        output.insert("end","Inspecting public GitHub metadata…")
        output.configure(state="disabled")
        result_queue=queue.Queue()
        def worker():
            try:
                assessment=assess_repo(name)
                try: report=inspect(assessment)
                except Exception as err: report={"status":"Dependency analysis unavailable: "+str(err)}
                result_queue.put(json.dumps({"assessment":assessment,"dependencyReport":report,"runtimeCommands":{"prepare":["quenne-runtime","prepare",assessment["name"],assessment["commit"]],"select":["quenne-runtime","select",assessment["name"],assessment["commit"]]}},indent=2))
            except Exception as err: result_queue.put("Assessment unavailable; installation not approved: "+str(err))
        def check():
            if not view.winfo_exists():return
            try: value=result_queue.get_nowait()
            except queue.Empty:root.after(150,check);return
            output.configure(state="normal");output.delete("1.0","end");output.insert("end",value);output.configure(state="disabled")
        threading.Thread(target=worker,daemon=True).start()
        check()
    ttk.Button(frame,text="Assess repository and dependencies",command=assess_selected).pack(anchor="w",pady=4)
    def monitor_local():
        selected=tree.selection()
        name=current[int(selected[0])]["name"] if selected and mode.get()=="GitHub repositories" else None
        view=tk.Toplevel(root);view.title("Local lifecycle and resource sample")
        output=tk.Text(view,width=90,height=30,wrap="word");output.pack(fill="both",expand=True)
        output.insert("end","Sampling Linux-visible resources…")
        output.configure(state="disabled")
        q=queue.Queue()
        def worker():
            try:
                result={"resources":sample(),"runtime":runtime_report(name) if name else None}
                q.put(json.dumps(result,indent=2))
            except Exception as err:q.put("Measurement unavailable: "+str(err))
        def check():
            if not view.winfo_exists():return
            try:value=q.get_nowait()
            except queue.Empty:root.after(150,check);return
            output.configure(state="normal");output.delete("1.0","end");output.insert("end",value);output.configure(state="disabled")
        threading.Thread(target=worker,daemon=True).start();check()
    ttk.Button(frame,text="Local lifecycle & resources",command=monitor_local).pack(anchor="w",pady=4)
    def official_register():
        path=filedialog.askopenfilename(title="Open founder-approved official register",filetypes=[("JSON","*.json")])
        if not path:return
        try:
            result=reconcile(load_json(path),catalog)
        except (ValueError,OSError,TypeError,KeyError,AttributeError) as err:
            messagebox.showerror("Registry rejected",str(err));return
        view=tk.Toplevel(root);view.title("Official application reconciliation")
        output=tk.Text(view,width=90,height=26,wrap="word");output.pack(fill="both",expand=True)
        output.insert("end",json.dumps(result,indent=2));output.configure(state="disabled")
    ttk.Button(frame,text="Reconcile official register (JSON)",command=official_register).pack(anchor="w",pady=4)
    ttk.Label(frame,text="Secure APT: quenne-secure-install · Runtime: quenne-runtime · Monitor: quenne-lifecycle · Native: quenne-launch").pack(anchor="w")
    events = queue.Queue()
    busy = False
    def refresh():
        nonlocal busy
        if busy:
            return
        busy = True
        sync_button.configure(state="disabled")
        status.set("Discovering public repositories…")
        previous = list(catalog["repositories"])
        def worker():
            try:
                rows = discover()
                result = {"syncedAt":time.time(),"rows":rows,"changes":difference(previous,rows)}
                message = "Synchronized"
                try:
                    write_cache(result)
                except OSError:
                    message += " (session only; cache unavailable)"
                events.put((result,message))
            except Exception as err:
                events.put((None,"Sync unavailable; last known catalog retained: "+str(err)))
        threading.Thread(target=worker,daemon=True).start()
    def poll():
        nonlocal busy, cached
        try:
            result,message = events.get_nowait()
            busy = False
            sync_button.configure(state="normal")
            if result is not None:
                cached = result
                catalog["repositories"] = result["rows"]
                changes = result["changes"]
                status.set(f"{message} · {len(changes['added'])} new · {len(changes['removed'])} no longer listed · {len(changes['renamed'])} renamed")
                draw()
            else:
                status.set(message)
        except queue.Empty:
            pass
        root.after(150,poll)
    sync_button=ttk.Button(frame,text="Sync with GitHub",command=refresh)
    sync_button.pack(anchor="w",pady=6)
    def show_changes():
        if not cached:
            messagebox.showinfo("Discovery changes","Synchronize to compare with the last snapshot.")
            return
        c=cached["changes"]
        view=tk.Toplevel(root);view.title("Discovery changes")
        text=tk.Text(view,width=80,height=22,wrap="word");text.pack(fill="both",expand=True)
        for label,key in (("Added","added"),("No longer public/listed","removed"),("Renamed","renamed")):
            items=c[key]
            text.insert("end",label+f" ({len(items)})\n")
            for item in items:
                text.insert("end", (item if isinstance(item,str) else item["from"]+" → "+item["to"])+"\n")
            text.insert("end","\n")
        text.configure(state="disabled")
    ttk.Button(frame,text="View discovery changes",command=show_changes).pack(anchor="w")
    poll()
    if cached is None or time.time()-cached["syncedAt"]>=TTL:
        root.after(250,refresh)
    else:
        status.set("Showing recent synchronized catalog · "+time.strftime("%Y-%m-%d %H:%M",time.localtime(cached["syncedAt"])))
    ttk.Label(frame,text="No installation or execution is performed. Private repositories are excluded.").pack(anchor="w",pady=8)
    query.trace_add("write",draw)
    mode.trace_add("write",draw)
    tree.bind("<Double-1>",open_selected)
    draw()
    root.mainloop()

if __name__ == "__main__":
    main()
