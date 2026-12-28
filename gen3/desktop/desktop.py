"""QUENNE NEXUS OS — local Linux desktop workspace (not a window manager)."""
import json
import os
import platform
import shutil
import subprocess
from pathlib import Path

CATALOG = Path(__file__).resolve().parent.parent / "software_center" / "catalog.json"
GUI_IDS = frozenset(("libreoffice","gimp","darktable","kdenlive","blender","obs","audacity","vlc","firefox","inkscape"))
THEMES = {"Midnight":("#0b1928","#13283a","#f3f7fb","#e8c27d"),"Slate":("#243141","#34475b","#f5f7fa","#8ee0cb")}

def catalog():
    return {a["id"]: a for a in json.loads(CATALOG.read_text(encoding="utf-8")) if a["id"] in GUI_IDS}

def launch_command(app_id, manager, apps=None):
    apps = catalog() if apps is None else apps
    if app_id not in GUI_IDS or app_id not in apps:
        raise ValueError("Unknown or non-graphical application")
    app = apps[app_id]
    if manager == "apt":
        exe = shutil.which(app["command"])
        if not exe:
            raise FileNotFoundError("Application not found on PATH. Install it via Software Center.")
        return [exe]
    if manager == "flatpak":
        exe = shutil.which("flatpak")
        if not exe or not app.get("flatpak"):
            raise FileNotFoundError("Flatpak or application ID unavailable.")
        return [exe,"run",app["flatpak"]]
    raise ValueError("Unknown package source")

def within(root, candidate):
    root, candidate = Path(root).resolve(), Path(candidate).resolve()
    if not candidate.is_relative_to(root):
        raise ValueError("Path outside selected workspace")
    return candidate

def entries(root, current):
    current = within(root,current)
    items=[]
    for p in current.iterdir():
        if len(items)>=500:
            break
        try:
            within(root,p)
            if p.is_symlink():
                continue
            if p.is_dir() or p.is_file():
                items.append((p.name,p.is_dir()))
        except (OSError,ValueError):
            continue
    return sorted(items,key=lambda x:(not x[1],x[0].casefold()))

def preview_text(root, candidate):
    p=within(root,candidate)
    if not p.is_file() or p.suffix.lower() not in (".txt",".md",".log",".json",".csv"):
        raise ValueError("Only regular text files can be previewed")
    with p.open("rb") as f:
        data=f.read(65537)
    return data[:65536].decode("utf-8",errors="replace")+("\n[Preview truncated]" if len(data)>65536 else "")

def main():
    if platform.system()!="Linux":
        raise SystemExit("Native desktop requires Linux")
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    apps=catalog()
    root=tk.Tk(); root.title("QUENNE NEXUS OS · GEN III BETA 5"); root.geometry("1060x690"); root.minsize(720,480)
    theme=tk.StringVar(value="Midnight"); manager=tk.StringVar(value="apt")
    status=tk.StringVar(value="Ready · local Linux session"); location=tk.StringVar(value="No workspace selected")
    workspace=None; current=None; listed=[]; children={}; child_count=0
    shell=tk.Frame(root,padx=18,pady=14);shell.pack(fill="both",expand=True)
    header=tk.Label(shell,text="QUENNE NEXUS OS  /  DESKTOP",font=("TkDefaultFont",20,"bold"),anchor="w")
    header.pack(fill="x",pady=(0,14))
    bar=ttk.Frame(shell);bar.pack(fill="x")
    body=ttk.Frame(shell);body.pack(fill="both",expand=True,pady=10)
    left=ttk.LabelFrame(body,text="Application launcher",padding=10);left.pack(side="left",fill="both",expand=True,padx=(0,10))
    right=ttk.LabelFrame(body,text="Read-only file workspace",padding=10);right.pack(side="left",fill="both",expand=True)
    ttk.Label(left,text="Package source").pack(anchor="w")
    ttk.Combobox(left,textvariable=manager,values=["apt","flatpak"],state="readonly").pack(fill="x",pady=(2,8))
    app_list=tk.Listbox(left,exportselection=False,height=12);app_list.pack(fill="both",expand=True)
    app_ids=list(apps)
    for a in app_ids: app_list.insert("end",apps[a]["name"])
    def launch():
        nonlocal child_count
        selected=app_list.curselection()
        if not selected: return
        a=app_ids[selected[0]]
        try:
            cmd=launch_command(a,manager.get(),apps)
            proc=subprocess.Popen(cmd,stdin=subprocess.DEVNULL,start_new_session=True)
            child_count+=1; children[child_count]=(apps[a]["name"],proc)
            status.set("Launch requested · "+apps[a]["name"])
        except (OSError,ValueError) as e: messagebox.showerror("Launch unavailable",str(e))
    ttk.Button(left,text="Launch selected app",command=launch).pack(fill="x",pady=8)
    ttk.Label(right,textvariable=location,wraplength=390).pack(fill="x")
    files=tk.Listbox(right,exportselection=False);files.pack(fill="both",expand=True,pady=6)
    def refresh():
        nonlocal listed
        files.delete(0,"end");listed=[]
        if current is None: return
        try:
            listed=entries(workspace,current)
            location.set(str(current))
            for name,folder in listed: files.insert("end",("DIR  " if folder else "FILE  ")+name)
        except (OSError,ValueError) as e: messagebox.showerror("Workspace",str(e))
    def choose():
        nonlocal workspace,current
        chosen=filedialog.askdirectory(title="Choose read-only workspace")
        if chosen:
            workspace=Path(chosen).resolve();current=workspace;refresh()
    def up():
        nonlocal current
        if current is not None and current!=workspace: current=current.parent;refresh()
    def open_entry(event=None):
        nonlocal current
        if not files.curselection() or current is None: return
        name,folder=listed[files.curselection()[0]]
        try:
            p=within(workspace,current/name)
            if folder: current=p;refresh();return
            content=preview_text(workspace,p)
            win=tk.Toplevel(root);win.title(p.name)
            view=tk.Text(win,wrap="word",width=85,height=28);view.pack(fill="both",expand=True);view.insert("1.0",content);view.configure(state="disabled")
        except (OSError,ValueError) as e: messagebox.showinfo("Preview",str(e))
    files.bind("<Double-Button-1>",open_entry)
    for label,action in (("Choose folder",choose),("Up",up),("Open / preview",open_entry)):
        ttk.Button(bar,text=label,command=action).pack(side="left",padx=(0,6))
    def apply_theme(event=None):
        bg,panel,fg,accent=THEMES[theme.get()]
        root.configure(bg=bg);shell.configure(bg=bg);header.configure(bg=bg,fg=accent)
        for widget in (app_list,files): widget.configure(bg=panel,fg=fg,selectbackground=accent,selectforeground=bg)
    ttk.Label(bar,text="Theme").pack(side="left",padx=(12,4))
    combo=ttk.Combobox(bar,textvariable=theme,values=list(THEMES),state="readonly",width=12);combo.pack(side="left");combo.bind("<<ComboboxSelected>>",apply_theme)
    task=ttk.Label(shell,text="Launched processes: none",wraplength=950);task.pack(fill="x")
    ttk.Label(shell,textvariable=status).pack(fill="x")
    def poll():
        active=[name for name,proc in children.values() if proc.poll() is None]
        for k in list(children):
            if children[k][1].poll() is not None: del children[k]
        task.configure(text="Tracked running launcher processes: "+(", ".join(active) if active else "none"))
        root.after(1000,poll)
    apply_theme();poll();root.mainloop()
if __name__=="__main__": main()
