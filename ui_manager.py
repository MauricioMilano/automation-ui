import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
import json
import os

import sys
# Determine the folder where the .exe is located (PyInstaller support)
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCRIPTS_FOLDER = os.path.join(BASE_DIR, "scripts")
if not os.path.exists(SCRIPTS_FOLDER):
    os.makedirs(SCRIPTS_FOLDER)

class ScriptManagerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Run Scripts")
        self.geometry("400x500")
        self.scripts = self.load_scripts()
        self.current_script = None
        self.frames = {}
        for F in (RunScriptFrame, ListScriptsFrame, AddScriptFrame):
            frame = F(self)
            self.frames[F.__name__] = frame
            frame.place(relwidth=1, relheight=1)
        self.show_frame("RunScriptFrame")

    def show_frame(self, name):
        for frame in self.frames.values():
            frame.place_forget()
        self.frames[name].place(relwidth=1, relheight=1)
        if name == "RunScriptFrame":
            self.frames[name].refresh_scripts()
        elif name == "ListScriptsFrame":
            self.frames[name].refresh_list()

    def load_scripts(self):
        scripts = {}
        for fname in os.listdir(SCRIPTS_FOLDER):
            if fname.endswith(".json"):
                try:
                    with open(os.path.join(SCRIPTS_FOLDER, fname), "r", encoding="utf-8") as f:
                        data = json.load(f)
                        scripts[fname] = data
                except Exception as e:
                    messagebox.showerror("Erro ao carregar script", f"Arquivo: {fname}\nTipo: {type(e).__name__}\nMensagem: {e}")
        return scripts

    def save_script(self, name, data):
        fname = f"{name}.json"
        with open(os.path.join(SCRIPTS_FOLDER, fname), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        self.scripts[fname] = data

    def delete_script(self, fname):
        path = os.path.join(SCRIPTS_FOLDER, fname)
        if os.path.exists(path):
            os.remove(path)
        self.scripts.pop(fname, None)

class RunScriptFrame(tk.Frame):
    def __init__(self, master):
        super().__init__(master)
        tk.Label(self, text="Run Scripts", font=("Arial", 14, "bold")).pack(pady=10)
        self.script_var = tk.StringVar()
        self.script_menu = ttk.Combobox(self, textvariable=self.script_var, state="readonly")
        self.script_menu.pack(pady=10)
        self.param_frame = tk.Frame(self)
        self.param_frame.pack(fill="x", padx=20, pady=10)
        tk.Label(self.param_frame, text="Parameters", font=("Arial", 10, "underline")).pack(anchor="w")
        self.param_entries = []  # List of (key, entry, type)
        self.script_var.trace_add('write', lambda *a: self.update_param_fields())
        self.update_param_fields()
        run_btn = tk.Button(self, text="Run", command=self.run_script)
        run_btn.pack(pady=10)
        manage_btn = tk.Button(self, text="Manage Scripts", command=lambda: master.show_frame("ListScriptsFrame"))
        manage_btn.pack(pady=5)

    def refresh_scripts(self):
        self.master.scripts = self.master.load_scripts()
        self.script_menu["values"] = list(self.master.scripts.keys())
        if self.master.scripts:
            self.script_menu.current(0)
        self.update_param_fields()

    def update_param_fields(self):
        # Remove old widgets except the 'Parameters' label
        widgets = self.param_frame.winfo_children()
        for widget in widgets[1:]:  # keep the first label
            widget.destroy()
        self.param_entries = []
        # Get selected script
        fname = self.script_var.get()
        script = self.master.scripts.get(fname)
        if script and "parameters" in script:
            for param in script["parameters"]:
                key = param.get("key")
                typ = param.get("type", "string")
                desc = param.get("description", "")
                label = tk.Label(self.param_frame, text=f"{key} ({typ})", anchor="w")
                label.pack(fill="x", padx=2, pady=2)
                entry = tk.Entry(self.param_frame)
                entry.pack(fill="x", padx=2, pady=2)
                if desc:
                    entry.insert(0, desc)
                self.param_entries.append((key, entry, typ))

    def run_script(self):
        fname = self.script_var.get()
        if not fname:
            messagebox.showerror("Erro", "Selecione um script.")
            return
        script = self.master.scripts.get(fname)
        if not script:
            messagebox.showerror("Erro", "Script não encontrado.")
            return
        # Collect parameters
        param_values = {}
        for key, entry, typ in self.param_entries:
            value = entry.get().strip()
            if not value:
                messagebox.showerror("Erro", f"Preencha o parâmetro '{key}'")
                return
            try:
                if typ == "integer":
                    value = int(value)
                elif typ == "float":
                    value = float(value)
                elif typ == "boolean":
                    value = value.lower() in ("1", "true", "yes", "sim")
                # else keep as string
            except Exception as e:
                messagebox.showerror("Erro", f"Valor inválido para o tipo {typ} em '{key}': {e}")
                return
            param_values[key] = value
        # Deep copy and substitute all $param
        import copy
        def substitute(obj):
            if isinstance(obj, dict):
                return {k: substitute(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [substitute(i) for i in obj]
            elif isinstance(obj, str) and obj.startswith("$") and obj[1:] in param_values:
                return param_values[obj[1:]]
            else:
                return obj
        script_to_run = substitute(copy.deepcopy(script))
        try:
            import script_executor
            self.master.cancel_execution = False
            self.master.bind_all('<Escape>', self.cancel_script)
            self.after(100, lambda: self.execute_with_cancel(script_to_run))
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            messagebox.showerror("Erro ao executar", f"Tipo: {type(e).__name__}\nMensagem: {e}\n\nTraceback:\n{tb}")
    def __init_subclass__(cls):
        # Ensure param fields update when script changes
        orig = cls.__init__
        def new_init(self, *args, **kwargs):
            orig(self, *args, **kwargs)
            self.script_var.trace_add('write', lambda *a: self.update_param_fields())
        cls.__init__ = new_init

    def execute_with_cancel(self, script):
        import script_executor
        try:
            script_executor.execute_script_with_cancel(script, lambda: self.master.cancel_execution)
            messagebox.showinfo("Run", "Script executado com sucesso.")
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            messagebox.showerror("Erro durante execução", f"Tipo: {type(e).__name__}\nMensagem: {e}\n\nTraceback:\n{tb}")
        finally:
            self.master.unbind_all('<Escape>')

    def cancel_script(self, event=None):
        self.master.cancel_execution = True
        messagebox.showinfo("Cancelado", "Execução cancelada pelo usuário.")

class ListScriptsFrame(tk.Frame):
    def __init__(self, master):
        super().__init__(master)
        tk.Label(self, text="Run Scripts", font=("Arial", 14, "bold")).pack(pady=10)
        tk.Button(self, text="Add Scripts", command=lambda: master.show_frame("AddScriptFrame"), width=15).pack(pady=5)
        self.list_frame = tk.Frame(self)
        self.list_frame.pack(fill="both", expand=True, padx=20, pady=10)
        self.script_list = tk.Listbox(self.list_frame)
        self.script_list.pack(side="left", fill="both", expand=True)
        self.btn_frame = tk.Frame(self.list_frame)
        self.btn_frame.pack(side="right", fill="y")
        self.edit_btn = tk.Button(self.btn_frame, text="✎", command=self.edit_script)
        self.edit_btn.pack(pady=5)
        self.del_btn = tk.Button(self.btn_frame, text="✖", command=self.delete_script)
        self.del_btn.pack(pady=5)
        tk.Button(self, text="Back", command=lambda: master.show_frame("RunScriptFrame")).pack(pady=5)

    def refresh_list(self):
        self.script_list.delete(0, tk.END)
        for fname in self.master.scripts.keys():
            self.script_list.insert(tk.END, fname)

    def edit_script(self):
        idx = self.script_list.curselection()
        if not idx:
            return
        fname = self.script_list.get(idx)
        self.master.current_script = fname
        self.master.show_frame("AddScriptFrame")

    def delete_script(self):
        idx = self.script_list.curselection()
        if not idx:
            return
        fname = self.script_list.get(idx)
        if messagebox.askyesno("Delete", f"Delete {fname}?"):
            try:
                self.master.delete_script(fname)
                self.refresh_list()
            except Exception as e:
                import traceback
                tb = traceback.format_exc()
                messagebox.showerror("Erro ao deletar script", f"Tipo: {type(e).__name__}\nMensagem: {e}\n\nTraceback:\n{tb}")

class AddScriptFrame(tk.Frame):
    def __init__(self, master):
        super().__init__(master)
        tk.Label(self, text="Run Scripts", font=("Arial", 14, "bold")).pack(pady=10)
        tk.Label(self, text="Add Scripts", font=("Arial", 12)).pack(pady=5)
        tk.Label(self, text="Name").pack()
        self.name_entry = tk.Entry(self)
        self.name_entry.pack(pady=5)
        tk.Label(self, text="Json Script").pack()
        self.json_text = scrolledtext.ScrolledText(self, height=10)
        self.json_text.pack(fill="both", expand=True, padx=10, pady=5)
        tk.Button(self, text="Save", command=self.save_script).pack(pady=5)
        tk.Button(self, text="Back", command=lambda: master.show_frame("ListScriptsFrame")).pack(pady=5)

    def tkraise(self, *args, **kwargs):
        super().tkraise(*args, **kwargs)
        # Preenche campos se estiver editando
        fname = self.master.current_script
        if fname:
            data = self.master.scripts.get(fname)
            self.name_entry.delete(0, tk.END)
            self.name_entry.insert(0, fname.replace('.json',''))
            self.json_text.delete("1.0", tk.END)
            self.json_text.insert(tk.END, json.dumps(data, indent=2, ensure_ascii=False))
        else:
            self.name_entry.delete(0, tk.END)
            self.json_text.delete("1.0", tk.END)

    def save_script(self):
        name = self.name_entry.get().strip()
        try:
            data = json.loads(self.json_text.get("1.0", tk.END))
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            messagebox.showerror("Erro ao salvar script", f"JSON inválido.\nTipo: {type(e).__name__}\nMensagem: {e}\n\nTraceback:\n{tb}")
            return
        if not name:
            messagebox.showerror("Erro", "Nome obrigatório.")
            return
        try:
            self.master.save_script(name, data)
            self.master.current_script = None
            self.master.show_frame("ListScriptsFrame")
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            messagebox.showerror("Erro ao salvar script", f"Tipo: {type(e).__name__}\nMensagem: {e}\n\nTraceback:\n{tb}")

if __name__ == "__main__":
    app = ScriptManagerApp()
    app.mainloop()
